"""Gustling's shape: the cloud with its tuft, one closed skin, and its four wind curls (build_gustling.py paints, rigs and moves
them). Front faces -Y, +X is the titan's own left, metres, about 0.7 m from its lowest billow to the top of its tuft.

The cloud is a pile of round billows, each a ball of its own, fused where they cross, so there is a real valley between
two of them. (As metaballs, in the kit's soft_body, any two nearer than about 1.6 radii melt into one smooth
boulder.) Three sizes, as on the card: two big ones that carry the outline, some middle ones on its shoulders, sides and
back, small ones only along the lower edge, round the curls' roots and in the tuft. More small ones read as popcorn from a fight's distance.
"""

import functools
import math
from collections.abc import Callable

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import titan_kit as k
from relief_kit import ease, noise

VOXEL = 0.006
FACE = Vector((0.0, -0.03, 0.37))  # in the big billow the face is on: the face is laid on the skin from here
BIG = [((0.0, -0.03, 0.36), (0.285, 0.22, 0.21)), ((-0.065, 0.1, 0.42), (0.285, 0.235, 0.19))]
MIDDLE = [  # shoulders, sides, back, sunk deep into the big ones: no two alike, its own right side (-X) a little fuller, as on the card
    ((0.225, 0.0, 0.435), (0.12, 0.14, 0.11)), ((-0.25, 0.05, 0.448), (0.132, 0.19, 0.112)),
    ((0.303, 0.01, 0.26), (0.1, 0.14, 0.11)), ((-0.3, 0.06, 0.262), (0.12, 0.15, 0.1)),
    ((0.19, 0.13, 0.325), (0.155, 0.135, 0.105)), ((-0.06, 0.215, 0.225), (0.2, 0.135, 0.11)),
    # its back is what a player sees of their own: puffs of clearly different sizes there too, not one empty wall
    ((0.1, 0.235, 0.49), (0.12, 0.095, 0.08)), ((-0.215, 0.23, 0.485), (0.095, 0.095, 0.078)), ((0.15, 0.2, 0.2), (0.09, 0.09, 0.07)),
]
LOW = [  # the lower edge
    ((0.03, -0.135, 0.18), (0.13, 0.12, 0.09)), ((-0.15, -0.1, 0.2), (0.125, 0.12, 0.083)),
    ((0.01, 0.09, 0.18), (0.13, 0.12, 0.078)),
]
COLLARS = [  # a small puff round the root of a curl, which hides where it goes in
    ((-0.39, 0.05, 0.305), (0.075, 0.09, 0.07)),
    ((0.272, 0.035, 0.462), (0.078, 0.085, 0.07)), ((0.35, 0.005, 0.255), (0.068, 0.078, 0.064)),
]
# +X; low and wide under the eyes, and nearly level with the face: two balls that stand out read as warts
CHEEK = (0.15, -0.115, 0.315)
CHEEKS = (0.125, 0.095, 0.085)


def nearest(co: np.ndarray) -> tuple:
    """For the paint, for each point: how far it belongs to the tuft, and how deep it lies in a valley between two billows; 0 to 1."""
    out = [_nearest(part) for part in np.array_split(co, len(co) // 20000 + 1)]
    return tuple(np.concatenate(one) for one in zip(*out))


def _nearest(co: np.ndarray) -> tuple:
    gaps, ways = [], []
    for blob in _blobs():
        rel, half = co - np.array(blob[0]), np.array(blob[1])
        d = np.maximum(np.linalg.norm(rel / half, axis=1), 1e-6)
        gaps.append(np.linalg.norm(rel, axis=1) * (1.0 - 1.0 / d))
        way = rel / half ** 2
        ways.append(way / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None])
    gaps, ways = np.array(gaps), np.array(ways)
    first = gaps.argmin(axis=0)
    apart = 1.0 - np.einsum("bij,ij->bi", ways, ways[first, np.arange(len(co))])
    valley = (ease(0.032, 0.0, gaps - gaps.min(axis=0)) * ease(0.12, 0.6, apart)).max(axis=0)
    tuft = np.array([blob.part == "Tuft" for blob in _blobs()])
    return ease(-0.012, 0.012, gaps[~tuft].min(axis=0) - gaps[tuft].min(axis=0)), valley


def puffs(co: np.ndarray) -> np.ndarray:
    """The small soft puffs on the big billows, of mixed sizes, 1 on top of one and 0 between them."""
    p = co / 0.105 + 0.4 * np.stack([noise(co / 0.1, salt) for salt in (1.0, 2.0, 3.0)], axis=1)
    cell, total = np.floor(p), np.zeros(len(co))
    for i in np.ndindex(3, 3, 3):
        near = cell + np.array(i) - 1.0
        dice = [np.modf(np.abs(np.sin(near @ np.array([127.1, 311.7, 74.7]) + salt) * 43758.5453))[0] for salt in (4.0, 5.0, 6.0, 7.0)]
        far = np.linalg.norm(p - near - 0.2 - 0.6 * np.stack(dice[:3], axis=1), axis=1) / (0.7 + 0.45 * dice[3])
        total += np.exp(9.0 * np.clip(1.0 - far ** 2, 0.0, 1.0))  # a soft maximum: the puffs melt into each other, no cracks
    return np.clip(np.log(total) / 9.0 - 0.3, 0.0, 0.8) / 0.8


@functools.cache
def _blobs() -> list:
    return cloud_blobs() + tuft_blobs()


def ball(centre: tuple, half: tuple) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
    for v in bm.verts:
        v.co = Vector(centre) + Vector([a * b for a, b in zip(v.co, half)])
    return bm


# The cloud's own tail: one short flick, broad where it leaves the cloud, swept out behind it to its right, its soft tip only just
# turned up, as the card has it. Straight up along the cloud it looks like a tusk, longer like an arm, with a second beside it like spines.
WISP = [((-0.09, 0.225, 0.305), 0.112), ((-0.148, 0.28, 0.318), 0.09), ((-0.205, 0.32, 0.331), 0.068), ((-0.252, 0.347, 0.354), 0.046),
        ((-0.281, 0.36, 0.386), 0.029)]


def cloud_blobs() -> list:
    """The billows, each labelled with its part."""
    blobs = k.labelled("Face", BIG[:1]) + k.labelled("Billows", BIG[1:] + MIDDLE + COLLARS) + k.labelled("Lower edge", LOW)
    blobs += k.labelled("Tail", k.path_chain(WISP, steps=3))
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} cheek", [(tuple(k.mirror(CHEEK, s)), CHEEKS)], "Cheeks")
    return blobs


def tuft_blobs() -> list:
    """A high off-centre crown, with three rolls curling back into the fleece. Two wisps flick out to its right, two lie back."""
    dome = [
        ((0.047, -0.01, 0.679), (0.1, 0.107, 0.11)),
        ((-0.09, 0.008, 0.666), (0.098, 0.101, 0.089)),
        ((-0.149, -0.03, 0.615), (0.067, 0.072, 0.065)),
        ((0.165, -0.006, 0.622), (0.075, 0.083, 0.077)),
        ((0.112, 0.08, 0.625), (0.082, 0.069, 0.063)),
        ((-0.097, 0.097, 0.624), (0.073, 0.062, 0.065)),
        ((-0.088, -0.064, 0.654), (0.071, 0.061, 0.069)),
    ]
    # Each broad cheek of the quiff turns under, then up and in, with the narrow end buried.
    rolls = [
        [((0.003, -0.097, 0.642), 0.072), ((-0.021, -0.113, 0.602), 0.062), ((-0.067, -0.123, 0.591), 0.047),
         ((-0.094, -0.131, 0.619), 0.034), ((-0.076, -0.125, 0.655), 0.024)],
        [((0.142, -0.076, 0.626), 0.069), ((0.117, -0.097, 0.59), 0.058), ((0.078, -0.116, 0.579), 0.043),
         ((0.053, -0.131, 0.608), 0.032), ((0.064, -0.113, 0.638), 0.021)],
        [((0.0, 0.13, 0.66), 0.088), ((0.035, 0.14, 0.616), 0.071), ((0.076, 0.145, 0.602), 0.049),
         ((0.104, 0.145, 0.634), 0.035), ((0.094, 0.125, 0.664), 0.025)],
    ]
    # Broad at the root and drawn out to a point: two flick out to its right, where the card has them and a fight sees them, two lie back.
    wisps = [
        [((-0.13, -0.07, 0.63), 0.056), ((-0.182, -0.085, 0.638), 0.042), ((-0.222, -0.088, 0.66), 0.026), ((-0.245, -0.085, 0.69), 0.011)],
        [((-0.115, -0.04, 0.68), 0.054), ((-0.163, -0.052, 0.697), 0.04), ((-0.198, -0.05, 0.725), 0.024), ((-0.214, -0.045, 0.755), 0.01)],
        [((-0.075, -0.01, 0.705), 0.054), ((-0.11, 0.014, 0.721), 0.042), ((-0.142, 0.04, 0.711), 0.027), ((-0.164, 0.066, 0.717), 0.012)],
        [((0.13, 0.03, 0.66), 0.056), ((0.17, 0.058, 0.659), 0.043), ((0.197, 0.09, 0.644), 0.027), ((0.212, 0.118, 0.648), 0.012)],
    ]
    return k.labelled("Tuft", dome + [blob for path in rolls + wisps for blob in k.path_chain(path, steps=3)])


def fuse(name: str, blobs: list) -> bpy.types.Object:
    """One closed skin round all the balls, the valleys between them about a centimetre soft."""
    whole = bmesh.new()
    for bm in [ball(*blob) for blob in blobs]:
        piece = bpy.data.meshes.new("Piece")
        bm.to_mesh(piece)
        bm.free()
        whole.from_mesh(piece)
        bpy.data.meshes.remove(piece)
    me = bpy.data.meshes.new(name)
    whole.to_mesh(me)
    whole.free()
    body = k.link(name, me)
    k.remesh_and_sole(body, VOXEL, sole=False)
    drop_pockets(body)
    bm = bmesh.new()  # the creases a little wider and softer: sharp ones read as balloons pressed together
    bm.from_mesh(body.data)
    for _ in range(4):
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.to_mesh(body.data)
    bm.free()
    return body


def pieces(bm: bmesh.types.BMesh) -> list:
    """The points of each separate piece of a mesh."""
    left, out = set(bm.verts), []
    while left:
        todo, piece = [left.pop()], []
        while todo:
            piece.append(todo.pop())
            for e in piece[-1].link_edges:
                other = e.other_vert(piece[-1])
                if other in left:
                    left.remove(other)
                    todo.append(other)
        out.append(piece)
    return out


def drop_pockets(body: bpy.types.Object) -> None:
    """Takes out the air pockets the billows close in between them. A pocket's skin faces into itself, so its volume counts
    negative; a billow that floats free counts positive and stays, for check_one_skin to refuse."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for piece in pieces(bm):
        faces = {f for v in piece for f in v.link_faces}
        volume = sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in faces)
        if volume < 0.0:
            bmesh.ops.delete(bm, geom=piece, context="VERTS")
    bm.to_mesh(body.data)
    bm.free()


def check_one_skin(body: bpy.types.Object) -> None:
    """Stops the build when the fused skin is not one closed piece."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    count, open_ = len(pieces(bm)), sum(1 for e in bm.edges if len(e.link_faces) != 2)
    bm.free()
    if count != 1 or open_:
        raise RuntimeError(f"{body.name}: the cloud is {count} pieces with {open_} open edges, not one closed skin")


def build_cloud(name: str, triangles: int, shape: Callable[[bpy.types.Object], None] | None = None) -> bpy.types.Object:
    """The cloud with its tuft, thinned out to `triangles`. `shape(body)` presses small forms (eye sockets) in before that."""
    blobs = _blobs()
    body = fuse(name, blobs)
    if shape:
        shape(body)
    k.decimate(body, triangles)
    check_one_skin(body)
    for p in body.data.polygons:
        p.use_smooth = True
    k.label_soft(body, blobs)
    return body


# ---- the wind curls ----------------------------------------------------------------------------
# Deeper than on the card: the sun at noon washes them out.
SKY, DEEP, FOAM, SUN = (0.12, 0.46, 0.86), (0.05, 0.28, 0.72), (0.85, 0.92, 1.0), (1.0, 0.57, 0.05)
# Across a curl, from its outer edge (0 degrees) over its front to its inner edge (180): the card's stripes. Every border is two
# points close together, so it stays crisp, and one thin yellow streak runs down the blue; the back is the same.
STRIPES = [(0, SKY), (20, SKY), (38, SKY), (44, FOAM), (54, FOAM), (60, SUN), (82, SUN), (88, DEEP), (106, SKY),
           (113, SUN), (120, SKY), (143, SKY), (150, DEEP), (180, DEEP)]
THICK = 0.88  # through a curl, front to back, as a share of its breadth: a horn, not a sheet and not a pipe
SHRINK = 0.31  # a scroll's reach after one turn, as a share of what it was: small enough that its windings never touch


def flow(a: float, v: float) -> float:
    """How far a stripe's border at angle `a` drifts, `v` of the way along: the stripes swell and thin out like brushed streaks."""
    side = 1.0 if a <= math.pi else -1.0
    a = a if a <= math.pi else math.tau - a
    return side * (0.24 * math.sin(7.0 * v + 0.6) * math.sin(a) + 0.13 * math.sin(12.0 * v) * math.sin(2.0 * a))


def from_cloud(at: Vector) -> float:
    """About how far a point is outside the cloud (m), under 0 inside it."""
    out = []
    for blob in cloud_blobs():
        rel = at - Vector(blob[0])
        d = max(Vector([a / b for a, b in zip(rel, blob[1])]).length, 1e-6)
        out.append(rel.length * (1.0 - 1.0 / d))
    return min(out)


def horn(points: list, breadths: list, axis: Vector, lead: int, cloud: tuple) -> tuple:
    """A closed horn along `points`, striped along its length: (its mesh, the colour and the UV of each point; v runs 0 to 1 from
    its first point to its last). `axis`: what its path winds round, so its breadth lies across that;
    its first `lead` rings, on the way there, stand upright. It comes out of the cloud in the colour `cloud`."""
    section = STRIPES + [(360 - a, c) for a, c in STRIPES[-2:0:-1]]
    bm, colours, uvs, rings = bmesh.new(), {}, {}, []
    last = len(points) - 1
    for i, (at, breadth) in enumerate(zip(points, breadths)):
        ahead = (points[min(last, i + 1)] - points[max(0, i - 1)]).normalized()
        out = ahead.cross(axis).normalized()
        if i < lead:
            down = Vector((0, 0, -1))
            out = (down - ahead * down.dot(ahead)).normalized().lerp(out, k.smoothstep(lead - 3, lead, i)).normalized()
        through = out.cross(ahead).normalized()
        ring = []
        near_cloud = k.smoothstep(0.045, 0.01, from_cloud(at) - breadth * 0.3) * k.smoothstep(0.42, 0.1, i / last)
        for j, (degrees, colour) in enumerate(section):
            a = math.radians(degrees)
            a += flow(a, i / last)
            colour = tuple(Vector(colour).lerp(Vector(cloud), near_cloud))  # cloud where it comes out, wind further on
            v = bm.verts.new(at + (out * math.cos(a) + through * math.sin(a) * THICK) * breadth / 2)
            colours[v], uvs[v] = colour, (j / len(section), i / last)
            if i in (0, last):  # its closed ends get a little room in the UV picture: all at one height they would have no area there
                uvs[v] = (uvs[v][0], abs(i / last - 0.001 * (1.0 + math.cos(a))))
            ring.append(v)
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for j in range(len(section)):
            bm.faces.new((a[j], a[j - 1], b[j - 1], b[j]))
    for ring, way in ((rings[0], 1), (rings[-1], -1)):
        bm.faces.new(ring[::way])
    return bm, colours, uvs


def wind_path(centre: tuple, root: tuple, axis: tuple, turns: float, sense: int, breadth: float, rise: float, rings: int,
              bend: tuple = ()) -> tuple:
    """What horn() needs (points, breadths, axis, lead) for a curl from `root`, inside the cloud, that winds round `centre` ever tighter
    to a point. `axis` faces whoever should see the scroll, `sense` 1 winds it against the clock for them, `rise` is how far its
    middle stands out towards them. It narrows a little faster than its radius, so there is daylight between its turns. `bend`
    (three points of a curve) brings the big one round the cloud's side before it winds in front of it."""
    centre, root, axis = Vector(centre), Vector(root), Vector(axis).normalized()
    points, breadths = [], []
    lead = rings // 4 if bend else 0
    if bend:
        b, c, join = map(Vector, bend)
        for i in range(lead):
            t = i / lead
            u = 1.0 - t
            points.append(root * u ** 3 + b * (3 * u ** 2 * t) + c * (3 * u * t ** 2) + join * t ** 3)
    else:
        join = root
    deep = (join - centre).dot(axis)
    start = join - centre - axis * deep
    up = axis.cross(start) * sense
    for i in range(lead, rings + 1):
        t = ((i - lead) / (rings - lead)) ** 1.25  # closer together where the curl is widest: there its corners would show
        a = math.tau * turns * t
        offset = deep * (1.0 - k.smoothstep(0.0, 0.19, t)) + rise * t
        points.append(centre + (start * math.cos(a) + up * math.sin(a)) * SHRINK ** (turns * t) + axis * offset)
    for i in range(rings + 1):
        t = i / rings if i < lead else (lead + (rings - lead) * ((i - lead) / (rings - lead)) ** 1.25) / rings
        # narrow where it leaves the cloud; the big one swells all the way to where it turns in, like a gust that gathers
        swell = 0.52 + 0.48 * k.smoothstep(0.03, lead / rings, t) if bend else 0.5 + 0.5 * k.smoothstep(0.0, 0.17, t)
        taper = SHRINK ** (turns * rings / (rings - lead) * max(0.0, t - max(0.11, lead / rings - 0.05)) * 1.12)
        breadths.append(breadth * swell * taper)
    # Where the way round the side meets the scroll its rings go from far apart to close together in one step, which shows as a
    # crease: ease them into each other, most at the join.
    for _ in range(12 if bend else 0):
        was = [p.copy() for p in points]
        for i in range(max(1, lead - 9), min(rings, lead + 10)):
            much = k.smoothstep(10, 0, abs(i - lead))
            points[i] = was[i].lerp((was[i - 1] + was[i + 1]) / 2, much / 2)
    left, end = 0.0, breadths[-1] / 2  # its tip is round and full, as on the card: cut off flat it looks like a thorn
    for i in range(rings, 0, -1):
        if left < end:
            breadths[i] *= max(0.3, math.sqrt(1.0 - (1.0 - left / end) ** 2))
        left += (points[i] - points[i - 1]).length
    return points, breadths, axis * sense, lead


def build_curls(mat: bpy.types.Material, cloud: tuple) -> dict:
    """The four curls, by the bone each rides. `cloud`: the cloud's own white, which they come out of."""
    # The big one leaves the cloud's flank, sweeps out and forward round its side and rolls up in front, one ribbon from end to end: a
    # loose end laid along it, with a stem behind, shows its seam in front and a V from the side. It comes out of its puff already on
    # its way forward: straight out sideways its root lies on the cloud like a strap.
    bend = ((-0.46, 0.075, 0.335), (-0.585, -0.17, 0.21), (-0.308, -0.249, 0.206))
    curls = {
        "swirl.L": wind_path((0.4, 0.004, 0.582), (0.25, 0.04, 0.449), (0.35, -1.0, 0.2), 1.54, 1, 0.136, 0.075, 46),
        "swirl.L.2": wind_path((0.42, -0.024, 0.183), (0.27, 0.012, 0.282), (0.45, -1.0, -0.2), 1.54, -1, 0.112, 0.065, 38),
        "swirl.R": wind_path((-0.306, -0.23, 0.318), (-0.26, 0.07, 0.3), (-0.26, -1.0, 0.18), 1.32, 1, 0.158, 0.075, 64, bend),
        "swirl.R.2": wind_path((-0.204, -0.198, 0.166), (-0.217, -0.021, 0.25), (-0.48, -1.0, -0.31), 1.49, 1, 0.089, 0.05, 36),
    }
    out = {}
    for bone, curl in curls.items():
        bm, colours, uvs = horn(*curl, cloud)
        label = "Left wind curls" if ".L" in bone else "Right wind curls"
        out[bone] = [k.part(f"Wind {bone}", bm, mat, smooth=True, label=label, group="Wind curls", colours=colours, uvs=uvs)]
    return out
