"""Vinelet's shape: the soft body and every vine, wood strand and leaf on it (build_vinelet.py paints, rigs and
moves them). Front faces -Y, +X is the titan's own left, metres, about 0.8 m tall.

Two kinds of geometry:
- `body_blobs()`: the soft body (head, neck, trunk, arms, legs, feet) for titan_kit.soft_body.
- `pieces(body)`: closed tubes and leaves standing on it, each its own object with
    POINT colour attribute COORD: tubes (along 0..1, 0.5 + 0.5 cos, 0.5 + 0.5 sin of the angle round, seed 0..1),
      leaves (along 0..1, across 0..1 with the mid-rib at 0.5, 1 upper face .. 0 underside, seed);
    POINT colour attribute KIND: (vine, wood, leaf), 1 for what it is made of;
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
EYE_OUT = Vector((0.45, -1.0, 0.06))  # from HEAD towards the left eye (mirrored for the right)
EYE_SIZE = (0.047, 0.054)
ARMS = {  # {side: shoulder, elbow, wrist, fingertips}: as on the card its left hand is raised, its right one held low
    1: [Vector(p) for p in ((0.078, 0.016, 0.378), (0.146, -0.012, 0.352), (0.208, -0.036, 0.382), (0.258, -0.048, 0.455))],
    # clear of its belly, or the two grow together
    -1: [Vector(p) for p in ((-0.004, 0.002, 0.374), (-0.098, -0.022, 0.357), (-0.184, -0.042, 0.334), (-0.266, -0.06, 0.352))]}
LEG = [(0.052, 0.0, 0.148), (0.08, -0.014, 0.094), (0.084, 0.004, 0.045), (0.096, -0.08, 0.02)]  # hip, knee, ankle, toe
SPINE = [(-0.026, 0.004, 0.15), (-0.066, -0.04, 0.245), (0.006, -0.01, 0.335), (0.056, 0.028, 0.4), (0.062, 0.036, 0.455), (0, -0.02, 0.72)]
TAIL_ROOT = Vector((-0.004, 0.036, 0.19))
SPIRAL = Vector((0.312, 0.122, 0.216))  # the middle of the tail's big curl
TAIL_TURN = 23  # degrees the plane of its big curl stands back from straight to its left
# the big curl lies out to its left and behind: seen from the front and from the side
TAIL_WAY = nk.rot_about((0, 0, 1), TAIL_TURN) @ Vector((1, 0, 0))
TAIL_RINGS = 52
LEG_THICK = (0.054, 0.049, 0.035)  # short and chunky, drawn in a little over the foot
LEAF_EDGE = ((0.0, 0.16), (0.1, 0.49), (0.22, 0.8), (0.36, 0.98), (0.5, 0.98), (0.66, 0.89), (0.8, 0.7), (0.91, 0.43), (1.0, 0.03))


TRUNK = [((0.07, 0.044, 0.465), 0.032), ((0.064, 0.034, 0.415), 0.037), ((0.01, -0.01, 0.335), 0.047), ((-0.058, -0.04, 0.245), 0.054),
         # the middle line of the neck and body, the card's S: nape back and to its left, belly forward and to its right; and how thick its
         # core is under the vines
         ((-0.028, 0.002, 0.165), 0.05)]


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- the soft body ---------------------------------------------------------------------------
def body_blobs() -> list:
    h = HEAD
    blobs = k.labelled("Head", [(tuple(h + Vector((0, 0, 0.008))), (0.153, 0.13, 0.116)),
                                (tuple(h + Vector((0, 0.004, 0.046))), (0.116, 0.112, 0.098)),  # the crown
                                (tuple(h + Vector((0.0, -0.032, -0.068))), (0.082, 0.062, 0.05)),  # chin
                                (tuple(h + Vector((0.078, -0.036, -0.038))), (0.077, 0.074, 0.06)),  # full cheeks
                                (tuple(h + Vector((-0.078, -0.036, -0.038))), (0.077, 0.074, 0.06))])
    for start, r, *_ in LOCKS:  # the forehead swells up into each vine of its hair, so they grow out of it
        d = Vector(start)
        root = d / math.sqrt((d.x / 0.146) ** 2 + (d.y / 0.133) ** 2 + (d.z / 0.143) ** 2)
        blobs += k.labelled("Head", k.chain(h + root * 0.92, h + root * 0.95 + Vector((0.004, 0.04, 0.026)), r * 0.5, r * 0.78, 2))
    blobs += k.labelled("Neck", k.path_chain(TRUNK[:2], steps=3))
    blobs += k.labelled("Body", k.path_chain(TRUNK[1:], steps=4) + [((-0.008, 0.0, 0.154), (0.07, 0.056, 0.042)),
                                                                                 # the hips its vines sink into, the root of its tail
                                                                                 ((0.008, 0.044, 0.176), (0.046, 0.046, 0.04)),
                                                                                 # the belly the wooden curl lies in
                                                                                 ((0.018, -0.046, 0.2), (0.06, 0.046, 0.056))])
    for s in (1, -1):
        arm = f"{k.side(s)} arm"
        blobs += k.labelled(arm, k.path_chain([(p, r) for p, r in zip(even(ARMS[s][:3], 5), (0.027, 0.022, 0.0195, 0.0185, 0.0185))], steps=3),
                            "Arms")
        blobs += k.labelled(f"{k.side(s)} leg", k.path_chain([(sx(p, s), r) for p, r in zip(LEG[:3], LEG_THICK)], steps=3), "Legs")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(sx((0.086, -0.004, 0.031), s)), (0.042, 0.045, 0.032)),
                                                  (tuple(sx((0.098, -0.062, 0.033), s)), (0.053, 0.06, 0.036), (0, 0, 12 * s))], "Feet")
    return blobs


# ---- the meshes: a tube and a leaf that know where they are ----------------------------------
def _finish(ob: bpy.types.Object, coords: list, kind: tuple, ride: str) -> bpy.types.Object:
    for name, values in ((COORD, coords), (KIND, [(*kind, 1.0)] * len(coords))):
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


def eased(path: list, stops: list) -> list:
    """The path with every bend that is too tight for the tube's thickness there (its inside would fold) smoothed out."""
    n = len(path)
    path = list(path)
    for _ in range(60):
        tight = set()
        for i in range(1, n - 1):
            a, b = path[i] - path[i - 1], path[i + 1] - path[i]
            if a.angle(b, 0.0) * radius_at(stops, i / (n - 1)) * 1.3 > min(a.length, b.length):
                tight.update(range(max(1, i - 2), min(n - 1, i + 3)))
        if not tight:
            break
        path = [p.lerp((path[i - 1] + path[i + 1]) / 2, 0.5) if i in tight else p for i, p in enumerate(path)]
    return path


def vine(name: str, label: str, group: str, points: list, stops: list, mat, kind: tuple, ride: str, seed: float, rings: int = 30,
         sides: int = 12, phase: float = 0.0, bud: bool = False, lobes: tuple = (0, 0.0, 0.0),
         cap: float = 0.8) -> bpy.types.Object:
    """A vine or wood strand: a round tube along `points` (evened out to `rings` rings), its radius from
    `stops`, both ends rounded off; its corners turned by `phase` of a side; `bud` rounds its far
    end like a fingertip (for an end that shows); `lobes` (how many, how deep as a share of the radius, turns from end to end)
    make it a twist of so many strands, in the shape itself, so its outline and the light both show them; `cap` is how far its
    ends round out, a share of the radius. Fails when it bends so tightly that it folds through itself."""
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
            swell = 1.0 + lobes[1] * math.cos(lobes[0] * (a + 2 * math.pi * lobes[2] * t)) if lobes[0] else 1.0
            vert = bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r * swell)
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
        tip = bm.verts.new(p + d * radius_at(stops, t) * (1.0 if bud and t else cap))
        coords[tip] = (t, 0.5, 0.5, seed)
        for j in range(sides):
            bm.faces.new((ring[j], ring[(j + 1) % sides], tip))
    bm.verts.index_update()
    ordered = [coords[v] for v in bm.verts]
    return _finish(k.part(name, bm, mat, smooth=True, label=label, group=group), ordered, kind, ride)


def leaf(name: str, label: str, group: str, base, direction, normal, length: float, width: float, mat, ride: str, seed: float,
         cup: float = 0.25, curl: float = 0.15, rows: int = 14, cols: tuple = (-1.0, -0.55, 0.0, 0.55, 1.0),
         thick: float = 0.007, belly: float = 0.0) -> bpy.types.Object:
    """A broad, fleshy leaf with a short point: widest in the middle, calmly rounded, cupped towards
    `normal` by `cup` of its half width (below 0: away from it, as round a bud), its tip curling back over `normal` by `curl` of its
    length, its middle bowed out by `belly` of it. The upper face looks along `normal`. A closed solid whose rim is one shared edge."""
    d = Vector(direction).normalized()
    nrm = Vector(normal)
    nrm = (nrm - d * nrm.dot(d)).normalized()
    side = d.cross(nrm)
    bm = bmesh.new()
    coords, grid = {}, []
    for i in range(rows + 1):
        t = i / rows
        half = width * 0.5 * radius_at(LEAF_EDGE, t)
        centre = Vector(base) + d * (length * t) + nrm * (curl * length * k.smoothstep(0.5, 1.0, t) + belly * length * math.sin(math.pi * t))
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
    return _finish(k.part(name, bm, mat, smooth=True, label=label, group=group), ordered, LEAF, ride)


PHASES = [(i * 0.083,) for i in range(12)]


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
LOCKS = [  # its hair, four rolls laid over each other and swept to its left: (direction of the hairline from HEAD, full radius, sweep from the brow
    # to the nape relative to HEAD, then down the neck into its back: (degrees round, height) as in winding()). The second is the thickest and
    # crosses over the third behind the head; the fourth hangs clear as the big loop on its left
    ((-1, -0.5, 0.74), 0.033, (
        (-0.115, -0.044, 0.103), (-0.108, 0.022, 0.142), (-0.086, 0.112, 0.15), (-0.066, 0.182, 0.106),
        (-0.056, 0.207, 0.036), (-0.034, 0.182, -0.034), (0.018, 0.129, -0.084)), ((226, 0.455), (220, 0.405), (208, 0.35), (192, 0.295))),
    ((-0.66, -0.98, 0.7), 0.05, (
        (-0.066, -0.066, 0.117), (-0.044, 0.014, 0.164), (-0.022, 0.123, 0.168), (-0.002, 0.21, 0.115),
        (0.03, 0.248, 0.036), (0.066, 0.229, -0.04), (0.084, 0.16, -0.09)), ((184, 0.455), (176, 0.4), (164, 0.34), (148, 0.275))),
    ((0.1, -0.86, 0.98), 0.041, (
        (0.016, -0.066, 0.129), (0.044, 0.012, 0.164), (0.066, 0.118, 0.154), (0.054, 0.186, 0.103),
        (0.03, 0.2, 0.044), (0.008, 0.177, -0.026), (0.04, 0.124, -0.08)), ((205, 0.455), (198, 0.405), (186, 0.345), (170, 0.285))),
    ((0.72, -0.84, 0.82), 0.044, (
        (0.09, -0.058, 0.118), (0.128, 0.014, 0.143), (0.171, 0.104, 0.136), (0.2, 0.174, 0.09),
        (0.211, 0.205, 0.02), (0.189, 0.185, -0.056), (0.132, 0.135, -0.101)), ((150, 0.455), (137, 0.42), (123, 0.385), (110, 0.35)))]
ROOT = ((0.0, 0.16), (0.09, 0.46), (0.19, 0.84), (0.3, 1.0))  # (along, share of full radius): it rises out of the brow as a slender root


def hair(bvh: BVHTree, guard: t6.ClashGuard, mats: dict) -> list:
    """Four rolls spring from the brow and run on down the neck into its back, so no end hangs loose when it turns its head. A wood
    strand follows the inside of the open left loop."""
    out = []
    for i, (start, r, way, down) in enumerate(LOCKS):
        hit, n = k.surface(bvh, HEAD, start)
        # its first ring lies under the skin: a clean hairline
        path = [hit - n * r * 0.6, *(HEAD + Vector(p) for p in way), *winding(down, 1.35, 8, end=1.25)[0]]
        stops = [*((t, r * x) for t, x in ROOT), (0.38, r), (0.56, r * 0.84), (0.72, 0.4 * r + 0.009), (0.86, 0.022), (1.0, 0.006)]
        path = eased(even(path, 40), stops)
        out.append(clear(guard, lambda phase: vine(f"Lock{i}", "Vine hair", "Hair", path, stops, mats["M_Raw"], VINE, "locks",
                                                   0.13 + 0.17 * i, rings=40, sides=14, phase=phase, lobes=(3, 0.045, 0.38)), PHASES))
    path = [HEAD + Vector(p) for p in ((0.108, 0.135, 0.14), (0.122, 0.2, 0.105), (0.131, 0.238, 0.036),
                                      (0.138, 0.222, -0.034), (0.1, 0.156, -0.09))]
    path += winding(((167, 0.455), (158, 0.41), (142, 0.355), (118, 0.3), (88, 0.258)), 1.8, 12, end=1.45)[0]
    stops = [(0.0, 0.01), (0.1, 0.024), (0.22, 0.043), (0.36, 0.029), (0.5, 0.024), (0.8, 0.023), (1.0, 0.008)]  # it fills the gap between the rolls
    path = eased(even(path, 34), stops)
    out.append(clear(guard, lambda phase: vine("LockWood", "Wood strand", "Hair", path, stops, mats["M_Raw"], WOOD, "lock wood",
                                               0.77, rings=34, sides=10, phase=phase), PHASES))
    return out


CORE = nk.smooth_path([c for c, _ in TRUNK], 10)  # the same middle line without corners


def core_at(z: float) -> tuple:
    """(middle, radius) of the trunk's soft core at height `z` (straight on past its ends)."""
    z0 = min(TRUNK[0][0][2], max(TRUNK[-1][0][2], z))
    for a, b in zip(CORE, CORE[1:]):
        if z0 >= b.z:
            break
    middle = a.lerp(b, (a.z - z0) / (a.z - b.z))
    return Vector((middle.x, middle.y, z)), radius_at([(-c[2], r) for c, r in TRUNK], -z0)


def winding(stops: list, out: float, count: int = 18, end: float = 0.0) -> tuple:
    """A strand of the body's rope: points winding round the trunk's core through stops [(degrees round: 0 front, 90 its
    left, height), ...], `out` of the core's radius from its middle (going over to `end`, when given, between 0.45 and
    0.75 of the way); and the core's radius along it, [(along, radius), ...]."""
    pts, core = [], []
    for i in range(count):
        t = i / (count - 1) * (len(stops) - 1)
        j = min(int(t), len(stops) - 2)
        a, z = (x + (y - x) * (t - j) for x, y in zip(stops[j], stops[j + 1]))
        middle, r = core_at(z)
        a = math.radians(a)
        reach = out + (end - out) * k.smoothstep(0.45, 0.75, i / (count - 1)) if end else out
        pts.append(middle + Vector((math.sin(a), -math.cos(a), 0.0)) * r * reach)
        core.append((i / (count - 1), r))
    return pts, core


COIL = Vector((0.036, -0.084, 0.2))  # the middle of the wooden curl: its belly, a little to its left
COIL_OUT = Vector((0.36, -0.93, 0.06)).normalized()  # the way it faces
TWISTS = (  # the green strands of its body: (degrees round, height) from the hair down, and its radius (shares of the core's);
    # the first one, the big sweep of the card, turns in under the wooden curl
    (((150, 0.47), (108, 0.43), (38, 0.355), (-34, 0.275), (-56, 0.218), (-36, 0.168), (20, 0.146)), 1.04),
    (((206, 0.47), (192, 0.42), (166, 0.34), (140, 0.27), (126, 0.225)), 0.78),
    (((-40, 0.47), (-72, 0.425), (-122, 0.35), (-170, 0.27), (-186, 0.215)), 0.8))


def trunk(guard: t6.ClashGuard, mats: dict) -> list:
    """The body is a rope of vines running on from its hair: a fat green one from behind its left ear across the chest,
    down its right side and in under its belly, one down its back under the ends of its hair, one round into its tail, and out from under them the
    brown one, which swells and rolls up into the big wooden curl that is its belly."""
    out = []
    for i, (stops, share) in enumerate(TWISTS):
        pts, core = winding(stops, 0.7, end=1.3)  # they lie on over the hips, which are wider than the core
        # and thin out there
        thick = [(t, r * share * (1.0 - (0.6 if i == 0 else 0.86) * k.smoothstep(0.62 if i == 0 else 0.4, 1.0, t))) for t, r in core]
        rings = (36, 26, 26)[i]
        pts = eased(even(pts, rings), thick)
        out.append(clear(guard, lambda phase: vine(f"Twist{i}", "Body vines", "Body vines", pts, thick, mats["M_Raw"], VINE, "skin", 0.31 + 0.27 * i,
                                                   rings=rings, sides=(16, 12, 10)[i], phase=phase), PHASES))
    across = Vector((0, 0, 1)).cross(COIL_OUT).normalized()  # to its left
    up = COIL_OUT.cross(across)
    path = winding(((66, 0.392), (52, 0.366), (36, 0.336)), 1.05, 7)[0]  # its slender tip lies in the groove beside the big green one
    turns = 34
    for i in range(1, turns + 1):  # the curl: down on its right side, under, up the outside and in
        t = i / turns
        a = math.radians(125 + 590 * t)
        r = 0.08 * (1.0 - 0.86 * t ** 0.9)
        out_ = 0.042 * t - 0.02 * (1.0 - k.smoothstep(0.0, 0.7, t))  # it leaves the body's rope gently, or the strand folds there
        path.append(COIL + (across * math.cos(a) + up * math.sin(a)) * r + COIL_OUT * out_)
    thick = [(0.0, 0.004), (0.14, 0.02), (0.36, 0.039), (0.58, 0.032), (0.8, 0.021), (1.0, 0.012)]
    out.append(clear(guard, lambda phase: vine("Coil", "Belly coil", "Belly coil", path, thick, mats["M_Raw"], WOOD, "coil", 0.52, rings=54, sides=14,
                                               phase=phase, bud=True), PHASES))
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
    main = [TAIL_ROOT, TAIL_ROOT + Vector((0.032, 0.062, -0.03)), TAIL_ROOT + Vector((0.09, 0.104, -0.066)),
            TAIL_ROOT + Vector((0.174, 0.112, -0.09))]
    path = even(main + spiral(SPIRAL, TAIL_WAY, 0.09, 0.02, -100, 1.45, 0.06, 26), TAIL_RINGS)
    for _ in range(12):  # no corners along its lower run
        path = [p.lerp((path[i - 1] + path[i + 1]) / 2, 0.5) if 0 < i < 0.5 * TAIL_RINGS else p for i, p in enumerate(path)]
    return path


def tail(guard: t6.ClashGuard, mats: dict) -> list:
    """The tail: a vine out of its back that dips and winds up into a big curl, a second, smaller one
    curling under it, little leaves on both."""
    main = tail_path()

    def ring(share: float) -> int:
        return round(share * (TAIL_RINGS - 1))
    out = [clear(guard, lambda phase: vine("Tail", "Tail curl", "Tail", main,
                                           [(0.0, 0.022), (0.06, 0.031), (0.14, 0.032), (0.25, 0.029), (0.42, 0.024), (0.75, 0.018), (1.0, 0.0125)],
                                           mats["M_Raw"], VINE, "tail", 0.4, rings=TAIL_RINGS, sides=12, phase=phase, bud=True), PHASES)]
    curl = spiral(TAIL_ROOT + Vector((0.175, 0.05, -0.012)), Vector((1, 0, 0)), 0.052, 0.012, -72, 1.42, 0.02, 20)
    small = [main[ring(0.14)], main[ring(0.14)].lerp(curl[0], 0.5) + Vector((0, 0, -0.004)), *curl]
    out.append(clear(guard, lambda phase: vine("TailSmall", "Tail curl", "Tail", small, [(0.0, 0.012), (0.2, 0.019), (0.6, 0.014), (1.0, 0.0095)],
                                               mats["M_Raw"], VINE, "small tail", 0.9, rings=32, sides=10, phase=phase, bud=True), PHASES))
    for i, (share, length) in enumerate(((0.49, 0.066), (0.67, 0.05), (0.3, 0.05))):
        at = ring(share)
        d = (main[at + 1] - main[at - 1]).normalized()
        side = d.cross(Vector((0, -1, 0))).normalized()
        out.append(clear(guard, lambda roll: leaf(f"TailLeaf{i}", "Tail leaves", "Tail", main[at] + side * 0.012, side + d * 0.7,
                                                  (0, -1, 0.35 + roll),
                                                  length, length * 0.62, mats["M_Raw"], f"tail@{share}", 0.2 + 0.3 * i, rows=6,
                                                  cols=(-1.0, -0.6, 0.0, 0.6, 1.0), thick=0.005), PHASES))
    return out


HAND = [  # (degrees round the hand from its front, opening angle, length, width, how far its tip curls out, seed): five big pointed leaves
    # fanning along the arm's line, three longer ones that close the bud, their tips over them
    (0, 26, 0.147, 0.142, 0.08, 0.1), (72, 31, 0.154, 0.138, 0.1, 0.35), (-72, 29, 0.16, 0.14, 0.09, 0.6), (144, 28, 0.14, 0.136, 0.09, 0.85),
    (-144, 27, 0.148, 0.136, 0.1, 0.25), (36, 12, 0.165, 0.118, 0.07, 0.45), (-84, 13, 0.175, 0.12, 0.08, 0.7), (156, 11, 0.157, 0.115, 0.07, 0.95)]
LAP = 15  # degrees each leaf of a hand is rolled, so that one edge lies over its neighbour and the other under
NUDGES = [(0, 0, 0), (0, 3, 0), (0, -3, 0), (1, 2, 1), (-1, -2, -1)]  # small: the leaves of a hand stand just clear of each other


def hands(guard: t6.ClashGuard, mats: dict) -> list:
    """A long pointed bud on each brown wrist: big leaves wrapped round longer ones, their tips parting."""
    out = []
    for s, name in ((1, "L"), (-1, "R")):
        wrist = ARMS[s][2]
        axis = (ARMS[s][3] - wrist).normalized()
        front = Vector((0, -1, 0))
        front = (front - axis * front.dot(axis)).normalized()
        side = axis.cross(front) * s
        out.append(clear(guard, lambda phase: vine(f"Wrist{name}", f"{k.side(s)} wrist", "Hands", [wrist - axis * 0.035, wrist, wrist + axis * 0.04],
                                                   [(0.0, 0.0262), (0.14, 0.03), (0.34, 0.0262), (0.65, 0.028), (1.0, 0.03)], mats["M_Raw"], WOOD,
                                                   f"hand.{name}", 0.3 + 0.2 * s,
                                                   rings=11, sides=14, phase=phase, cap=0.2), PHASES))
        for i, (turn, opening, length, width, curl, seed) in enumerate(HAND):
            out_, up, belly = (0.027, 0.012, 0.1) if i < 5 else (0.015, 0.05, 0.08)  # where it grows from: the outer ones lower and wider

            def grow(turned: float, roll: float, more: float) -> bpy.types.Object:
                a, o = math.radians(turn + turned), math.radians(opening + more)
                radial = front * math.cos(a) + side * math.sin(a)
                d = axis * math.cos(o) + radial * math.sin(o)
                n = nk.rot_about(d, LAP + roll) @ (radial * math.cos(o) - axis * math.sin(o))
                return leaf(f"Leaf{name}{i}", f"{k.side(s)} hand", "Hands", wrist + axis * up + radial * out_, d, n, length, width, mats["M_Raw"],
                            f"fan.{name}.{'a' if abs(turn) < 90 else 'b'}", seed, cup=-0.36, curl=curl, rows=11, thick=0.006, belly=belly)

            out.append(clear(guard, grow, NUDGES))
    return out


def sprigs(bvh: BVHTree, guard: t6.ClashGuard, mats: dict) -> list:
    """The small leaves on its arms and its right hip."""
    out = []
    for i, (inside, way, d, length, ride) in enumerate(((ARMS[1][1], (0.1, 0.2, -1.0), (0.45, -0.1, -1.0), 0.062, "forearm.L"),
                                                       (ARMS[-1][1], (0.0, -0.2, 1.0), (0.35, -0.2, 1.0), 0.055, "forearm.R"),
                                                       ((0.0, 0.0, 0.178), (-1.0, -0.1, 0.0), (-1.0, -0.3, -0.12), 0.076, "still"))):
        hit, n = k.surface(bvh, inside, way)
        out.append(clear(guard, lambda roll: leaf(f"Sprig{i}", "Small leaves", "Small leaves", hit - n * 0.006, d, Vector((0, -1, 0.3 + roll)),
                                                  length,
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
