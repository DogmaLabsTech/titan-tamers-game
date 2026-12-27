"""Diamondknite's shape: the soft body and every hard part on it (build_diamondknite.py paints, rigs and moves them).
Front faces -Y, +X is the titan's own left (the sword and the tail), -X its right (the shield), metres, the soles on z = 0,
the helmet's dome at 1.69, the crest's tip at about 1.84.

A heavy, kind little dragon knight: a pear-shaped body that is widest at the belly, sloping shoulders under a big head,
thick bowed legs on broad feet, a tail that rises beside it. Each function that makes hard parts returns {bone: [parts]};
"ride" stands for the bone under each part, "skin" for all the bones the skin there bends with (build_diamondknite.py, main()).
"""

import math
from itertools import pairwise

import bmesh
import bpy
import limb_kit as lk
import numpy as np
import titan_kit as k
from mathutils import Vector
from mathutils.bvhtree import BVHTree

VOXEL = 0.007
RELAX = 12
TRI_BUDGET_BODY = 10800

# The skeleton and the skin share these points. Mirror the limbs for the shield side.
SPINE = [(0, 0.06, 0.50), (0, 0.03, 0.76), (0, 0.01, 0.98), (0, 0.0, 1.13), (0, -0.01, 1.22), (0, -0.01, 1.60)]
ARM = [(0.240, 0, 1.035), (0.450, 0.02, 0.840), (0.525, -0.178, 0.700), (0.535, -0.306, 0.625)]
LEG = [(0.262, 0.02, 0.55), (0.342, -0.092, 0.316), (0.317, 0.014, 0.112), (0.395, -0.265, 0.043)]
TAIL = [
    ((0.015, 0.204, 0.505), 0.153), ((0.085, 0.374, 0.420), 0.143), ((0.234, 0.495, 0.366), 0.132),
    ((0.426, 0.545, 0.375), 0.124), ((0.61, 0.55, 0.461), 0.116), ((0.759, 0.536, 0.619), 0.106),
    ((0.848, 0.5, 0.82), 0.095), ((0.872, 0.455, 1.025), 0.08), ((0.84, 0.41, 1.21), 0.069),
    ((0.775, 0.37, 1.319), 0.06), ((0.69, 0.339, 1.37), 0.052), ((0.602, 0.314, 1.375), 0.045),
    ((0.534, 0.295, 1.339), 0.039), ((0.505, 0.28, 1.282), 0.031), ((0.521, 0.27, 1.233), 0.024),
]
HEAD_C = Vector((0, -0.03, 1.42))  # helmet centre
HEAD_R = Vector((0.27, 0.27, 0.27))
HAND = Vector((0.535, -0.281, 0.628))
SWORD_AXIS = Vector((0.42, -0.12, 0.90)).normalized()
SHIELD_NORMAL = Vector((-0.22, -0.97, 0.05)).normalized()
_UP = Vector((0, 0, 1))


SMILE_WIDE = 0.15  # half of it


def smile_height(x: float) -> float:
    """How high the smile runs, x from the middle: nearly level, its corners curling up."""
    return 1.254 + 0.036 * (abs(x) / 0.14) ** 2.4


def tail_path(knobs: dict) -> list:
    return [(k.stretched(TAIL[0][0], p, knobs["tail_length"]), r) for p, r in TAIL]


def _muscle(a: Vector, b: Vector, radius: float, length: float) -> tuple:
    """One rounded ellipsoid along the bone, length measured end to end."""
    rot = _UP.rotation_difference(b - a).to_euler()
    return (tuple((a + b) * 0.5), (radius, radius, length * 0.5), tuple(map(math.degrees, rot)))


def _grip(s: int) -> tuple:
    # The shield bar runs vertically in the plane of its back.
    axis = SWORD_AXIS if s > 0 else _UP - SHIELD_NORMAL * SHIELD_NORMAL.z
    outward = axis.cross(Vector((0, -1, 0)) if s > 0 else SHIELD_NORMAL).normalized() * s
    return k.mirror(HAND, s), axis.normalized(), outward, outward.cross(axis) * s


def finger_tips(s: int) -> list:
    """Claw seats inside the pads, from the pommel end up the grip."""
    h, axis, out, front = _grip(s)
    return [(h + i * 0.074 * axis + 0.066 * front - 0.019 * out,
             (0.62 * front - out + (0.42 * i - 0.10) * axis).normalized()) for i in (-1, 0, 1)]  # fanned out


def _arm(s: int) -> list:
    shoulder, elbow, wrist, _ = [k.mirror(p, s) for p in ARM]
    arm = [(tuple(shoulder), (0.118, 0.137, 0.113)),
           _muscle(shoulder.lerp(elbow, 0.18), elbow, 0.119, 0.382),
           (tuple(elbow), (0.087, 0.093, 0.087)),
           _muscle(elbow, wrist, 0.117, 0.348), (tuple(wrist), (0.079,) * 3)]
    h, axis, out, front = _grip(s)
    palm = h - 0.032 * front
    hand = [_muscle(palm - axis, palm + axis, 0.083, 0.245)]
    for i, (tip, _) in zip((-1, 0, 1), finger_tips(s)):
        root = h + i * 0.074 * axis + out * 0.06
        pad = root + 0.048 * front - 0.008 * out
        hand += k.chain(root, pad, 0.037, 0.035, 1) + k.chain(pad, tip, 0.035, 0.034, 2)[1:]
    return k.labelled(f"{k.side(s)} arm", arm, "Arms") + k.labelled(f"{k.side(s)} hand", hand, "Hands")


def toe_tips(s: int) -> list:
    """Three splayed claw seats, from the inner toe outwards."""
    toe = k.mirror(LEG[3], s)
    return [(toe + Vector((s * i * 0.101, 0.027 * i + 0.017 * abs(i), 0)),
             Vector((s * (0.27 + 0.24 * i), -1, -0.12)).normalized()) for i in (-1, 0, 1)]


def _leg(s: int) -> list:
    hip, knee, ankle, _ = [k.mirror(p, s) for p in LEG]
    calf = Vector((s * 0.307, 0.026, 0.215))
    leg = [_muscle(hip, knee.lerp(hip, 0.34), 0.192, 0.450),
           ((0.320 * s, -0.045, 0.385), (0.160, 0.196, 0.152)),  # the big round thigh of the card, beside the belly and clear of the hand
           (tuple(knee), (0.108, 0.112, 0.112)), (tuple(calf), (0.098, 0.108, 0.124)),
           (tuple(ankle), (0.082, 0.086, 0.096))]
    foot = [((0.346 * s, -0.079, 0.063), (0.14, 0.186, 0.094), (0, 0, s * 15)), ((0.318 * s, 0.085, 0.052), (0.084, 0.082, 0.070))]  # and its heel
    for tip, direction in toe_tips(s):
        foot.append((tuple(tip - direction * 0.031), (0.064, 0.099, 0.077), (0, 0, 15 * s)))
    return k.labelled(f"{k.side(s)} leg", leg, "Legs") + k.labelled(f"{k.side(s)} foot", foot, "Feet")


def body_blobs(knobs: dict) -> list:
    f = knobs["belly_size"]
    blobs = k.labelled("Belly", [((0, -0.07, 0.605), (0.351 * f, 0.344 * f, 0.338)),
                                 ((0, 0.094, 0.56), (0.232, 0.205, 0.222))])
    blobs += k.labelled("Chest", [((0, 0, 0.957), (0.268, 0.23, 0.257)),
                                  ((0, 0.10, 0.80), (0.245, 0.160, 0.30)),
                                  ((0.03, 0.215, 0.650), (0.200, 0.155, 0.215))])  # the back runs full from the shoulders down into the tail
    blobs += k.labelled("Head", [((0, -0.03, 1.422), (0.249, 0.237, 0.232)),
                                ((0, -0.198, 1.264), (0.209, 0.146, 0.09))])
    for s in (1, -1):
        blobs += _arm(s) + _leg(s)
    blobs += k.labelled("Tail", k.path_chain(tail_path(knobs), 3))
    return blobs


def between_fingers(co: Vector) -> float:
    """1 in the two grooves between a hand's three fingers, 0 away from them and on the back of the hand."""
    s = 1 if co.x > 0 else -1
    h, axis, out, front = _grip(s)
    off = co - h
    if off.length > 0.17:
        return 0.0
    fingers = k.smoothstep(-0.02, 0.03, off.dot(front) + 0.4 * off.dot(out))
    return fingers * math.exp(-((abs(off.dot(axis)) - 0.037) / 0.010) ** 2)


def finger_clefts(body: bpy.types.Object) -> None:
    """Presses the grooves, point after point: each goes in along its normal as the points before it have left it. Blender works out
    every normal of the body anew after a point has moved, so points that share no face go in one turn: the same grooves to the last
    bit, in a second instead of minutes."""
    vertices = body.data.vertices
    push = {v.index: deep for v in vertices if abs(v.co.x) > 0.35 and v.co.y < -0.1
            for deep in [between_fingers(v.co)] if deep > 1e-7}  # less does not change a coordinate
    beside = {i: set() for i in push}
    for face in body.data.polygons:
        pushed = [i for i in face.vertices if i in push]
        for i in pushed:
            beside[i].update(pushed)
    turn_of, turns = {}, []
    for i in sorted(push):
        turn_of[i] = 1 + max((turn_of[j] for j in beside[i] if j < i), default=-1)
        while len(turns) <= turn_of[i]:
            turns.append([])
        turns[turn_of[i]].append(i)
    for turn in turns:
        ways = [vertices[i].normal.copy() for i in turn]
        for i, way in zip(turn, ways):
            vertices[i].co -= way * 0.020 * push[i]
    body.data.update()


def calm_back(body: bpy.types.Object, tail_line: list) -> None:
    """Melts the folds where the arms, the hips and the tail meet the back, so it is one full round form that the scales lie on."""
    me = body.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    pairs = np.empty(len(me.edges) * 2, dtype=int)
    me.edges.foreach_get("vertices", pairs)
    a, b = pairs.reshape(-1, 2).T
    around = np.maximum(np.bincount(a, minlength=len(co)) + np.bincount(b, minlength=len(co)), 1)
    x, y, z = np.abs(co[:, 0]), co[:, 1], co[:, 2]

    def ramp(lo, hi, v):
        t = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)
    tail = np.min([np.linalg.norm(co - np.array(p), axis=1) / r for p, r in tail_line[2:]], axis=0)
    wide = 0.04 * ramp(0.82, 0.70, z)  # under the arms it reaches further round
    here = ramp(-0.02, 0.08, y) * ramp(0.36, 0.50, z) * ramp(1.14, 1.04, z) * ramp(0.40, 0.31, x - wide) * ramp(1.0, 1.3, tail)
    for _ in range(220):  # until the folds are gone; each pass moves a point 0.6 of the way to its neighbours' middle
        mean = np.column_stack([(np.bincount(a, co[b, i], len(co)) + np.bincount(b, co[a, i], len(co))) / around for i in range(3)])
        co += (mean - co) * (0.6 * here)[:, None]
    me.vertices.foreach_set("co", co.ravel())
    me.update()


def shape(body: bpy.types.Object, knobs: dict) -> None:
    calm_back(body, tail_path(knobs))
    lk.pinch(body, (0, 0, 1.17), (0, 0, 1), 0.31, 0.05, 0.1)
    for s in (1, -1):
        shoulder, elbow, wrist, toe = [k.mirror(p, s) for p in (*ARM[:3], LEG[3])]
        lk.pinch(body, elbow, wrist - shoulder, 0.17, 0.17, 0.045)
        lk.pinch(body, (0.325 * s, -0.03, 0.258), (0, 0, 1), 0.22, 0.17, 0.065)  # the crease under the thigh, and the one over the heel
        lk.pinch(body, (0.320 * s, 0.01, 0.132), (0, 0, 1), 0.16, 0.10, 0.035)
        lk.toe_clefts(body, toe, facing=(0.27 * s, -1, 0), width=0.104, depth=0.017)

    finger_clefts(body)

    # A wide, closed smile pressed softly into the dense muzzle; _mouth() lays its fine line along the same smile_height().
    for v in body.data.vertices:
        x, y, z = v.co
        if y < -0.2 and 1.2 < z < 1.36 and abs(x) < SMILE_WIDE:
            d = z - smile_height(x)
            weight = k.smoothstep(SMILE_WIDE, 0.8 * SMILE_WIDE, abs(x)) * k.smoothstep(-0.2, -0.252, y)
            v.co.y += weight * (0.005 * math.exp(-(d / 0.016) ** 2) - 0.003 * math.exp(-(d / 0.03) ** 2))
    body.data.update()


# ---- Helmet ---------------------------------------------------------------------------------------
FIN_ROOT = Vector((0.245, 0.014, 1.414))
PLUME_ROOT = Vector((-0.136, -0.046, 1.623))
EYE_AT = Vector((0.12, -0.285, 1.415))  # the left eye's middle, on the glass
MOUTH_AT = Vector((0, -0.32, 1.258))
OOF_IN = 0.05  # how far inside the muzzle the struck mouth waits
EYE_IN = 0.04  # how far behind the glass the eyes go, and the screwed-up ones wait


def _strip(bm, a, b, loop=True):
    """Bridge two cross sections, or two open rows of a surface."""
    for i in range(0 if loop else 1, len(a)):
        bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))


def _sweep(sections, loop=False):
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in section] for section in sections]
    for i in range(0 if loop else 1, len(rings)):
        _strip(bm, rings[i - 1], rings[i])
    if not loop:
        bm.faces.new(rings[0])
        bm.faces.new(rings[-1])
    return bm


def _line_shell(bm, offset, roll=0.0):
    """Line an open surface with a second skin. Round the exposed boundary into the lining."""
    inner = {v: bm.verts.new(v.co + offset(v)) for v in list(bm.verts)}
    edge = [e.verts[:] for e in bm.edges if e.is_boundary]
    for face in list(bm.faces):
        bm.faces.new([inner[v] for v in face.verts])
    if roll:
        rim = {}
        for a in dict.fromkeys(v for pair in edge for v in pair):
            neighbours = [e.other_vert(a).co for e in a.link_edges if e.is_boundary]
            tangent = neighbours[1] - neighbours[0]
            outward = tangent.cross(inner[a].co - a.co).normalized()
            if outward.dot(sum((a.co - f.calc_center_median() for f in a.link_faces), Vector())) < 0:
                outward.negate()
            rim[a] = bm.verts.new(a.co.lerp(inner[a].co, 0.5) + outward * roll)
    for a, b in edge:
        if roll:
            bm.faces.new((a, b, rim[b], rim[a]))
            bm.faces.new((rim[a], rim[b], inner[b], inner[a]))
        else:
            bm.faces.new((a, b, inner[b], inner[a]))
    return bm


def _helm_angle(i):
    # Twelve panels across the face, twenty round the back.
    return i * 1.06 / 6 if abs(i) <= 6 else math.copysign(1.06 + (abs(i) - 6) * (math.pi - 1.06) / 10, i)


def _radial(a):
    return Vector((math.sin(a), -math.cos(a), 0))


def _brow(a):
    return 1.548 - 0.029 * math.sin(a) ** 2 - 0.008 * (1 - math.cos(a))


def _crown(a, z):
    r = HEAD_R.x * math.sqrt(1 - ((z - HEAD_C.z) / HEAD_R.z) ** 2)
    return HEAD_C + _radial(a) * r + _UP * (z - HEAD_C.z)


def _pane(u, t):
    """u goes from temple to temple (-1 to 1). t rises from the smile to the headband."""
    a = u * (math.asin(0.23 / 0.27) - 0.225 * (1 - t) ** 3)
    z = 1.343 + 0.164 * t - 0.018 * t * u * u
    return Vector((0.27 * math.sin(a), HEAD_C.y - (0.274 + 0.041 * (1 - t) ** 2) * math.cos(a), z))


def _helmet_shell():
    bm = bmesh.new()
    pole = bm.verts.new(HEAD_C + HEAD_R.z * _UP)
    rings = []
    for j in range(1, 7):
        row = {}
        for i in range(-15, 17):
            a = _helm_angle(i)
            z = (HEAD_C.z + HEAD_R.z * math.cos(j * math.pi / 16) if j < 5
                 else _brow(a) - (0.0 if j == 5 else 0.049))
            row[i] = bm.verts.new(_crown(a, z))
        if rings:
            _strip(bm, list(rings[-1].values()), list(row.values()))
        else:
            verts = list(row.values())
            for i, v in enumerate(verts):
                bm.faces.new((pole, verts[i - 1], v))
        rings.append(row)
    # Split the dome at the brow. Sweep the open rows down to the neck.
    arc = [*range(6, 17), *range(-15, -5)]
    prev = [rings[-1][i] for i in arc]
    back = [prev[10].co.copy()]
    # The front four columns of each row curve round the broad muzzle. The first
    # column starts under the frame and finishes lower and further forward than the lip.
    for z, r, cheek in (
        (1.445, 0.270, (_pane(1, 0.75) - 0.007 * _radial(1.02), (0.249, -0.122, 1.446))),
        (1.402, 0.270, (_pane(1, 0.50) - 0.007 * _radial(1.02), (0.248, -0.144, 1.407))),
        (1.356, 0.265, (_pane(1, 0.25) - 0.007 * _radial(1.02), (0.242, -0.178, 1.365),
                        (0.262, -0.109, 1.360), (0.265, -0.045, 1.356))),
        (1.309, 0.252, ((0.189, -0.254, 1.331), (0.240, -0.211, 1.322),
                        (0.259, -0.151, 1.313), (0.261, -0.082, 1.309))),
        (1.250, 0.227, ((0.192, -0.284, 1.269), (0.239, -0.223, 1.272),
                        (0.255, -0.155, 1.271), (0.252, -0.082, 1.263))),
        (1.226, 0.237, ((0.212, -0.273, 1.199), (0.230, -0.211, 1.245),
                        (0.247, -0.146, 1.250), (0.249, -0.076, 1.244))),
    ):
        row = []
        for i in arc:
            if abs(i) - 6 < len(cheek):
                p = k.mirror(cheek[abs(i) - 6], 1 if i > 0 else -1)
            else:
                p = HEAD_C + _radial(_helm_angle(i)) * r + _UP * (z - HEAD_C.z)
            row.append(bm.verts.new(p))
        _strip(bm, prev, row, False)
        prev = row
        back.append(row[10].co.copy())
    meridian = ([r[0].co.copy() for r in reversed(rings[:-1])] + [pole.co.copy()]
                + [r[16].co.copy() for r in rings[:-1]] + back)

    # The turned-in guards need thickness measured across the plate, not towards the head.
    bm.normal_update()

    def lining(v):
        d = v.co - HEAD_C
        if v.co.z < 1.38:
            n = v.normal
            return n * (-0.016 if n.dot(d) > 0 else 0.016)
        return -0.013 * d.normalized()

    return _line_shell(bm, lining, 0.004), meridian


def _helmet_trim(add, meridian):
    seam = []
    for p in meridian:
        n = p - HEAD_C
        n.z = max(0, n.z)
        n.normalize()
        seam.append([p + Vector((x, 0, 0)) + n * h for x, h in
                     ((-0.004, -0.005), (-0.004, 0.002), (0, 0.005), (0.004, 0.002), (0.004, -0.005))])
    add("Dome seam", _sweep(seam), "M_HelmetDark", True)
    sections = []
    for i in range(-15, 17):
        a = _helm_angle(i)
        sections.append([_crown(a, _brow(a) + dz) + _radial(a) * h for dz, h in
                         ((0.017, -0.007), (0.017, 0.004), (0.014, 0.007),
                          (-0.014, 0.007), (-0.017, 0.004), (-0.017, -0.007))])
    add("Gold band", _sweep(sections, True), "M_Gold", True)
    hem = []  # the back plate ends in a rolled lip, clear of the neck
    for i in (*range(10, 17), *range(-15, -9)):
        out = _radial(_helm_angle(i))
        p = HEAD_C + out * 0.238 + _UP * (1.229 - HEAD_C.z)
        hem.append([p + out * (0.014 * math.cos(j * math.tau / 6)) + _UP * (0.014 * math.sin(j * math.tau / 6)) for j in range(6)])
    add("Helmet lip", _sweep(hem), "M_HelmetDark", True)
    for i in (-3, 0, 3):
        a = _helm_angle(i)
        p = _crown(a, _brow(a))
        n = (p - HEAD_C).normalized()
        r = 0.022 if i else 0.033
        add("Band jewel", k.gem(p + n * 0.009, Vector((r, r, 0.017)), n), "M_Gem" if i else "M_Crest")


def _mouth(add, skin):
    """The smile, a fine dark line on the muzzle, and the small round "oof" that takes its place when the knight is struck: it waits
    inside the head. Each rides a bone of its own (build_diamondknite.py, extra_bones() and open_mouth())."""
    points = []
    for i in range(-12, 13):
        x = 0.78 * SMILE_WIDE * i / 12
        p, _ = k.surface(skin, (x, -1.0, smile_height(x)), (0, 1, 0))
        points.append(p)
    sections = []
    for i, p in enumerate(points):
        d = (points[min(i + 1, 24)] - points[max(i - 1, 0)]).normalized()
        out = Vector((p.x, p.y - HEAD_C.y, 0)).normalized()
        up = out.cross(d).normalized()
        r = 0.0075 * (1 - 0.5 * (abs(i - 12) / 12) ** 3)
        sections.append([p + out * (0.004 + 0.6 * r * a) + up * (r * b) for a, b in ((-2.6, 0), (0, -1), (0.8, -0.5), (0.8, 0.5), (0, 1))])
    add("Smile", _sweep(sections), "M_Mouth", True, "Mouth", "Mouth", bone="smile")
    p, _ = k.surface(skin, (0, -1.0, smile_height(0) + 0.006), (0, 1, 0))
    add("Oof", k.ellipsoid(p + Vector((0, OOF_IN, 0)), (0.036, 0.011, 0.031), (14, 6)), "M_Mouth", True, "Mouth", "Mouth", bone="oof")


def _faceplate(add):
    bm = bmesh.new()
    grid = [[bm.verts.new(_pane(i / 6, j / 4)) for i in range(-6, 7)] for j in range(5)]
    for a, b in pairwise(grid):
        _strip(bm, a, b, False)
    grid = [[v.co.copy() for v in row] for row in grid]
    pane = add("Visor", _line_shell(bm, lambda v: Vector((0, 0.019, 0))), "M_Visor", True)
    # The frame follows the very same grid, wrapping the two cut corners.
    perimeter = (grid[0] + [row[-1] for row in grid[1:-1]] + grid[-1][::-1] + [row[0] for row in grid[-2:0:-1]])
    sections = []
    for i, p in enumerate(perimeter):
        d = perimeter[(i + 1) % len(perimeter)] - perimeter[i - 1]
        n = Vector((p.x, p.y - HEAD_C.y, 0)).normalized()
        across = d.cross(n).normalized()
        sections.append([p + n * h + across * w for w, h in
                         ((-0.009, -0.023), (-0.007, 0.006), (0, 0.010), (0.007, 0.006), (0.009, -0.017))])
    frame = add("Visor frame", _sweep(sections, True), "M_HelmetDark", True)
    return pane, frame


def _halo(glass, x):
    """The eye's soft light on the glass round it: (mesh, colours), cyan at the eye and the glass's own colour at the rim."""
    bm = bmesh.new()
    colours, rings = {}, []
    for f, lift, shine in ((1.14, -0.003, 0.0), (1.02, 0.0022, 0.2), (0.86, 0.0044, 0.7), (0.62, 0.0055, 1.0), (0.33, 0.006, 1.0)):
        ring = []
        for i in range(16):
            dx, dz = 0.046 * f * math.cos(i * math.pi / 8), 0.063 * f * math.sin(i * math.pi / 8)
            p, _ = k.surface(glass, (x + dx, -0.5, 1.420 + dz), (0, 1, 0))
            v = bm.verts.new(p - Vector((0, lift, 0)))
            colours[v] = tuple(1 + shine * (c - 1) for c in (7.0, 9.2, 7.3))
            ring.append(v)
        rings.append(ring)
    for a, b in pairwise(rings):
        _strip(bm, a, b)
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    return bm, colours


def _visor_mark(glass, x):
    """Lay the oval or rounded slot on the triangulated glass, keeping the front dimensions exact."""
    if x:
        outline = [(0.020 * math.cos(i * math.pi / 8), 0.041 * math.sin(i * math.pi / 8)) for i in range(16)]
        height = 0.014
    else:
        outline = [(s * 0.025 * math.cos(i * math.pi / 6), s * (0.0325 + 0.025 * math.sin(i * math.pi / 6)))
                   for s in (1, -1) for i in range(7)]
        height = 0.004

    def point(dx, dz, lift):
        p, _ = k.surface(glass, (x + dx, -0.5, 1.415 + dz), (0, 1, 0))
        p.y -= lift
        return bm.verts.new(p)

    bm = bmesh.new()
    rings = [[point(dx * f, dz * f, h) for dx, dz in outline]
             for f, h in ((1, -0.009), (1, 0.55 * height), (0.78, 0.85 * height))]
    for a, b in pairwise(rings):
        _strip(bm, a, b)
    for ring, lift in ((rings[0], -0.009), (rings[-1], height)):
        centre = point(0, 0, lift)
        for i, v in enumerate(ring):
            bm.faces.new((centre, ring[i - 1], v))
    return bm


def _squint(glass, s):
    """One screwed-up eye, an arrowhead of light pointing at the other one ("> <"). It waits behind the glass."""
    # Wide open and round at its bend: beside the visor's dark slot a steep one reads as the letter K.
    path = [Vector((s * (0.128 + dx), dz)) for dx, dz in ((0.050, 0.034), (0.010, 0.0235), (-0.020, 0.0130), (-0.031, 0.0), (-0.020, -0.0130), (0.010, -0.0235), (0.050, -0.034))]
    sections = []
    for i, at in enumerate(path):
        d = (path[min(i + 1, 6)] - path[max(i - 1, 0)]).normalized()
        across = Vector((-d.y, d.x)) * (0.0085, 0.0125, 0.0125, 0.0115, 0.0125, 0.0125, 0.0085)[i]
        ring = []
        for w, lift in ((-1, -0.004), (-0.8, 0.011), (0.8, 0.011), (1, -0.004)):
            p, _ = k.surface(glass, (at.x + w * across.x, -0.5, 1.418 + at.y + w * across.y), (0, 1, 0))
            ring.append(p + Vector((0, EYE_IN - lift, 0)))
        sections.append(ring)
    return _sweep(sections)


def _glint(steel, a):
    """The slanted bar of light the card draws on the dome, clean-edged: its rim dips into the steel."""
    bm = bmesh.new()
    rows = []
    for v in (-1.12, -1.0, 0.0, 1.0, 1.12):
        row = []
        for u in (-1.3, -1.0, 0.0, 1.0, 1.3):
            n = (_crown(a + 0.085 * u - 0.09 * v, 1.618 + 0.032 * v) - HEAD_C).normalized()
            p, _ = k.surface(steel, HEAD_C + 0.4 * n, -n)
            row.append(bm.verts.new(p + n * (0.0045 if max(abs(u), abs(v)) <= 1 else -0.004)))
        if rows:
            _strip(bm, rows[-1], row, False)
        rows.append(row)
    return _line_shell(bm, lambda v: -0.006 * (v.co - HEAD_C).normalized())


def _helmet_fittings(add, shell, pane, frame):
    bpy.context.view_layer.update()
    glass = k.body_bvh(pane)
    add("Slot", _visor_mark(glass, 0), "M_Claw", True)
    steel, trim = k.body_bvh(shell), k.body_bvh(frame)
    for a in (-0.29, math.pi - 0.29):  # the card's glint, one before and one behind
        patch = _glint(steel, a)
        add("Glint", patch, "M_Helmet", True, colours={v: (8.0, 1.65, 1.5) for v in patch.verts})
    for s in (1, -1):
        eye = k.side(s) + " eye"
        halo, colours = _halo(glass, s * 0.12)
        add(eye + " glow", halo, "M_Visor", True, eye, "Eyes", colours=colours)
        add(eye, _visor_mark(glass, s * 0.12), "M_Eye", True, eye, "Eyes", "glow." + ("L" if s > 0 else "R"))
        add(eye + " shut", _squint(glass, s), "M_Eye", False, eye, "Eyes", "squint")
        for x, z, front in ((0.098, 1.621, True), (0.205, 1.28, True), (0.104, 1.614, False),
                            (0.208, 1.377, False), (0.072, 1.279, False)):
            d = 1 if front else -1
            p, _ = k.surface(steel, (s * x, -0.5 * d, z), (0, d, 0))
            add("Helmet rivet", k.ellipsoid(p, (0.011,) * 3, (8, 3)), "M_Gold", True)
        p = _pane(s, 0.25)
        n = Vector((p.x, p.y - HEAD_C.y, 0)).normalized()
        p, _ = k.surface(trim, p + 0.05 * n, -n)
        add("Visor rivet", k.ellipsoid(p, (0.011,) * 3, (8, 3)), "M_Gold", True)


def _helmet_fin(s):
    """Fan out from the hinge. Each ray is a ridge on both skins of the same web."""
    root = FIN_ROOT
    tips = [Vector(p) for p in ((0.399, 0.115, 1.716), (0.475, 0.151, 1.495),
                                (0.431, 0.133, 1.351), (0.417, 0.118, 1.212))]
    outline = k.scalloped(root, tips, Vector((0.229, 0.032, 1.300)), sag=0.275)
    fan = [(Vector((0.211, 0.025, 1.562)), False)]
    for i in range(0, len(outline) - 1, 2):
        a, mid, b = outline[i:i + 3]
        # Interpolate a quadratic through the scallop, with an extra fold either side of each ray.
        for t in ((0, 0.10, 0.31, 0.50, 0.69, 0.90) if i < 4 else (0, 0.14, 0.5, 0.86)):
            fan.append((a.lerp(b, t) + (mid - a.lerp(b, 0.5)) * (4 * t * (1 - t)), t == 0))
    fan.append((outline[-1], False))
    bm = bmesh.new()
    for side in (-1, 1):
        centre = bm.verts.new(k.mirror(root + Vector((0, side * 0.014, 0)), s))
        rings = []
        for t in (0.33, 0.70, 1.0):
            ring = []
            for tip, ray in fan:
                p = root.lerp(tip, t)
                p.y += (0.032 + side * (0.012 if ray else 0)) * math.sin(math.pi * t)
                p.y += side * (0.014 - 0.009 * t)
                ring.append(bm.verts.new(k.mirror(p, s)))
            if rings:
                _strip(bm, rings[-1], ring)
            else:
                for i, v in enumerate(ring):
                    bm.faces.new((centre, ring[i - 1], v))
            rings.append(ring)
        if side < 0:
            back = rings[-1]
        else:
            _strip(bm, back, rings[-1])
    return bm


def _fin_shade(bm, s):
    """Dark at the hinge, clear red out at the points, as on the card: the web's colours by vertex."""
    root = k.mirror(FIN_ROOT, s)
    far = max((v.co - root).length for v in bm.verts)
    shade = {v: 0.22 + 0.93 * k.smoothstep(0.12, 0.85, (v.co - root).length / far) for v in bm.verts}
    return {v: (f, f, f * 1.1) for v, f in shade.items()}


def _helmet_crest(add, knobs):
    h = knobs["crest_height"]
    sections = []
    for t, r, lean in ((0, 0.052, 0), (0.30, 0.069, 0.009), (0.62, 0.048, 0.022), (1, 0.004, 0.064)):
        sections.append([Vector((lean + r * math.sin(i * math.pi / 3),
                                 0.017 + 0.069 * t - r * math.cos(i * math.pi / 3), 1.662 + 0.178 * h * t))
                         for i in range(6)])
    crest = _sweep(sections)
    light = {v: ((0.55, 0.62, 0.72), (1.0, 1.0, 1.0), (3.4, 2.3, 1.25))[(i + i // 6) % 3] for i, v in enumerate(list(crest.verts))}
    add("Crest", crest, "M_Crest", label="Crest", colours=light)  # one facet deep, the next one clear
    for s in (1, -1):
        small = k.shard(Vector((s * 0.064, 0.038, 1.646)), Vector((s * 0.32, 0.3, 1)), 0.128, 0.035, 0, 5)
        for v in small.verts:
            v.co.z = 1.646 + (v.co.z - 1.646) * h
        add("Side crest", small, "M_Crest", label="Crest")
        for a, z in ((2.32, 1.598), (2.13, 1.540), (1.99, 1.473)):
            base = _crown(a * s, z)
            n = (base - HEAD_C).normalized()
            spike = k.shard(base - n * 0.016, n + Vector((0, 0.12, 0.2)), 0.11 * knobs["helmet_spike_length"], 0.036, 0.1, 5)
            add("Helmet spike", spike, "M_Spike", label="Helmet spikes")


def _helmet_plume(add):
    axis = Vector((-0.69, 0.12, 0.72)).normalized()
    across = Vector((axis.z, 0, -axis.x)).normalized()
    normal = axis.cross(across)
    across, normal = across * 0.91 + normal * 0.41, normal * 0.91 - across * 0.41  # turned on its quill: red from the side too
    sections, edge = [], []
    for t, width in ((0, 0.023), (0.28, 0.032), (0.56, 0.027), (0.79, 0.017), (1, 0.002)):
        c = PLUME_ROOT + axis * (0.24 * t) - across * (0.012 * math.sin(math.pi * t))
        sections.append([c + across * (width * x) + normal * (d * (1 - t * 0.8))
                         for x, d in ((-1, 0), (-0.64, -0.014), (0.72, -0.013), (1, 0), (0, 0.016))])
        edge.append([c + axis * (0.005 - 0.009 * t) + across * (width * x) + normal * (d * (1 - t * 0.45) + 0.002)
                     for x, d in ((-1.22, 0), (-0.87, -0.017), (-0.50, 0.002), (-0.85, 0.011))])
    add("Feather", _sweep(sections), "M_Fin", label="Feather", bone="plume")
    add("Feather edge", _sweep(edge), "M_Claw", label="Feather", bone="plume")
    c = PLUME_ROOT + axis * 0.159 - across * 0.026
    notch = [c + axis * t + across * w for t, w in ((0.030, -0.003), (0.014, -0.01), (-0.023, 0.017))]
    add("Feather notch", k.slab(notch, normal, 0.023), "M_Claw", label="Feather", bone="plume")


def helmet(body, mats, knobs) -> dict:
    parts = {bone: [] for bone in ("head", "fin.L", "fin.R", "plume", "glow.L", "glow.R", "squint", "smile", "oof")}

    def add(name, bm, material, smooth=False, label="Helmet", group="", bone="head", colours=None):
        ob = k.part(name, bm, mats[material], smooth=smooth, label=label, group=group, colours=colours)
        parts[bone].append(ob)
        return ob

    shell, meridian = _helmet_shell()
    # Polished steel by paint: the sky in its crown, the shade under its curve, and the long glint of the card over its right brow.
    glint = Vector((-0.42, -0.62, 0.66)).normalized()
    sheen = {}
    for v in shell.verts:
        n = (v.co - HEAD_C).normalized()
        high, spot = k.smoothstep(-0.30, 0.85, n.z), math.exp(-(n.angle(glint) / 0.17) ** 2)
        sheen[v] = tuple((0.50 + 0.85 * high) * (1 + gain * spot) for gain in (3.0, 0.7, 0.6))
    dome = add("Helmet", shell, "M_Helmet", True, colours=sheen)
    _helmet_trim(add, meridian)
    pane, frame = _faceplate(add)
    _helmet_fittings(add, dome, pane, frame)
    for s, bone in ((1, "fin.L"), (-1, "fin.R")):
        label = k.side(s) + " helmet fin"
        fin = _helmet_fin(s)
        add(label, fin, "M_Fin", False, label, "Helmet fins", bone, _fin_shade(fin, s))
        for z, slope in ((1.482, 0.87), (1.416, 0.32), (1.363, -0.2)):
            base = Vector((0.245 * s, -0.012, z))
            scale = k.shard(base, Vector((s, 0.52, slope)), 0.112, 0.036, 0.13, 5)
            add("Fin scale", scale, "M_Helmet")
    _helmet_crest(add, knobs)
    _helmet_plume(add)
    _mouth(add, k.body_bvh(body))
    return parts


# ---- Crystal armour -------------------------------------------------------------------------------
def plate(root, direction, normal, length, width):
    """Two pentagonal cross sections and one point. The high centre folds into four broad facets."""
    d = Vector(direction).normalized()
    across = d.cross(normal).normalized()
    up = across.cross(d)
    bm = bmesh.new()
    rows = []
    for t, span, lift in ((0, 0.76, 0.17), (0.38, 1, 0.36)):
        rows.append([bm.verts.new(root + length * t * d + width * (x * across + h * up))
                     for x, h in ((0, lift), (0.5 * span, 0), (0.32 * span, -0.35),
                                  (-0.32 * span, -0.35), (-0.5 * span, 0))])
    bm.faces.new(rows[0])
    _strip(bm, *rows)
    tip = bm.verts.new(root + d * length)
    for i, v in enumerate(rows[1]):
        bm.faces.new((rows[1][i - 1], v, tip))
    return bm


def _diamond(centre, up, normal, width, height, depth, root=0.0):
    """A cut stone with a narrow bevel around its table, aligned to its setting; its back reaches `root` deeper to sit in the skin."""
    x = Vector(up).cross(normal).normalized()
    y = normal.cross(x)
    return _sweep([[centre + normal * h + r * (width * u * x + height * v * y) * 0.5
                    for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))]
                   for r, h in ((0.25 if root else 0.62, -depth - root), (1, 0), (0.56, depth))])


def _limb_plates(s, skin, add):
    """The plates and stones of one side. Returns the innermost epaulette, which lies on the chest, and the lowest
    greave, which lies over the instep."""
    arm, leg = (k.side(s) + suffix for suffix in (" arm spikes", " leg spikes"))

    def tile(name, label, centre, out, direction, length, width, sunk=0.009):
        n = k.mirror(out, s).normalized()
        p, _ = k.surface(skin, k.mirror(centre, s), n)
        d = k.mirror(direction, s).normalized()
        add(name, plate(p - n * sunk, d, n, length, width), label,
            "Arm spikes" if label == arm else "Leg spikes")

    # Few and clear, to read from across a fight: three tall crests fanning out behind, three leaves lying over the front, and
    # red diamonds where the two rows meet.
    for x, y, z, d, length, width in ((0.160, 0.02, 1.06, (0.62, 0.30, 0.72), 0.185, 0.175),
                                      (0.235, 0.01, 1.02, (1, 0.24, 0.52), 0.235, 0.195),
                                      (0.320, 0.005, 0.95, (1, 0.16, 0.12), 0.225, 0.185)):
        tile("Mantle", arm, (x, y, z), (0.56, 0.10, 1), d, length, width)
    n = k.mirror((0.30, -1, 0.55), s).normalized()
    leaves = []
    for x, z, d, length, width in ((0.135, 1.105, (0.25, 0, -1), 0.180, 0.165), (0.215, 1.075, (0.62, 0, -1), 0.235, 0.200),
                                   (0.305, 1.015, (1, 0.05, -0.62), 0.225, 0.195)):
        p, _ = k.surface(skin, (s * x, -0.02, z), n)
        leaf = plate(p, (k.mirror(d, s).normalized() + 0.10 * n).normalized(), n, length, width)
        leaf.normal_update()
        tree = BVHTree.FromBMesh(leaf)
        leaves.append((tree, add("Epaulette", leaf, arm, "Arm spikes")))
    for x, z, size in ((0.150, 1.050, 0.85), (0.235, 1.010, 1.15), (0.325, 0.955, 1.15)):  # set flat into the leaf that lies on top there
        p, _ = k.surface(skin, (s * x, -0.02, z), n)
        hits = [(hit, leaf) for hit, leaf in ((tree.ray_cast(p + 0.3 * n, -n), leaf) for tree, leaf in leaves) if hit[0] is not None]
        (p, out, *_), seat = min(hits, key=lambda hit: hit[0][3])
        out = out if out.dot(n) > 0 else -out
        add("Ruby", _diamond(p + 0.003 * out, k.mirror((0.45, 0, 1), s), out, 0.056 * size, 0.084 * size, 0.013, root=0.012), "Gems", material="M_Gem", seat=seat)
    for i in range(2):
        tile("Bracer", arm, (0.507 - i * 0.019, -0.137 + i * 0.054, 0.73 + i * 0.039),
             (1, -0.21, 0.48), (0.23, 0.81, 1), 0.132 + 0.014 * i, 0.126 + 0.014 * i)
        tile("Hip", leg, (0.298, -0.111 + i * 0.058, 0.508), (1, -0.7, 0.12),
             (0.61, 1, 0.26), 0.153 - 0.012 * i, 0.122 - 0.012 * i, sunk=-0.006)  # proud of the thigh, which swells as it lifts
    # Follow the bend of the knee, down to the instep.
    n = k.mirror((0.49, -1, 0), s).normalized()
    for i, z in enumerate((0.330, 0.270, 0.201)):  # the middle one ends above the ankle, the lowest rides the foot: neither digs in as the shin folds
        p, _ = k.surface(skin, (s * 0.344, -0.055, z), n)
        d = k.mirror((0.10, 0.26 - 0.19 * i, -1), s)
        greave = add("Greave", plate(p - 0.004 * n, d, n, (0.134, 0.117, 0.110)[i], 0.141 - 0.008 * i), leg, "Leg spikes")
    return leaves[0][1], greave


def _tail_ruby(add, seat, p, d, n, length, width):
    """A stone in the leaf `seat`, just where the next one slides under it, on the facet that shows from the front of the curl."""
    face = (n - d * n.dot(d)).normalized()
    side = d.cross(face)
    if side.y > 0:
        side.negate()
    centre = p - 0.009 * n + d * (length * 0.63) + width * (0.095 * face + 0.172 * side)
    face = (face + 0.72 * side).normalized()
    add("Ruby", _diamond(centre, d, face, 0.04, 0.05, 0.017), "Gems", material="M_Gem", seat=seat)


def _spine(skin, add, scale):
    for i, (y, z) in enumerate(((0, 1.135), (0, 1.006), (0, 0.889), (0, 0.781), (0, 0.686), (0.21, 0.49))):
        # The last scale turns down onto the tail.
        n = Vector((0, 1, 0)) if i < 5 else Vector((0, 0.6, 1)).normalized()
        p, _ = k.surface(skin, (0, y, z), n)
        up = Vector((0, -n.z, n.y))
        radius = 0.101 - i * 0.007
        bm = bmesh.new()
        corners = [bm.verts.new(p - 0.025 * n + radius * (up * v + Vector((u, 0, 0))))
                   for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1))]
        bm.faces.new(corners)
        apex = bm.verts.new(p + radius * scale * (1.12 * n - 0.48 * up))
        for j, v in enumerate(corners):
            bm.faces.new((corners[j - 1], v, apex))
        add("Spine", bm, "Back spikes")


def _tail_plates(skin, add, knobs):
    """Both rows of leaves, the hook and the leaves at its end. Returns the hook, which bends with the tail inside it."""
    path = [Vector(p) for p, r in tail_path(knobs)]

    def frame(t):
        i = int(t)
        u = t - i
        p = path[i].lerp(path[i + 1], u)
        d = (path[i + 1] - path[i - 1]).lerp(path[i + 2] - path[i], u).normalized()
        return p, d

    for outer in (False, True):
        count = 10 if outer else 9
        for i in range(count):
            f = i / (count - 1)
            p, tangent = frame(3.14 + 5.2 * f if outer else 1.73 + 5.91 * f)
            top = Vector((-tangent.z, 0, tangent.x)).normalized()
            rear = top.cross(tangent).normalized()
            n = (0.19 * rear - top if outer else top - 0.51 * rear).normalized()
            root, _ = k.surface(skin, p, n)
            d = (tangent + n * ((0.095 if outer else 0.48) + (0.0, 0.14, 0.04, 0.20)[i % 4])).normalized()  # grown, not sawn
            size = (1 - (0.20 if outer else 0.29) * abs(2 * f - 1)) * (1.08, 0.88, 1.12, 0.94)[i % 4]
            length = (0.282 if outer else 0.235) * size * knobs["tail_length"]
            width = 0.156 * size
            leaf = add("Tail leaf", plate(root - 0.009 * n, d, n, length, width), "Tail spikes")
            if i in ((3, 6, 8) if outer else (2, 4, 6, 8)):
                _tail_ruby(add, leaf, root, d, n, length, width)

    # Carry a single hooked crystal around the last bend. The final point curls past the skin.
    sections = []
    for i in range(9, 15):
        p = path[i]
        d = (path[min(i + 1, 14)] - path[i - 1]).normalized()
        x = Vector((0, 1, 0)).cross(d).normalized()
        y = d.cross(x)
        radius = TAIL[i][1] + (0.024, 0.024, 0.022, 0.018, 0.013, 0.009)[i - 9]  # it runs out to a point
        for flare in (0.94, 1.16) if i < 14 else (0.94,):  # each ring opens out over the next one, like the plates before it
            at = p if flare < 1 else p.lerp(path[i + 1], 0.86)
            sections.append([at + flare * radius * (math.cos(j * math.pi / 4) * x + math.sin(j * math.pi / 4) * y) for j in range(8)])
    end = p + Vector((0.082, -0.006, -0.016))
    sections.append([end + (v - p) * 0.065 for v in sections[-1]])
    rings = _sweep(sections)
    hook = add("Hook", rings, "Tail spikes", tint={v: (f, f * 1.03, f * 1.14) for i, v in enumerate(list(rings.verts)) for f in ((0.7, 2.2)[i // 8 % 2],)})
    for lean in (-1, 1):  # it ends in leaves, as the card's tail does
        n = Vector((0.35, lean, 0.1)).normalized()
        add("Tip leaf", plate(path[14] + 0.012 * n, (path[14] - path[13]).normalized() + 0.55 * n, n, 0.135, 0.080), "Tail spikes")
    for out in ((1, 0.23, 0.2), (0.26, -1, 0.22), (-0.4, 0.82, 0.15)):
        n = Vector(out).normalized()
        p, _ = k.surface(skin, path[8], n)
        add("Tuft", plate(p - n * 0.02, Vector((-0.49, -0.22, 1)) + 0.52 * n, n, 0.197, 0.111), "Tail spikes")
    return hook


def _round_disc(p, n, profile, sides):
    matrix = k.frame_to(n, p)
    return _sweep([[matrix @ Vector((r * math.cos(i * math.tau / sides), r * math.sin(i * math.tau / sides), z))
                    for i in range(sides)] for r, z in profile])


def _cut_stone(bm):
    """Bevels a plate or a spine pyramid by paint: a fine light line along every edge that shows, one facet deep and the next one clear,
    each nearly black at its root and lighter towards its point. Returns the colours by vertex."""
    verts = list(bm.verts)
    at = {v: i for i, v in enumerate(verts)}
    leaf = len(verts) == 11
    top = {0, 1, 4, 5, 6, 9, 10} if leaf else {0, 1, 2, 3, 4}
    shows = [f for f in bm.faces if {at[v] for v in f.verts} <= top and not {at[v] for v in f.verts} <= {0, 1, 2, 3}]
    tone = {v: (0.8, 0.45, 0.4, 0.4, 0.45, 3.4, 2.4, 0.4, 0.4, 2.4, 5.0)[at[v]] if leaf else (1.6, 1.6, 1.6, 1.6, 4.6)[at[v]] for v in verts}
    root = sum((v.co for v in verts[:5 if leaf else 4]), Vector()) / (5 if leaf else 4)
    way = verts[-1].co - root
    bm.normal_update()
    bmesh.ops.inset_individual(bm, faces=shows, thickness=0.0055, use_even_offset=True)
    for i, f in enumerate(shows):
        for v in f.verts:
            along = min(1.0, max(0.0, (v.co - root).dot(way) / way.length_squared))
            tone[v] = (0.62, 1.15, 0.85, 1.5)[i % 4] * (0.45 + 1.5 * along)
    return {v: (f * 0.92, f, f * 1.28) for v, f in tone.items()}


SEAT = "seat"  # on a stone: the name of the plate it is set in, whose bone it rides


def armour(body, mats, knobs):
    skin = k.body_bvh(body)
    parts = []

    def add(name, bm, label, group="", material="M_Spike", smooth=False, tint=None, seat=None):
        if tint is None and material == "M_Spike":
            tint = _cut_stone(bm)
        ob = k.part(name, bm, mats[material], smooth=smooth, label=label, group=group, colours=tint)
        if seat:
            ob[SEAT] = seat.name
        parts.append(ob)
        return ob

    # The lowest greave goes with the foot: on the shin it would dig in as the shin folds in the walk. The innermost epaulette goes
    # with the chest: on the arm it would sink into the skin as the arm swings, and leave its stone behind on top.
    (leaf_l, greave_l), (leaf_r, greave_r) = _limb_plates(1, skin, add), _limb_plates(-1, skin, add)
    _spine(skin, add, knobs["back_spike_length"])
    hook = _tail_plates(skin, add, knobs)
    fixed = {"chest": [leaf_l, leaf_r], "foot.L": [greave_l], "foot.R": [greave_r], "skin": [hook]}
    return {"ride": [ob for ob in parts if not any(ob in group for group in fixed.values())], **fixed}


# ---- Claws and equipment --------------------------------------------------------------------------
def claws(body, mats, knobs):
    parts = {}
    for s, side in ((1, "L"), (-1, "R")):
        for bone, kind, seats in (("hand", "hand", finger_tips(s)), ("foot", "toe", toe_tips(s))):
            label = f"{k.side(s)} {kind} claws"
            group = parts[f"{bone}.{side}"] = []
            for p, d in seats:
                if bone == "foot":
                    p += 0.052 * d + 0.016 * _UP
                    d = (d + 0.22 * _UP).normalized()
                    bm = k.claw(p, d, 0.125, 0.044, curl=0.53, rings=6)
                    for v in bm.verts:
                        v.co.z = max(v.co.z, 0.0045)
                else:
                    p = p + 0.016 * d  # seated out on the pad: half of each claw shows
                    bm = k.claw(p, d, 0.080, 0.036, curl=0.54, rings=6)
                    # Round the buried end into each pad, including the shallow upper finger.
                    for v in bm.verts:
                        if (v.co - p).dot(d) < 0.001:
                            v.co = p.lerp(v.co, 0.62) - 0.006 * d
                group.append(k.part(label, bm, mats["M_Claw"], smooth=True, label=label, group="Claws"))
    return parts


IN_THE_FIST = ("Grip", "Strap")  # held parts whose names begin so lie inside the hand or against the arm: the build does not check them for touching the skin


def _equipment(parts, mats, label):
    def add(name, bm, material, smooth=False, teal=False, tint=None):
        # settle_paint multiplies the blue crest paint by these linear colour factors.
        tint = {v: (0.8, 3.1, 0.68) for v in bm.verts} if teal else tint
        parts.append(k.part(name, bm, mats[material], smooth=smooth, label=label, colours=tint))

    return add


def _blade(base, axis, x, front, length, wider=0.0, thick=1.0):
    # Each edge widens slowly and steps back in, the two edges by turns, up to a long point. Keep the cutting
    # edges thin and give each side a second, steeper facet to pick up a sliver of light.
    sections = []
    for t, left, right in ((0, -50, 48), (0.14, -65, 53), (0.20, -53, 56), (0.27, -56, 65), (0.33, -58, 52),
                           (0.40, -65, 54), (0.46, -52, 57), (0.53, -54, 64), (0.59, -56, 50), (0.66, -63, 53),
                           (0.72, -50, 55), (0.78, -50, 58), (0.86, -36, 46), (0.93, -16, 32), (1, 9, 12)):
        mid = 0 if t < 0.8 else (left + right) / 2
        left, right = left - wider, right + wider
        bevel = 13 if t < 1 else 0.5
        z = thick * (1 if t < 1 else 0.12)
        sections.append([base + length * t * axis + 0.0013 * (w * x + h * z * front)
                         for w, h in ((left, 0), (left + bevel, 7), (mid, 17.5), (right - bevel, 7),
                                      (right, 0), (right - bevel, -7), (mid, -17.5), (left + bevel, -7))])
    return _sweep(sections)


def sword(body, mats, knobs):
    parts = []
    add = _equipment(parts, mats, "Sword")
    h, axis, x, front = _grip(1)
    guard = h + axis * 0.125
    length = 0.74 * knobs["sword_length"]
    blade = _blade(guard, axis, x, front, length)
    # The card's blade: pale glass, light along the ridge, one side a shade deeper, set in a thin dark rim all round that keeps its steps
    # crisp against the body and the tail.
    deep, ridge, clear = (0.26, 0.64, 0.84), (1.0, 1.0, 1.0), (0.72, 0.96, 1.0)
    along = (deep, deep, ridge, clear, clear, clear, ridge, deep)
    rim = _blade(guard - 0.006 * axis, axis, x, front, length * 1.02, 6.0, 0.42)  # its foot lies deeper in the guard than the blade's
    add("Blade rim", rim, "M_Blade", tint={v: (0.03, 0.13, 0.32) for v in rim.verts})
    add("Blade", blade, "M_Blade", tint={v: along[i % 8] for i, v in enumerate(list(blade.verts))})
    bow = []
    for i in range(-3, 4):
        t = abs(i) / 3
        p = guard + 0.1 * (i / 3) * x + 0.023 * t * t * axis
        r = 1 - 0.72 * t ** 3
        bow.append([p + r * (a * axis + b * front) for a, b in
                    ((-0.019, -0.016), (-0.019, 0.016), (-0.012, 0.026), (0.012, 0.026),
                     (0.019, 0.016), (0.019, -0.016), (0.012, -0.026), (-0.012, -0.026))])
    add("Crossguard", _sweep(bow), "M_Gold", True)
    for n in (front, -front):
        p = guard + axis * (0.226 * length) + n * 0.021
        add("Blade diamond", _diamond(p, axis, n, 0.055, 0.080, 0.015), "M_Crest", teal=True)
        add("Guard jewel", _diamond(guard + 0.029 * n, axis, n, 0.047, 0.059, 0.014), "M_Crest")
    # The grip comes out under the little finger, its gold pommel below it, as on the card; it leans out to clear the belly in the thrust.
    heel = h - 0.158 * axis + 0.050 * x - 0.014 * front
    grip = [guard - 0.008 * axis, h - 0.054 * axis, heel + 0.005 * axis]
    add("Grip leather", _sweep([[p + 0.022 * (math.cos(i * math.pi / 5) * x + math.sin(i * math.pi / 5) * front)
                                 for i in range(10)] for p in grip]), "M_Leather", True)
    add("Pommel", k.ellipsoid(heel, (0.036,) * 3, (12, 6)), "M_Gold", True)
    return {"hand.L": parts}


def _spiral(c, x, y, n):
    sections = []
    for i in range(48):
        t = i / 47
        r = 0.019 + 0.149 * t
        a = math.pi * (-0.5 + 3.4 * t)
        radial = math.cos(a) * x + math.sin(a) * y
        taper = min(1.0, 0.25 + 9.0 * t, 0.25 + 9.0 * (1.0 - t))  # both ends run out to a point
        sections.append([c + radial * (r + w * taper) + n * (0.045 * (1 - ((r + w * taper) / 0.2) ** 2) + lift * taper)
                         for w, lift in ((-0.010, -0.010), (-0.010, 0.004), (0, 0.008),
                                         (0.010, 0.004), (0.010, -0.010))])
    return _sweep(sections)


def shield(body, mats, knobs):
    parts = []
    add = _equipment(parts, mats, "Shield")
    h, y, out, n = _grip(-1)
    x = -out
    c = h + n * 0.172
    dome = [(0.201, -0.015)] + [(r, 0.045 * (1 - (r / 0.2) ** 2)) for r in (0.201, 0.158, 0.112, 0.062, 0.022)]
    disc = _round_disc(c, n, dome, 32)
    add("Blue dome", disc, "M_Shield", True, tint={v: (0.82 + 2.1 * (v.co - c).dot(0.8 * y + 0.5 * x),) * 3 for v in disc.verts})  # enamel: lighter to the sky
    add("Backing", _round_disc(c, n, ((0.211, -0.033), (0.216, -0.028), (0.216, -0.009)), 32), "M_Steel", True)
    rim = []
    for i in range(32):
        radial = math.cos(i * math.tau / 32) * x + math.sin(i * math.tau / 32) * y
        rim.append([c + radial * r + n * z for r, z in ((0.19, -0.02), (0.19, 0.010), (0.198, 0.019),
                                                       (0.226, 0.019), (0.235, 0.010), (0.235, -0.026), (0.226, -0.035))])
    ring = _sweep(rim, True)
    # Turned steel: two bright fans of light across the ring, the shade between them.
    add("Rim", ring, "M_Steel", True, tint={v: (0.62 + 1.7 * max(0.0, math.cos(2 * (i // 7) * math.tau / 32 - 2.0)) ** 3,) * 3 for i, v in enumerate(list(ring.verts))})
    for i in range(8):
        a = math.pi * (i / 4 + 0.0625)
        p = c + 0.212 * (x * math.cos(a) + y * math.sin(a)) + 0.018 * n
        add("Rivet", k.ellipsoid(p, (0.012,) * 3, (7, 3)), "M_Steel", True)
    add("Spiral", _spiral(c, x, y, n), "M_Glow", True)
    add("Shield diamond", _diamond(c + n * 0.056, y, n, 0.069, 0.09, 0.026), "M_Crest", teal=True)
    add("Boss", k.ellipsoid(c - n * 0.035, (0.026,) * 3, (8, 4)), "M_Gold", True)
    for s in (-1, 1):
        p = c + 0.136 * s * y - 0.038 * n
        add("Strap", k.slab([p + a * x + b * y for a, b in
                             ((-0.10, -0.017), (0.10, -0.017), (0.10, 0.017), (-0.10, 0.017))], n, 0.023), "M_Leather")
        foot, top = h + 0.136 * s * y, p + 0.004 * n  # a broad leather band from the back of the shield to the grip, no stilt
        add("Grip mount", _sweep([[q + a * x + b * y for a, b in ((-w, -0.010), (w, -0.010), (w, 0.010), (-w, 0.010))]
                                  for q, w in ((foot - 0.014 * n, 0.020), (foot.lerp(top, 0.5), 0.030), (top, 0.062))]), "M_Leather")
    add("Grip bar", k.tube([h - 0.141 * y, h + 0.141 * y], 0.022, 8), "M_Leather", True)
    return {"hand.R": parts}
