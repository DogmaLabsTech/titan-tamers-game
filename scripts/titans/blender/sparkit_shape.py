"""Sparkit's shape (build_sparkit.py paints and moves it): the points of its skeleton, the soft blobs under the fur, and
the fur itself where it makes the outline: big flat pointed locks (tufts) on cheeks, crown, ruff, belly, rump and tail.

A tuft is a closed leaf of its own, pressed into the dense sculpt and fused with it into one skin (fuse), so paint, relief,
weights and the light run over it without a seam. Locks grown from metaballs (storm_kit.locks) melt into dough at this
size. Few and big: from a fight's distance a tuft under 3 cm is not seen. Metres, front faces -Y, +X the titan's own left.
"""

import math

import bmesh
import bpy
import limb_kit as lk
import titan_kit as k
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HEAD = Vector((0.0, -0.13, 0.56))
MUZZLE = Vector((0.0, -0.315, 0.485))
FRONT = [(0.095, -0.08, 0.215), (0.10, -0.04, 0.135), (0.10, -0.08, 0.055), (0.10, -0.150, 0.02)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.105, 0.16, 0.215), (0.11, 0.225, 0.13), (0.105, 0.21, 0.055), (0.105, 0.138, 0.02)]  # hip, knee, hock, toe
TAIL = [((0.0, 0.25, 0.28), 0.05), ((0.0, 0.35, 0.33), 0.062), ((0.005, 0.42, 0.44), 0.092), ((0.01, 0.43, 0.58), 0.112),
        ((0.015, 0.38, 0.70), 0.095)]
TOE = 0.05  # how far apart the toes are
MITTEN = (0.060, 0.074, 0.044)  # half a paw: wider than its leg and round
EAR_BASE = Vector((0.154, -0.135, 0.685))
EAR_TIP = Vector((0.225, -0.12, 0.889))
EYE = Vector((0.66, -1.0, 0.03))  # from HEAD, the way the left eye looks
EYE_SIZE = (0.046, 0.056)
VOXEL = 0.006
FUSE_VOXEL = 0.005
RELAX = 12


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


def blobs() -> list:
    """The kitten under its fur: a round head as wide as its body, full cheeks, a short barrel on short legs."""
    out: list = k.labelled("Chest", [((0, -0.04, 0.27), (0.165, 0.145, 0.15))])
    out += [((0, 0.07, 0.265), (0.165, 0.16, 0.145))]
    out += k.labelled("Rump", [((0, 0.17, 0.26), (0.165, 0.125, 0.145))])
    out += k.labelled("Neck", k.chain((0, -0.06, 0.34), (0, -0.10, 0.44), 0.145, 0.15, 2))
    out += k.labelled("Head", [(tuple(HEAD), (0.208, 0.225, 0.197)), ((0, -0.11, 0.665), (0.18, 0.15, 0.10))])
    out += k.labelled("Muzzle", [(tuple(MUZZLE), (0.082, 0.066, 0.052))])
    for s in (1, -1):
        out += k.labelled(f"{k.side(s)} cheek", [(tuple(sx((0.150, -0.150, 0.462), s)), (0.122, 0.092, 0.086))], "Cheeks")
        out += lk.fore_leg(FRONT, s, thick=0.052, build=0.8, paw=MITTEN) + lk.hind_leg(HIND, s, thick=0.055, build=0.85, paw=MITTEN)
        out += k.labelled(f"{k.side(s)} ear", [(tuple(sx(EAR_BASE, s)), (0.079, 0.065, 0.068))], "Ears")
    out += k.labelled("Tail", k.path_chain([(p, r * 0.8) for p, r in TAIL], steps=4))
    return out


# ---- the fur --------------------------------------------------------------------------------
def sweep(path, face, width: float, thick: float, *, point: float = 0.62, cup: float = 0.0, belly: float = 0.32,
          base: float = 0.62, rings: int = 10, sides: int = 12) -> bmesh.types.BMesh:
    """One closed leaf along `path` (0 its root to 1 its tip -> a point), its broad side towards `face` (0 to 1 -> a way):
    `width` across at `belly` of its length, `base` of that at its root, ending in a point (`point` under 1: full and round
    almost to its tip). `cup` hollows the broad side (an ear)."""
    bm = bmesh.new()
    loops = []
    for i in range(rings):
        t = i / rings
        full = base + (1.0 - base) * math.sin(math.pi / 2 * t / belly) if t < belly else (1.0 - (t - belly) / (1.0 - belly)) ** point
        c = path(t)
        along = (path(t + 0.01) - path(t - 0.01)).normalized()
        up = face(t)
        up = (up - along * up.dot(along)).normalized()
        wide = along.cross(up)
        w, h = width * 0.5 * full, thick * 0.5 * (full ** 0.7)
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            x, y = math.cos(a), math.sin(a)
            if cup and y > 0:
                y -= cup * (1.0 - x * x) * math.sin(math.pi * min(1.0, 0.25 + t * 0.8))
            ring.append(bm.verts.new(c + wide * (x * w) + up * (y * h)))
        loops.append(ring)
    tip = bm.verts.new(path(1.0))
    for a, b in zip(loops, loops[1:]):
        for j in range(sides):
            bm.faces.new((a[j], a[(j + 1) % sides], b[(j + 1) % sides], b[j]))
    for j in range(sides):
        bm.faces.new((loops[-1][j], loops[-1][(j + 1) % sides], tip))
    bm.faces.new(loops[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def leaf(root, out, face, length: float, width: float, thick: float, *, curl: float = 0.0, side: float = 0.0, **how) -> bmesh.types.BMesh:
    """A sweep from `root` along `out`: `curl` bends its tip towards `face` (- away from it), `side` across it, shares of the
    length."""
    root, out, face = Vector(root), Vector(out).normalized(), Vector(face)
    face = (face - out * face.dot(out)).normalized()
    across = out.cross(face).normalized()
    return sweep(lambda t: root + (out * t + face * (curl * t * t * t) + across * (side * t * t * t)) * length, lambda _t: face, width, thick, **how)


def tuft(bvh: BVHTree, inside, way, grow, length: float, width: float, *, thick: float = 0.5, sink: float = 0.25, lift: float = 0.35, **how) -> bmesh.types.BMesh:
    """A lock of fur where the ray from `inside` along `way` leaves the skin: it lies over the skin along `grow`, its tip
    standing off it by `lift` (0 flat on it, 1 straight out), rooted `sink` of its length under the skin."""
    at, n = k.surface(bvh, inside, way)
    grow = Vector(grow).normalized()
    along = (grow - n * grow.dot(n)).normalized()
    out = (along * (1.0 - lift) + n * lift).normalized()
    return leaf(at - out * (length * sink) - n * (width * thick * 0.3), out, n, length * (1.0 + sink), width, width * thick, **how)


def ears() -> list:
    """Wide, low triangles, hollow in front, their outer edge round."""
    out = []
    for s in (1, -1):
        base, tip = sx(EAR_BASE, s), sx(EAR_TIP, s)
        way = tip - base
        root = base - way * 0.25
        out.append(leaf(root, way, (0.6 * s, -1, 0), (tip - root).length, 0.212, 0.13,
                        point=0.65, cup=1.68, belly=0.28, base=0.95, rings=16, sides=24))
    return out


def head_fur(bvh: BVHTree) -> list:
    """Overlap broad locks around the cheeks and chin, wrap the nape (behind the ruff the skull stays smooth: a flap there hangs like a
    dog's ear), then a tousled crown and two small leaves in front of each ear."""
    out = []
    for s in (1, -1):
        # Place the tips on the face outline independently of the cheeks' surface normals.
        for root, tip, width in (
            ((0.15, -0.095, 0.651), (0.282, 0.0, 0.622), 0.12),
            ((0.16, -0.100, 0.587), (0.328, 0.01, 0.557), 0.13),
            ((0.16, -0.110, 0.533), (0.342, 0.0, 0.480), 0.14),
            ((0.15, -0.135, 0.485), (0.332, -0.03, 0.403), 0.145),
            ((0.117, -0.200, 0.461), (0.238, -0.145, 0.352), 0.14),
            ((0.072, -0.235, 0.456), (0.14, -0.215, 0.342), 0.13),
            ((0.024, -0.255, 0.445), (0.046, -0.258, 0.325), 0.12),
        ):
            start = sx(root, s)
            way = sx(tip, s) - start
            aside = min(1.0, tip[0] / 0.28)
            out.append(leaf(start, way, (0.45 * s * aside, -1, -0.35), way.length, width, 0.092,
                            point=0.42, belly=0.52, curl=0.10, side=0.13 * s * aside))
    for x, z, length in ((-1.5, 0.17, 0.15), (-0.83, 0.05, 0.17), (-0.37, 0.3, 0.14), (0, -0.05, 0.18), (0.37, 0.25, 0.14), (0.83, 0.05, 0.17), (1.5, 0.17, 0.15),
                         (-0.6, 0.75, 0.15), (0.05, 0.85, 0.16), (0.65, 0.7, 0.15)):
        out.append(tuft(bvh, HEAD, (x, 1, z), (x * 0.45, 0.1, -1), length, 0.152,
                        lift=0.20 if z < 0.5 else -0.12, thick=0.5 if z < 0.5 else 0.4, point=0.44, belly=0.52, curl=0.10 if z < 0.5 else -0.15))  # the top ones lie flat
    for x, y, length, width, side in ((-0.42, -0.25, 0.09, 0.10, 0.3), (-0.12, -0.35, 0.125, 0.125, 0.35), (0.16, -0.30, 0.105, 0.13, 0.59), (0.05, 0.2, 0.11, 0.13, 0.3), (0.45, 0.0, 0.08, 0.10, 0.3)):
        out.append(tuft(bvh, HEAD, Vector((x, y, 1)), Vector((0.55 + x * 0.6, 0.45, 0.6)), length, width, lift=0.54, side=side, point=0.43, thick=0.76))
    for s in (1, -1):
        for x, z in ((0.123, 0.703), (0.158, 0.68)):
            at = sx((x, -0.183, z), s)
            out.append(leaf(at, Vector((0.35 * s, -0.25, 1)), Vector((0, -1, 0.2)), 0.108, 0.07, 0.06, point=0.48))
    return out


def clump(root: Vector, tip: Vector, face: Vector, width: float, side: float) -> list:
    """A lock that ends in three round tips, the middle one longest: one broad tip alike all round reads as a petal or a scale."""
    way = tip - root
    across = way.cross(face).normalized()
    out = [leaf(root, way, face, way.length, width * 0.78, width * 0.36, point=0.52, belly=0.55, curl=0.14, side=0.10 * side)]
    for turn, share in ((1, 0.90), (-1, 0.82)):
        end = tip + across * (turn * width * 0.36) - way * (1.0 - share)
        start = root + across * (turn * width * 0.22)
        out.append(leaf(start, end - start, face, (end - start).length, width * 0.62, width * 0.32, point=0.50, belly=0.6, curl=0.12, side=0.06 * turn))
    return out


def skirt(locks: list, high: float, low: float, inner: float, outer: float, flat: float = 0.0) -> list:
    """One layer of overlapping locks round the body, rooted at `high`, tips at `low`; `inner` and `outer` are shares of the
    body's oval. locks: [(degrees round from the chest to its own left, width, how much further down its tip reaches)], both
    sides alike but for a few degrees, so it is hair and not a row of tiles. `flat`: broad smooth locks that thick (a share of
    their width) instead of clumps."""
    out = []
    middle, half = Vector((0, 0.072, 0)), Vector((0.225, 0.288, 0))
    for turn, width, reach in locks:
        for s in (1, -1):
            a = math.radians(turn * s + (0 if s == 1 else 7))
            d = Vector((math.sin(a) * half.x, -math.cos(a) * half.y, 0))
            root = middle + d * inner + Vector((0, 0, high + reach * 0.3 - 0.09 * max(0.0, -math.cos(a))))  # sunk where the back slopes away
            tip = middle + d * outer + Vector((0, 0.03, low - reach))
            face = d + Vector((0, 0, 0.05))
            if flat:
                way = tip - root
                out.append(leaf(root, way, face, way.length, width, width * flat, point=0.42, belly=0.55, curl=0.04, side=0.10 * s))
            else:
                out += clump(root, tip, face, width, s)
    return out


def body_fur() -> list:
    """The ruff's clumps over the shoulders, broad smooth fur on the flanks, the clumps of the belly's fringe, which hides all but
    the paws, and the rump's sweep."""
    out = skirt([(24, 0.22, 0.0), (72, 0.25, 0.03), (112, 0.24, 0.0), (155, 0.26, 0.02)], 0.34, 0.150, 0.72, 1.10, flat=0.42)
    out += skirt([(50, 0.22, 0.045), (98, 0.19, 0.0), (142, 0.22, 0.03)], 0.40, 0.245, 0.68, 1.10)
    out += skirt([(10, 0.15, -0.055), (36, 0.16, -0.022), (64, 0.15, -0.052), (92, 0.18, -0.010), (120, 0.15, -0.045), (146, 0.17, -0.014), (170, 0.15, -0.038)],
                 0.23, 0.07, 0.80, 1.05)
    for x, low, width in ((-0.095, 0.27, 0.13), (0.085, 0.235, 0.15), (-0.015, 0.175, 0.20)):  # the bib: one big lock over two
        root = Vector((x * 0.7, -0.12, 0.40))
        way = Vector((x * 1.2, -0.255 - (0.018 if width > 0.18 else 0.0), low)) - root
        out.append(leaf(root, way, Vector((x * 2, -1, 0.3)), way.length, width, 0.09, point=0.54, belly=0.45, curl=0.02, side=0.1))
    for x in (-0.09, 0.0, 0.09):
        out.append(leaf(Vector((x, 0.13, 0.36)), Vector((x * 0.9, 1, -0.28)), Vector((x * 2, 0.3, 1)), 0.17, 0.15, 0.09, point=0.48, belly=0.45))
    return out


PLUME = TAIL + [((0.02, 0.325, 0.780), 0.090), ((0.02, 0.250, 0.790), 0.070), ((0.02, 0.185, 0.755), 0.03)]  # on past the last bone: the curl


def on_plume(u: float) -> tuple:
    """The plume's line at `u` (0 root, 1 the curl's end; a smooth curve through PLUME): (point, how thick there)."""
    u = max(0.0, min(0.9999, u)) * (len(PLUME) - 1)
    i, t = int(u), u - int(u)
    p = [Vector(PLUME[max(0, min(len(PLUME) - 1, i + j))][0]) for j in (-1, 0, 1, 2)]
    at = 0.5 * (2 * p[1] + (p[2] - p[0]) * t + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * t * t + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * t ** 3)
    return at, PLUME[i][1] * (1 - t) + PLUME[i + 1][1] * t


def streamer(start: float, end: float, turn: float, width: float, lift: float = 0.034) -> bmesh.types.BMesh:
    """A long lock that runs along the plume from `start` to `end` of it, `turn` degrees round it (0 its left, 90 its outer
    side), hugging it and only its tip leaving it, by `lift` metres."""
    def way(u: float, t: float) -> Vector:
        along = (on_plume(u + 0.02)[0] - on_plume(u - 0.02)[0]).normalized()
        a = math.radians(turn + 28 * t)
        side = (Vector((1, 0, 0)) - along * along.x).normalized()
        return side * math.cos(a) + side.cross(along) * math.sin(a)

    def path(t: float) -> Vector:
        u = start + (end - start) * t
        at, thick = on_plume(u)
        return at + way(u, t) * (thick * (0.62 + 0.25 * t) + lift * max(0.0, t - 0.5) / 0.5)

    return sweep(path, lambda t: way(start + (end - start) * t, t), width, width * 0.6, point=0.42, belly=0.55, base=0.45, rings=16)


def tail_fur() -> list:
    """The plume: long locks running along it, each over a third of it or more, and one big curl over the top."""
    out = [streamer(0.02, 0.38, turn, width, 0.0) for turn, width in ((-20, 0.11), (95, 0.13), (200, 0.11))]
    # 0.86 (6 of PLUME's 7 pieces): these places are shares of the plume without the hooked end of its curl
    out += [streamer(start * 0.86, end * 0.86, turn, width, 0.0 if 170 < turn < 300 else 0.034) for start, end, turn, width in (
        (0.20, 0.62, 40, 0.15), (0.26, 0.70, 140, 0.16), (0.22, 0.60, 255, 0.13), (0.30, 0.66, 330, 0.14),
        (0.40, 0.84, 88, 0.19), (0.42, 0.80, 0, 0.16), (0.44, 0.78, 185, 0.16), (0.46, 0.76, 275, 0.14))]
    out += [streamer(start, end, turn, 0.125, 0.055) for start, end, turn in ((0.28, 0.46, 65), (0.40, 0.58, 125), (0.50, 0.69, 60), (0.60, 0.78, 115))]  # its scalloped outer edge
    curl = sweep(lambda t: on_plume(0.45 + 0.55 * t)[0], lambda _t: Vector((0, 0.3, 1)), 0.215, 0.165, point=0.5, belly=0.5, base=0.8, rings=26, sides=16)
    return out + [curl]


def fuse(body: bpy.types.Object, parts: list) -> None:
    """Joins the leaves to the dense sculpt and makes one even skin of it all, its soles cut flat again."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for one in parts:
        me = bpy.data.meshes.new("Tuft")
        one.to_mesh(me)
        one.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    bm.to_mesh(body.data)
    bm.free()
    k.remesh_and_sole(body, FUSE_VOXEL, True, 4)
    skin_only(body)


def skin_only(body: bpy.types.Object) -> None:
    """Drops the closed pockets the remesh leaves between two locks: nobody sees them, and the heat weights fail on them."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    left, pieces = set(bm.verts), []
    while left:
        todo = [left.pop()]
        piece = list(todo)
        while todo:
            near = {e.other_vert(v) for v in (todo.pop(),) for e in v.link_edges} & left
            left -= near
            todo += near
            piece += near
        pieces.append(piece)
    pieces.sort(key=len)
    print("pockets dropped:", [len(piece) for piece in pieces[:-1]])
    bmesh.ops.delete(bm, geom=[v for piece in pieces[:-1] for v in piece], context="VERTS")
    bm.to_mesh(body.data)
    bm.free()


def press(body: bpy.types.Object) -> None:
    """soft_body's `shape` step: the fur, then the small forms."""
    bvh = k.body_bvh(body)
    fuse(body, ears() + head_fur(bvh) + body_fur() + tail_fur())
    for s in (1, -1):
        lk.toe_clefts(body, sx(FRONT[3], s), width=TOE, depth=0.022)
        lk.toe_clefts(body, sx(HIND[3], s), width=TOE, depth=0.022)
        k.eye_socket(body, HEAD, Vector((EYE.x * s, EYE.y, EYE.z)), EYE_SIZE)


def sculpt(name: str, tris: int) -> bpy.types.Object:
    """The finished grey body."""
    body = k.soft_body(name, blobs(), VOXEL, tris, relax=RELAX, shape=press)
    k.iron_folds(body)
    return body
