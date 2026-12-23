"""Vinelet's shape: the soft body and every vine, wood strand and leaf on it (build_vinelet.py paints, rigs and
moves them). Front faces -Y, +X is the titan's own left, metres, about 0.8 m tall.

Two kinds of geometry:
- `body_blobs()`: the soft body (head, neck, trunk, arms, legs, feet) for titan_kit.soft_body.
- `pieces(body)`: closed tubes and leaves standing on it, each its own object with
    POINT colour attribute COORD: tubes (along 0..1, 0.5 + 0.5 cos, 0.5 + 0.5 sin of the angle round, seed 0..1),
      leaves (along 0..1, across 0..1 with the mid-rib at 0.5, 1 upper face .. 0 underside, seed);
    POINT colour attribute KIND: (vine, wood, leaf, share of a wood strand's length that is still green at its root);
    ob["ride"]: how build_vinelet.py weights it: "skin" (with the skin under each point), "still" (as one piece, with
      the skin at its root), "forearm.<side>", "hand.<side>", "fan.<side>.<a or b>" (those bones), "locks",
      "lock wood", "coil", "tail", "tail@<along>" (as the tail is there), "small tail".
  They are baked into the body's one picture, so their paint follows them (streaks along a vine, veins on a leaf).
"""

import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import nature_kit as nk
import titan_kit as k
import titans6_kit as t6

COORD = "VineCoord"
KIND = "VineKind"
VINE, WOOD, LEAF = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)

HEAD = Vector((0.0, -0.025, 0.572))  # the middle of the head; the face is on its -Y side
EYE_OUT = Vector((0.45, -1.0, -0.02))  # from HEAD towards the left eye (mirrored for the right)
EYE_SIZE = (0.049, 0.059)
ARM = [(0.046, 0.0, 0.372), (0.13, -0.02, 0.338), (0.21, -0.04, 0.362), (0.278, -0.056, 0.416)]  # shoulder, elbow, wrist, fingertips (+X)
LEG = [(0.05, 0.0, 0.165), (0.07, -0.014, 0.1), (0.075, 0.004, 0.045), (0.086, -0.088, 0.02)]  # hip, knee, ankle, toe
SPINE = [(0, 0.0, 0.165), (0, 0, 0.255), (0, 0, 0.35), (0, 0.0, 0.415), (0, -0.01, 0.47), (0, -0.02, 0.72)]
TAIL_ROOT = Vector((0.0, 0.03, 0.2))
SPIRAL = Vector((0.315, 0.075, 0.196))  # the middle of the tail's big curl
TAIL_WAY = nk.rot_about((0, 0, 1), -26) @ Vector((1, 0, 0))  # the big curl lies out to its left and a little forward: seen from the front and the side
TAIL_RINGS = 52
LEAF_EDGE = ((0.0, 0.16), (0.1, 0.49), (0.22, 0.8), (0.36, 0.96), (0.5, 1.0), (0.66, 0.93), (0.8, 0.72), (0.91, 0.4), (1.0, 0.025))


TRUNK = [((0.024, 0.006, 0.46), 0.032), ((0.021, 0.005, 0.41), 0.034), ((0.002, 0.0, 0.345), 0.039), ((-0.014, -0.004, 0.265), 0.046),
         ((-0.004, 0.0, 0.18), 0.05)]  # the middle line of the neck and body (a soft S), and how thick its core is under the vines


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- the soft body ---------------------------------------------------------------------------
def body_blobs() -> list:
    h = HEAD
    blobs = k.labelled("Head", [(tuple(h), (0.15, 0.134, 0.122)),
                                (tuple(h + Vector((0, 0.012, 0.05))), (0.13, 0.124, 0.102)),  # the crown
                                (tuple(h + Vector((0.0, -0.062, -0.074))), (0.07, 0.066, 0.052)),  # chin
                                (tuple(h + Vector((0.068, -0.045, -0.044))), (0.072, 0.078, 0.064)),  # cheeks
                                (tuple(h + Vector((-0.068, -0.045, -0.044))), (0.072, 0.078, 0.064))])
    for start, r, _ in LOCKS:  # the forehead swells up into each vine of its hair, so they grow out of it
        d = Vector(start)
        root = d / math.sqrt((d.x / 0.146) ** 2 + (d.y / 0.133) ** 2 + (d.z / 0.143) ** 2)
        blobs += k.labelled("Head", k.chain(h + root * 0.92, h + root * 0.95 + Vector((0.004, 0.04, 0.026)), r * 0.7, r * 0.85, 2))
    blobs += k.labelled("Neck", k.path_chain(TRUNK[:2], steps=3))
    blobs += k.labelled("Body", k.path_chain(TRUNK[1:], steps=4) + [((-0.002, 0.0, 0.172), (0.076, 0.062, 0.05)),
                                                                                 ((0.016, 0.05, 0.186), (0.05, 0.046, 0.046))])  # the hips its vines sink into, the root of its tail
    for s in (1, -1):
        arm = f"{k.side(s)} arm"
        blobs += k.labelled(arm, k.path_chain([(sx(ARM[0], s), 0.027), (sx((0.09, -0.01, 0.349), s), 0.022), (sx(ARM[1], s), 0.02),
                                               (sx((0.172, -0.032, 0.344), s), 0.019), (sx(ARM[2], s), 0.019)], steps=3), "Arms")
        blobs += k.labelled(f"{k.side(s)} leg", k.path_chain([(sx(LEG[0], s), 0.05), (sx(LEG[1], s), 0.045), (sx(LEG[2], s), 0.039)], steps=3), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.078, -0.012, 0.038), s)), (0.046, 0.056, 0.038)),
                                                  (tuple(sx((0.087, -0.062, 0.034), s)), (0.052, 0.054, 0.036), (0, 0, 8 * s))], "Feet")
    return blobs


# ---- the meshes: a tube and a leaf that know where they are ----------------------------------
def _finish(ob: bpy.types.Object, coords: list, kind: tuple, root: float, ride: str) -> bpy.types.Object:
    for name, values in ((COORD, coords), (KIND, [(*kind, root)] * len(coords))):
        attr = ob.data.color_attributes.new(name, "FLOAT_COLOR", "POINT")
        for i, c in enumerate(values):
            attr.data[i].color = c
    ob["ride"] = ride
    return ob


def even(points: list, count: int) -> list:
    """The same curve as `count` points spaced evenly along it."""
    pts = nk.smooth_path(points, 8)
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    out, j = [], 0
    for i in range(count):
        at = lengths[-1] * i / (count - 1)
        while j < len(pts) - 2 and lengths[j + 1] < at:
            j += 1
        span = max(1e-9, lengths[j + 1] - lengths[j])
        out.append(pts[j].lerp(pts[j + 1], (at - lengths[j]) / span))
    return out


def radius_at(stops: list, t: float) -> float:
    """A radius from stops [(along, radius), ...], eased between them."""
    for (t0, r0), (t1, r1) in zip(stops, stops[1:]):
        if t <= t1:
            return r0 + (r1 - r0) * k.smoothstep(t0, t1, t)
    return stops[-1][1]


def vine(name: str, label: str, group: str, points: list, stops: list, mat, kind: tuple, ride: str, seed: float, rings: int = 30,
         sides: int = 12, root: float = 0.0, phase: float = 0.0, bud: bool = False) -> bpy.types.Object:
    """A vine or wood strand: a round tube along `points` (evened out to `rings` rings), its radius from
    `stops`, both ends rounded off; its corners turned by `phase` of a side; `bud` rounds its far
    end like a fingertip (for an end that shows). Fails when it bends so tightly that it folds
    through itself."""
    path = even(points, rings)
    n = len(path)
    tangents = [(path[min(n - 1, i + 1)] - path[max(0, i - 1)]).normalized() for i in range(n)]
    ref = Vector((0, 0, 1)) if abs(tangents[0].z) < 0.9 else Vector((1, 0, 0))
    u = (ref - tangents[0] * ref.dot(tangents[0])).normalized()
    bm = bmesh.new()
    coords, ringed = {}, []
    for i, p in enumerate(path):
        t = i / (n - 1)
        u = (u - tangents[i] * u.dot(tangents[i])).normalized()
        v = tangents[i].cross(u)
        r = radius_at(stops, t) * (1.0 + 0.05 * math.sin(17.0 * t + 19.0 * seed) + 0.03 * math.sin(41.0 * t + 7.0 * seed))  # grown, not drawn
        ring = []
        for j in range(sides):
            a = 2 * math.pi * (j + phase) / sides
            vert = bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r)
            coords[vert] = (t, 0.5 + 0.5 * math.cos(a), 0.5 + 0.5 * math.sin(a), seed)
            ring.append(vert)
        if ringed and min((b.co - a.co).dot(tangents[i]) for a, b in zip(ringed[-1], ring)) < 0.0:
            raise ValueError(f"vine {name}: folds through itself {t:.2f} along (bend it less, or make it thinner there)")
        ringed.append(ring)
    if bud:
        r = radius_at(stops, 1.0)
        for on, share in ((0.5, 0.87), (0.85, 0.52)):
            ring = []
            for vert in ringed[n - 1]:
                ring.append(bm.verts.new(path[-1] + (vert.co - path[-1]) * share + tangents[-1] * r * on))
                coords[ring[-1]] = coords[vert]
            ringed.append(ring)
    for r0, r1 in zip(ringed, ringed[1:]):
        for j in range(sides):
            bm.faces.new((r0[j], r0[(j + 1) % sides], r1[(j + 1) % sides], r1[j]))
    for ring, p, d, t in ((ringed[0], path[0], -tangents[0], 0.0), (ringed[-1], path[-1], tangents[-1], 1.0)):
        tip = bm.verts.new(p + d * radius_at(stops, t) * (1.0 if bud and t else 0.8))
        coords[tip] = (t, 0.5, 0.5, seed)
        for j in range(sides):
            bm.faces.new((ring[j], ring[(j + 1) % sides], tip))
    bm.verts.index_update()
    ordered = [coords[v] for v in bm.verts]
    return _finish(k.part(name, bm, mat, smooth=True, label=label, group=group), ordered, kind, root, ride)


def leaf(name: str, label: str, group: str, base, direction, normal, length: float, width: float, mat, ride: str, seed: float,
         cup: float = 0.25, curl: float = 0.15, rows: int = 14, cols: tuple = (-1.0, -0.55, 0.0, 0.55, 1.0),
         thick: float = 0.007) -> bpy.types.Object:
    """A broad, fleshy leaf with a short point: widest in the middle, calmly rounded, cupped towards
    `normal` by `cup` of its half width, its tip curling back over `normal` by `curl` of its
    length. The upper face looks along `normal`. A closed solid whose rim is one shared edge."""
    d = Vector(direction).normalized()
    nrm = Vector(normal)
    nrm = (nrm - d * nrm.dot(d)).normalized()
    side = d.cross(nrm)
    bm = bmesh.new()
    coords, grid = {}, []
    for i in range(rows + 1):
        t = i / rows
        half = width * 0.5 * radius_at(LEAF_EDGE, t)
        centre = Vector(base) + d * (length * t) + nrm * (curl * length * k.smoothstep(0.5, 1.0, t))
        top, bottom = [], []
        for a in cols:
            wave = 0.012 * math.sin(t * 9.0 + seed * 9.0 + (1.7 if a > 0 else 0.0)) * abs(a) ** 2
            reach = half * (1.0 + 0.008 * math.sin(t * 10.0 + seed * 21.0 + (2.1 if a > 0 else 0.0)) * abs(a) ** 3)
            p = centre + side * (a * reach) + nrm * (cup * half * abs(a) ** 1.7 + wave * half)
            body = thick * (1.0 - 0.75 * abs(a) ** 1.5) * (0.45 + 0.55 * (1.0 - t))
            rib = thick * 0.35 * (1.0 - t) if a == 0.0 else 0.0
            if abs(a) == 1.0:
                v = bm.verts.new(p)
                coords[v] = (t, 0.5 + 0.5 * a, 0.5, seed)
                top.append(v)
                bottom.append(v)
                continue
            v = bm.verts.new(p + nrm * (body * 0.5 + rib * 0.4))
            under = bm.verts.new(p - nrm * (body * 0.5 + rib))
            coords[v], coords[under] = (t, 0.5 + 0.5 * a, 1.0, seed), (t, 0.5 + 0.5 * a, 0.0, seed)
            top.append(v)
            bottom.append(under)
        grid.append((top, bottom))
    last = len(cols) - 1
    for (t0, b0), (t1, b1) in zip(grid, grid[1:]):
        for j in range(last):
            bm.faces.new((t0[j], t0[j + 1], t1[j + 1], t1[j]))
            bm.faces.new((b1[j], b1[j + 1], b0[j + 1], b0[j]))
    for top, bottom in (grid[0], grid[-1]):
        for j in range(last):
            quad = []
            for v in (top[j], top[j + 1], bottom[j + 1], bottom[j]):
                if v not in quad:
                    quad.append(v)
            bm.faces.new(quad)
    bm.verts.index_update()
    ordered = [coords[v] for v in bm.verts]
    return _finish(k.part(name, bm, mat, smooth=True, label=label, group=group), ordered, LEAF, 0.0, ride)


PHASES = [(i * 0.19,) for i in range(6)]


def clear(guard: t6.ClashGuard, make, ways: list) -> bpy.types.Object:
    """The piece `make(*way)` for the first of `ways` in which no face of it lies level with one of the pieces (or the skin)
    before it: two such faces flicker. Fails when there is none."""
    for way in ways:
        ob = make(*way)
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        free = guard.accept(bm)
        bm.free()
        if free:
            return ob
        name = ob.name
        bpy.data.objects.remove(ob)
    raise ValueError(f"{name}: a face lies level with another piece's whichever way it is turned")


# ---- where they go ---------------------------------------------------------------------------
LOCKS = [  # the vine rolls of its hair: where each starts at the hairline (a direction from HEAD), its radius, its path from the crown on (from HEAD)
    ((-0.8, -0.5, 0.84), 0.036, ((-0.105, 0.01, 0.125), (-0.035, 0.105, 0.135), (0.06, 0.158, 0.075), (0.098, 0.152, -0.02), (0.07, 0.11, -0.1))),
    ((-0.38, -0.66, 0.98), 0.043, ((-0.05, -0.02, 0.165), (0.025, 0.08, 0.158), (0.115, 0.14, 0.088), (0.142, 0.135, -0.015), (0.09, 0.1, -0.105))),
    ((0.07, -0.68, 1.02), 0.046, ((0.015, -0.03, 0.182), (0.085, 0.05, 0.165), (0.165, 0.112, 0.085), (0.185, 0.11, -0.012), (0.115, 0.085, -0.11))),
    ((0.5, -0.6, 0.94), 0.038, ((0.086, -0.028, 0.168), (0.157, 0.026, 0.148), (0.232, 0.08, 0.072), (0.243, 0.09, -0.03), (0.138, 0.072, -0.122))),
    ((0.9, -0.38, 0.7), 0.029, ((0.15, -0.022, 0.126), (0.215, 0.006, 0.098), (0.268, 0.036, 0.026), (0.252, 0.052, -0.06), (0.142, 0.056, -0.13)))]
NAPE = Vector((0.026, 0.036, 0.425))
ROOT = ((0.0, 0.2), (0.07, 0.48), (0.16, 0.8), (0.3, 1.0))  # how a hair vine swells from its root: (along, share of its radius)


def hair(bvh: BVHTree, guard: t6.ClashGuard, mats: dict) -> list:
    """The vines springing from its hairline: each a fat roll rising out of the forehead, back over the crown
    side by side with the others, out behind its left ear in a hanging loop and home at the nape, where they
    twist together into the body. A brown one runs down among them at the back."""
    out = []
    for i, (start, r, way) in enumerate(LOCKS):
        path = []
        for turn, rise in ((-30, -0.06), (-19, 0.08), (-8, 0.3), (4, 0.62)):  # up along the forehead, rising out of it bit by bit (share of r)
            hit, n = k.surface(bvh, HEAD, nk.rot_about((1, 0, 0), -turn) @ Vector(start))
            path.append(hit + n * r * (rise - radius_at(ROOT, len(path) * 0.055)))
        path += [HEAD + Vector(p) for p in way] + [NAPE + Vector((0.009 * i - 0.018, 0.004 * (2 - i), 0.004 * i))]
        stops = [*((t, r * x) for t, x in ROOT), (0.45, r), (0.75, r * 0.72), (1.0, r * 0.45)]
        out.append(clear(guard, lambda phase: vine(f"Lock{i}", "Vine hair", "Hair", path, stops, mats["M_Raw"], VINE, "locks", 0.13 + 0.17 * i,
                                                   rings=26, sides=12, phase=phase), PHASES))
    path = [HEAD + Vector(p) for p in ((0.03, 0.12, 0.1), (0.105, 0.17, 0.045), (0.128, 0.158, -0.03), (0.088, 0.115, -0.1))] + [NAPE + Vector((0.0, 0.022, -0.004))]
    out.append(clear(guard, lambda phase: vine("LockWood", "Wood strand", "Hair", path, [(0.0, 0.01), (0.3, 0.019), (0.8, 0.018), (1.0, 0.014)],
                                               mats["M_Raw"], WOOD, "lock wood", 0.77, rings=16, sides=10, phase=phase), PHASES))
    return out


def core_at(z: float) -> tuple:
    """(middle, radius) of the trunk's soft core at height `z` (straight on past its ends)."""
    for (c0, r0), (c1, r1) in zip(TRUNK, TRUNK[1:]):
        if z >= c1[2]:
            break
    f = min(1.0, max(0.0, (c0[2] - z) / (c0[2] - c1[2])))
    middle = Vector(c0).lerp(Vector(c1), f)
    return Vector((middle.x, middle.y, z)), r0 + (r1 - r0) * f


def winding(stops: list, out: float, count: int = 18) -> tuple:
    """A strand of the body's rope: points winding round the trunk's core through stops [(degrees round: 0 front, 90 its
    left, height), ...], `out` of the core's radius from its middle; and the core's radius along it, [(along, radius), ...]."""
    pts, core = [], []
    for i in range(count):
        t = i / (count - 1) * (len(stops) - 1)
        j = min(int(t), len(stops) - 2)
        a, z = (x + (y - x) * (t - j) for x, y in zip(stops[j], stops[j + 1]))
        middle, r = core_at(z)
        a = math.radians(a)
        pts.append(middle + Vector((math.sin(a), -math.cos(a), 0.0)) * r * out)
        core.append((i / (count - 1), r))
    return pts, core


COIL = Vector((0.044, -0.05, 0.246))  # the middle of the wooden curl: its belly, a little to its left
COIL_OUT = Vector((0.36, -0.93, 0.06)).normalized()  # the way it faces
TWISTS = (  # the green strands of its body: (degrees round, height) from the hair down, its radius (shares of the core's), and the leg it runs on down
    (((150, 0.47), (108, 0.43), (38, 0.355), (-35, 0.27), (-68, 0.225)), 0.9, -1),
    (((230, 0.47), (212, 0.42), (165, 0.34), (140, 0.27), (125, 0.235)), 0.9, 1),
    (((-40, 0.47), (-72, 0.425), (-122, 0.35), (-170, 0.27), (-186, 0.215)), 0.8, 0))
LEG_WAYS = {  # round the leg, as TWISTS round the body, and how deep the strand's middle lies in the skin there
    -1: ((-92, 0.172, 0.021), (-128, 0.128, 0.011), (-165, 0.085, 0.019)),
    1: ((105, 0.165, 0.025), (75, 0.115, 0.013), (45, 0.07, 0.019))}


def length(pts: list) -> float:
    """How long a way through these points is."""
    return sum((b - a).length for a, b in zip(pts, pts[1:]))


def down_leg(s: int) -> list:
    """Points for the end of a body strand: round its leg on side `s`, sinking into the skin as it thins out."""
    bones = [sx(p, s) for p in LEG[:3]]
    pts = []
    for angle, z, depth in LEG_WAYS[s]:
        a, b = (bones[0], bones[1]) if z > bones[1].z else (bones[1], bones[2])
        middle = a.lerp(b, (a.z - z) / (a.z - b.z))
        thick = 0.05 - 0.011 * (LEG[0][2] - z) / (LEG[0][2] - LEG[2][2])
        a = math.radians(angle)
        pts.append(middle + Vector((math.sin(a), -math.cos(a), 0.0)) * (thick - depth))
    return pts


def trunk(guard: t6.ClashGuard, mats: dict) -> list:
    """The body is a rope of vines running on from its hair: a fat green one from behind its left ear across the chest
    and round its right leg, one down its back and round its left leg, one round into its tail, and among them the brown
    one, which swells and rolls up into the big wooden curl that is its belly; a thin young vine ties it to the others."""
    out = []
    for i, (stops, share, leg) in enumerate(TWISTS):
        pts, core = winding(stops, 0.7)
        thick = [(t, r * share) for t, r in core]
        if leg:
            whole = pts + down_leg(leg)
            body = length(pts) / length(whole)  # how much of it lies on the body, the rest on a leg
            thick = [(t * body, r) for t, r in thick if t < 0.7] + [(body, 0.032), (body + 0.12, 0.025), (1.0, 0.011)]
            pts = whole
        else:
            thick = [(t, r * (1.0 - 0.45 * k.smoothstep(0.7, 1.0, t))) for t, r in thick]
        out.append(clear(guard, lambda phase: vine(f"Twist{i}", "Body vines", "Body vines", pts, thick, mats["M_Raw"], VINE, "skin", 0.31 + 0.27 * i,
                                                   rings=40 if leg else 26, sides=12 if leg else 10, phase=phase), PHASES))
    across = Vector((0, 0, 1)).cross(COIL_OUT).normalized()  # to its left
    up = COIL_OUT.cross(across)
    path = winding(((190, 0.47), (135, 0.415), (85, 0.368), (38, 0.34)), 1.0, 9)[0]
    turns = 34
    for i in range(1, turns + 1):  # the curl: down on its right side, under, up the outside and in
        t = i / turns
        a = math.radians(125 + 590 * t)
        r = 0.076 * (1.0 - 0.86 * t ** 0.9)
        out_ = 0.036 * t - 0.02 * (1.0 - k.smoothstep(0.0, 0.7, t))  # it leaves the body's rope gently, or the strand folds there
        path.append(COIL + (across * math.cos(a) + up * math.sin(a)) * r + COIL_OUT * out_)
    thick = [(0.0, 0.018), (0.2, 0.027), (0.42, 0.037), (0.62, 0.032), (0.82, 0.021), (1.0, 0.012)]
    out.append(clear(guard, lambda phase: vine("Coil", "Belly coil", "Belly coil", path, thick, mats["M_Raw"], WOOD, "coil", 0.52, rings=54, sides=14,
                                               root=0.18, phase=phase, bud=True), PHASES))
    tie = winding(((150, 0.392), (100, 0.384), (55, 0.366), (15, 0.342), (-20, 0.322)), 1.62, 14)[0]
    out.append(clear(guard, lambda phase: vine("Tie", "Body vines", "Body vines", tie, [(0.0, 0.006), (0.3, 0.011), (0.7, 0.011), (1.0, 0.004)],
                                               mats["M_Raw"], VINE, "skin", 0.6, rings=20, sides=8, phase=phase), PHASES))
    return out


def spiral(centre: Vector, across: Vector, r0: float, r1: float, start: float, turns: float, lean: float, count: int) -> list:
    """A flat spiral round `centre` in the upright plane through `across`, from radius r0 to r1, stepping `lean`
    metres towards the front."""
    pts = []
    for i in range(count):
        t = i / (count - 1)
        a = math.radians(start + 360 * turns * t)
        r = r0 + (r1 - r0) * t ** 0.85
        pts.append(centre + (across * math.cos(a) + Vector((0, 0, 1)) * math.sin(a)) * r + across.cross(Vector((0, 0, 1))) * lean * t)
    return pts


def tail_path() -> list:
    """The middle line of the tail's big vine, evenly spaced (TAIL_RINGS points)."""
    main = [TAIL_ROOT, TAIL_ROOT + Vector((0.032, 0.062, -0.03)), TAIL_ROOT + Vector((0.09, 0.098, -0.066)), TAIL_ROOT + Vector((0.175, 0.096, -0.09))]
    return even(main + spiral(SPIRAL, TAIL_WAY, 0.09, 0.02, -100, 1.45, 0.035, 26), TAIL_RINGS)


def tail(guard: t6.ClashGuard, mats: dict) -> list:
    """The tail: a vine out of its back that dips and winds up into a big curl, a second, smaller one
    curling under it, little leaves on both."""
    main = tail_path()

    def ring(share: float) -> int:
        return round(share * (TAIL_RINGS - 1))
    out = [clear(guard, lambda phase: vine("Tail", "Tail curl", "Tail", main, [(0.0, 0.026), (0.12, 0.038), (0.4, 0.026), (0.75, 0.018), (1.0, 0.0125)],
                                           mats["M_Raw"], VINE, "tail", 0.4, rings=TAIL_RINGS, sides=10, phase=phase, bud=True), PHASES)]
    curl = spiral(TAIL_ROOT + Vector((0.176, 0.036, -0.012)), Vector((1, 0, 0)), 0.052, 0.012, -72, 1.42, 0.02, 20)
    small = [main[ring(0.14)], main[ring(0.14)].lerp(curl[0], 0.5) + Vector((0, 0, -0.004)), *curl]
    out.append(clear(guard, lambda phase: vine("TailSmall", "Tail curl", "Tail", small, [(0.0, 0.012), (0.2, 0.019), (0.6, 0.014), (1.0, 0.0095)],
                                               mats["M_Raw"], VINE, "small tail", 0.9, rings=32, sides=10, phase=phase, bud=True), PHASES))
    for i, (share, length) in enumerate(((0.49, 0.066), (0.67, 0.05), (0.3, 0.05))):
        at = ring(share)
        d = (main[at + 1] - main[at - 1]).normalized()
        side = d.cross(Vector((0, -1, 0))).normalized()
        out.append(clear(guard, lambda roll: leaf(f"TailLeaf{i}", "Tail leaves", "Tail", main[at] + side * 0.012, side + d * 0.7, (0, -1, 0.35 + roll),
                                                  length, length * 0.62, mats["M_Raw"], f"tail@{share}", 0.2 + 0.3 * i, rows=6,
                                                  cols=(-1.0, -0.6, 0.0, 0.6, 1.0), thick=0.005), PHASES))
    return out


HAND = [  # (degrees round the hand from its front, opening angle, length, width, how far its tip curls out, seed): five in an open cup, three in the bud inside
    (0, 43, 0.138, 0.12, 0.2, 0.1), (72, 45, 0.132, 0.116, 0.22, 0.35), (-72, 42, 0.142, 0.12, 0.18, 0.6), (144, 43, 0.136, 0.118, 0.2, 0.85),
    (-144, 45, 0.13, 0.114, 0.22, 0.25), (36, 17, 0.15, 0.114, 0.08, 0.45), (-84, 16, 0.156, 0.116, 0.09, 0.7), (156, 18, 0.146, 0.112, 0.08, 0.95)]
LAP = 15  # degrees each leaf of a hand is rolled, so that one edge lies over its neighbour and the other under
NUDGES = [(0, 0, 0), (0, 3, 0), (0, -3, 0), (1, 2, 1), (-1, -2, -1)]  # small: the leaves of a hand stand just clear of each other


def hands(guard: t6.ClashGuard, mats: dict) -> list:
    """A plump bud on each brown wrist, like an opening artichoke: an open cup of leaves round a closed one."""
    out = []
    for s, name in ((1, "L"), (-1, "R")):
        wrist = sx(ARM[2], s)
        axis = (sx(ARM[3], s) - wrist).normalized()
        front = Vector((0, -1, 0))
        front = (front - axis * front.dot(axis)).normalized()
        side = axis.cross(front) * s
        out.append(clear(guard, lambda phase: vine(f"Wrist{name}", f"{k.side(s)} wrist", "Hands", [wrist - axis * 0.035, wrist, wrist + axis * 0.04],
                                                   [(0.0, 0.0245), (0.5, 0.028), (1.0, 0.03)], mats["M_Raw"], WOOD, f"hand.{name}", 0.3 + 0.2 * s,
                                                   rings=8, sides=10, phase=phase), PHASES))
        for i, (turn, opening, length, width, curl, seed) in enumerate(HAND):
            out_, up = (0.027, 0.019) if i < 5 else (0.009, 0.052)  # where it grows from: the cup lower and wider than the bud
            cup = 0.7 if i < 5 else 0.52

            def grow(turned: float, roll: float, more: float) -> bpy.types.Object:
                a, o = math.radians(turn + turned), math.radians(opening + more)
                radial = front * math.cos(a) + side * math.sin(a)
                d = axis * math.cos(o) + radial * math.sin(o)
                n = nk.rot_about(d, LAP + roll) @ (radial * math.cos(o) - axis * math.sin(o))
                return leaf(f"Leaf{name}{i}", f"{k.side(s)} hand", "Hands", wrist + axis * up + radial * out_, d, n, length, width, mats["M_Raw"],
                            f"fan.{name}.{'a' if abs(turn) < 90 else 'b'}", seed, cup=cup, curl=curl, thick=0.008)

            out.append(clear(guard, grow, NUDGES))
    return out


def sprigs(bvh: BVHTree, guard: t6.ClashGuard, mats: dict) -> list:
    """The small leaves on its arms and its right hip."""
    out = []
    for i, (inside, way, d, length, ride) in enumerate(((ARM[1], (0.1, 0.2, -1.0), (0.45, -0.1, -1.0), 0.062, "forearm.L"),
                                                       (sx(ARM[1], -1), (0.0, -0.2, 1.0), (0.35, -0.2, 1.0), 0.055, "forearm.R"),
                                                       ((0.0, 0.0, 0.178), (-1.0, -0.1, 0.0), (-1.0, -0.3, -0.12), 0.068, "still"),
                                                       ((0.0, 0.0, 0.172), (-1.0, 0.25, 0.0), (-0.8, 0.5, 0.1), 0.05, "still"))):
        hit, n = k.surface(bvh, inside, way)
        out.append(clear(guard, lambda roll: leaf(f"Sprig{i}", "Small leaves", "Small leaves", hit - n * 0.006, d, Vector((0, -1, 0.3 + roll)), length,
                                                  length * 0.62, mats["M_Raw"], ride, 0.15 + 0.22 * i, rows=6, cols=(-1.0, -0.6, 0.0, 0.6, 1.0),
                                                  thick=0.005), PHASES))
    return out


def pieces(body: bpy.types.Object, mats: dict) -> list:
    bvh = k.body_bvh(body)
    guard = t6.ClashGuard()
    skin = bmesh.new()
    skin.from_mesh(body.data)
    guard.accept(skin)
    skin.free()
    return hair(bvh, guard, mats) + trunk(guard, mats) + tail(guard, mats) + hands(guard, mats) + sprigs(bvh, guard, mats)
