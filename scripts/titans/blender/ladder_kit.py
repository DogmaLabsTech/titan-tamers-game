"""Extra parts for the ladder titans (Rooktan, Gnashor, Skarn, Abyssa, Obsidraan,
Crownadon), on top of titan_kit.py.

- `plate(...)` / `plate_on(...)`: a low, flat-faced stone plate (fewer triangles than k.rock, for armour
  laid over a body: Rooktan's chest and fists, Obsidraan's crystal blocks).
- `slab_on(...)`: a flat chamfered polygon slab on the skin (Rooktan's chest slabs, Obsidraan's armour,
  Crownadon's armour plates, Skarn's shin scales).
- `moss_clumps(...)` / `moss_cap(...)`: moss over a stone (Rooktan's head and shoulder boulders).
- `crystal(...)`: a sharp faceted crystal spike (Obsidraan's shards, Crownadon's crown).
- `feather(...)`: a long blunt-ended wing feather, a flattened tapering solid (Skarn's and Crownadon's wings).
- `suckers(...)`: round suckers along a tentacle's underside (Abyssa builds its tentacle paths itself).
- `join(...)`: many small pieces joined into one part.
- `outward(...)`: turns every closed piece of a part outward (a folded lightning zigzag, Skarn's bolts).
- `axis_turn(...)`, `lowest_skin(...)`: a turn about any axis as pose angles; a floater's ground check.
Front faces -Y, +X is the titan's own left, as in titan_kit.
"""

import math
import random

import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

import titan_kit as k


def plate(centre, half, seed: int = 0, lumps: float = 0.12, rot: Matrix | None = None) -> bmesh.types.BMesh:
    """A flat-faced stone plate: an icosphere of one subdivision (80 faces), corners pushed in or out
    by up to `lumps`, its underside flattened, sized `half` (x, y across, z its thickness)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        v.co = n * (1.0 + lumps * (rnd.random() * 2 - 1))
        v.co.z = max(v.co.z, -0.5)
    bmesh.ops.scale(bm, vec=Vector(half), verts=bm.verts)
    if rot is not None:
        bmesh.ops.transform(bm, matrix=rot.to_4x4(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(centre), verts=bm.verts)
    return bm


def plate_on(bvh, inside, out, half, sink: float = 0.4, seed: int = 0, lumps: float = 0.12, spin: float = 0.0,
             subdiv: int = 1) -> bmesh.types.BMesh:
    """A plate sitting on the skin where a ray from `inside` towards `out` leaves it, its flat
    underside along the skin, sunk by `sink` of its thickness so it never floats; `spin` turns it
    about the skin's normal (degrees). subdiv 2 is k.rock's rounder boulder."""
    loc, nrm = k.surface(bvh, inside, out)
    m = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3() @ Matrix.Rotation(math.radians(spin), 3, "Z")
    centre = loc + nrm * Vector(half)[2] * (1.0 - sink - 0.45)
    if subdiv >= 2:
        return k.rock(centre, half, seed, lumps, m)
    return plate(centre, half, seed, lumps, m)


def slab_on(bvh, inside, out, half, sides: int = 6, seed: int = 0, sink: float = 0.4, bevel: float = 0.78,
            spin: float = 0.0) -> bmesh.types.BMesh:
    """A big flat armour slab on the skin (Rooktan's chest and belly plates): an uneven polygon of
    `sides` corners, half sizes `half` (x, y across, z its thickness), its top face smaller by
    `bevel` (a chamfered edge that catches the light), laid on the skin where a ray from `inside`
    towards `out` leaves it, sunk by `sink` of its thickness."""
    rnd = random.Random(seed)
    loc, nrm = k.surface(bvh, inside, out)
    rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3() @ Matrix.Rotation(math.radians(spin), 3, "Z")
    hx, hy, hz = half
    ring = []
    for i in range(sides):
        a = 2 * math.pi * (i + 0.5 * rnd.random() - 0.25) / sides
        r = 1.0 + 0.12 * (rnd.random() * 2 - 1)
        ring.append((math.cos(a) * hx * r, math.sin(a) * hy * r))
    bm = bmesh.new()
    low = [bm.verts.new((x, y, -hz * 0.5)) for x, y in ring]
    mid = [bm.verts.new((x, y, hz * 0.55)) for x, y in ring]
    top = [bm.verts.new((x * bevel, y * bevel, hz)) for x, y in ring]
    for r0, r1 in ((low, mid), (mid, top)):
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    cb, ct = bm.verts.new((0, 0, -hz * 0.5)), bm.verts.new((0, 0, hz * 1.05))
    for i in range(sides):
        j = (i + 1) % sides
        bm.faces.new((low[j], low[i], cb))
        bm.faces.new((top[i], top[j], ct))
    m = rot.to_4x4()
    m.translation = loc + nrm * (hz * (0.5 - sink))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def moss_clumps(bvh, centre, half, up, mats: dict, name: str, label: str, count: int = 5, seed: int = 0,
                moss: str = "M_Moss", lichen: str = "M_Lichen", lichen_share: float = 0.35) -> list:
    """Soft clumps of moss over the top of a stone (`centre`, `half` its half sizes, `up` the side the
    moss grows on): `count` lumpy rounded cushions placed by rays onto the stone's surface (bvh is the
    stone's own tree), a few of them with a flat orange lichen patch on top. Smooth, never faceted.
    Only the even clumps (the middle one first) can carry lichen, each with chance 2 * lichen_share
    (capped at 1): lichen_share is the share of all clumps on average, at most 0.5."""
    rnd = random.Random(seed)
    up = Vector(up).normalized()
    parts = []
    size = (Vector(half).x + Vector(half).y) * 0.5
    for i in range(count):
        a = 2 * math.pi * (i / count + 0.15 * rnd.random())
        r = 0.0 if i == 0 else 0.62
        side_ = k.frame_to(up, Vector((0, 0, 0))).to_3x3()
        d = (up + side_ @ Vector((math.cos(a) * r, math.sin(a) * r, 0.0))).normalized()
        hit, hn, _, _ = bvh.ray_cast(Vector(centre) + d * size * 3, -d)
        if hit is None:
            continue
        rot = k.frame_to(hn, Vector((0, 0, 0))).to_3x3()
        cs = size * (0.78 if i == 0 else 0.42) * (0.85 + 0.3 * rnd.random())
        bm = k.ellipsoid(hit + hn * cs * 0.02, Vector((cs, cs * 0.9, cs * 0.38)), (10, 5), rot)
        for v in bm.verts:  # lumpy cushion
            v.co += (v.co - hit).normalized() * cs * 0.12 * (rnd.random() - 0.5)
        parts.append(k.part(f"{name}Moss{i}", bm, mats[moss], smooth=True, label=label, group="Moss"))
        if lichen and rnd.random() < lichen_share * 2 and i % 2 == 0:
            ls = cs * 0.45
            parts.append(k.part(f"{name}Lichen{i}", k.ellipsoid(hit + hn * (cs * 0.4), Vector((ls, ls * 0.8, ls * 0.22)), (8, 4), rot),
                                mats[lichen], smooth=True, label=label, group="Moss"))
    return parts


def crystal(base, direction, length: float, radius: float, sides: int = 5, twist: float = 0.0,
            lean: float = 0.0) -> bmesh.types.BMesh:
    """A sharp crystal spike: a prism of `sides` flat faces with a pointed, faceted tip (the top
    fifth), slightly wider in the middle; `lean` bends the tip sideways (metres per metre)."""
    bm = bmesh.new()
    rings = []
    for z, r in ((0.0, 0.9), (0.45, 1.0), (0.78, 0.8)):
        rings.append([bm.verts.new((radius * r * math.cos(2 * math.pi * i / sides + twist),
                                    radius * r * math.sin(2 * math.pi * i / sides + twist), length * z))
                      for i in range(sides)])
    tip = bm.verts.new((0.0, 0.0, length))
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(sides):
            bm.faces.new((r0[i], r0[(i + 1) % sides], r1[(i + 1) % sides], r1[i]))
    for i in range(sides):
        bm.faces.new((rings[-1][i], rings[-1][(i + 1) % sides], tip))
    bm.faces.new(rings[0][::-1])
    if lean:
        for v in bm.verts:
            t = v.co.z / length
            v.co.x += lean * length * t * t
    d = Vector(direction).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((0, 1, 0))
    bmesh.ops.transform(bm, matrix=k.frame_to(d, Vector(base), up), verts=bm.verts)
    return bm


def feather(root, direction, flat, length: float, width: float, thickness: float = 0.02, curl: float = 0.06,
            steps: int = 7, sides: int = 6) -> bmesh.types.BMesh:
    """A long wing feather: a flattened tapering solid from `root` along `direction`, `width` wide
    across `flat`'s side (its broad face faces `flat`), widest a third of the way out, ending in a
    blunt end (it narrows past 0.62 of its length, then a short cone closes it), curling towards `flat` by `curl` of its length at the tip."""
    d = Vector(direction).normalized()
    nrm = Vector(flat)
    nrm = (nrm - d * nrm.dot(d)).normalized()
    across = d.cross(nrm).normalized()
    bm = bmesh.new()
    rings = []
    for i in range(steps):
        t = i / steps
        c = Vector(root) + d * (length * t) + nrm * (curl * length * t * t)
        w = width * 0.5 * (0.6 + 0.4 * math.sin(math.pi * min(1.0, t * 1.5)))
        if t > 0.62:  # narrowing to a blunt end (a short cone closes it): never a long spike
            w *= math.sqrt(max(0.0, 1.0 - ((t - 0.62) / 0.4) ** 2))
        th = thickness * 0.5 * (1.0 - 0.6 * t)
        rings.append([bm.verts.new(c + across * (math.cos(2 * math.pi * j / sides) * w)
                                   + nrm * (math.sin(2 * math.pi * j / sides) * th)) for j in range(sides)])
    tip = bm.verts.new(Vector(root) + d * length + nrm * (curl * length))
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(sides):
            bm.faces.new((r0[j], r0[(j + 1) % sides], r1[(j + 1) % sides], r1[j]))
    for j in range(sides):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % sides], tip))
    bm.faces.new(rings[0][::-1])
    return bm


def suckers(path: list, below, mat, name: str, label: str, group: str, every: int = 1, size: float = 0.45,
            skip: int = 1) -> list:
    """Round suckers along the underside (`below`, a direction or a function of the path's direction there) of a tentacle path: one flattened disc per path
    point after `skip`, `size` of the radius there, sunk half into the skin."""
    parts = []
    for i in range(skip, len(path) - 1, every):
        c, r = Vector(path[i][0]), path[i][1]  # a path_chain blob's radius is its surface's
        nxt = Vector(path[i + 1][0])
        d = (nxt - c).normalized()
        b = Vector(below(d)) if callable(below) else Vector(below)  # below(d): the underside where the path runs along d
        down = (b - d * b.dot(d)).normalized()
        rot = k.frame_to(down, Vector((0, 0, 0))).to_3x3()
        rr = r * size
        parts.append(k.part(f"{name}{i}", k.ellipsoid(c + down * (r * 0.98), Vector((rr, rr, rr * 0.8)), (12, 6), rot), mat,
                            smooth=True, label=label, group=group))
    return parts


def moss_cap(stone: bmesh.types.BMesh, up, mats: dict, name: str, label: str, lift: float = 0.38, grow: float = 1.07,
             seed: int = 0, lichen: int = 3, moss: str = "M_Moss", lichen_mat: str = "M_Lichen") -> list:
    """A blanket of moss draped over the top half of a stone (Rooktan's boulders): a copy of the stone,
    grown by `grow` and lifted along `up` by `lift` of its height there, so it stands out of the stone
    over its upper part and sinks into it below; its corners pushed in or out a little so the edge is
    ragged, smooth-shaded (soft moss over a faceted stone). `lichen` orange patches lie on it, found
    by rays from above. Call before the stone's bmesh is turned into a part."""
    rnd = random.Random(seed)
    up = Vector(up).normalized()
    bm = stone.copy()
    centre = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    heights = [(v.co - centre).dot(up) for v in bm.verts]
    tall = max(heights) - min(heights)
    for v in bm.verts:
        d = v.co - centre
        v.co = centre + d * grow + up * (tall * lift) + d.normalized() * tall * 0.05 * (rnd.random() - 0.5)
    bvh = BVHTree.FromBMesh(bm)
    parts = [k.part(f"{name}Moss", bm, mats[moss], smooth=True, label=label, group="Moss")]
    size = tall * 0.5
    side_axes = k.frame_to(up, Vector((0, 0, 0))).to_3x3()
    for i in range(lichen):
        a = 2 * math.pi * (i / max(1, lichen) + 0.2 * rnd.random())
        r = 0.25 + 0.35 * rnd.random()
        d = (up + side_axes @ Vector((math.cos(a) * r, math.sin(a) * r, 0.0))).normalized()
        hit, hn, _, _ = bvh.ray_cast(centre + d * tall * 4, -d)
        if hit is None:
            continue
        ls = size * (0.22 + 0.12 * rnd.random())
        rot = k.frame_to(hn, Vector((0, 0, 0))).to_3x3()
        parts.append(k.part(f"{name}Lichen{i}", k.ellipsoid(hit, Vector((ls, ls * 0.8, ls * 0.18)), (8, 4), rot),
                            mats[lichen_mat], smooth=True, label=label, group="Moss"))
    return parts


def join(bms: list, what: str) -> bmesh.types.BMesh:
    """Joins bmeshes into the first (the others are freed): many small pieces become one part."""
    if not bms:
        raise RuntimeError(f"ladder_kit.join: no pieces for {what}")
    import bpy
    tb = bms[0]
    for b in bms[1:]:
        me = bpy.data.meshes.new("join")
        b.to_mesh(me)
        b.free()
        tb.from_mesh(me)
        bpy.data.meshes.remove(me)
    return tb


def outward(ob) -> None:
    """Turns every closed piece of a part's mesh outward by its signed volume: Blender's normal guess
    can turn a tube that folds on itself (a sharp lightning zigzag) inside out."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    seen: set = set()
    for f0 in bm.faces:
        if f0.index in seen:
            continue
        stack, island = [f0], []
        seen.add(f0.index)
        while stack:
            f = stack.pop()
            island.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        volume = 0.0
        for f in island:
            vs = [v.co for v in f.verts]
            volume += sum(vs[0].dot(vs[i].cross(vs[i + 1])) for i in range(1, len(vs) - 1)) / 6
        if volume < 0:
            bmesh.ops.reverse_faces(bm, faces=island)
    bm.to_mesh(ob.data)
    bm.free()


def axis_turn(axis, degrees: float) -> tuple:
    """A turn of `degrees` about any axis as the (x, y, z) Euler degrees k.pose takes (Abyssa's
    tentacles curl about the axis across each one)."""
    e = Matrix.Rotation(math.radians(degrees), 3, Vector(axis).normalized()).to_euler("XYZ")
    return tuple(math.degrees(a) for a in e)


def lowest_skin(rig, body, clips: list, floor: float = 0.008) -> float:
    """For a titan with no feet (a floater): poses every frame of every clip and returns the lowest
    point of the skinned body (not the hard parts, which join it in k.finish; the game test checks them); raises when it goes below `floor` metres (8 mm: the game's 4 weights a vertex can sit skin up to
    6 mm lower than Blender), so a
    bad pose fails the build."""
    import bpy
    scene = bpy.context.scene
    meshes = [body]  # the hard parts join the body only in k.finish: test_titan_motion's ground check covers them in the game
    active = rig.animation_data.action
    frame = scene.frame_current
    low = 1e9
    try:
        for name in clips:
            act = bpy.data.actions[name]
            rig.animation_data.action = act
            f0, f1 = (int(x) for x in act.frame_range)
            for f in range(f0, f1 + 1):
                scene.frame_set(f)
                graph = bpy.context.evaluated_depsgraph_get()
                for ob in meshes:
                    ev = ob.evaluated_get(graph)
                    me = ev.to_mesh()
                    co = min((ob.matrix_world @ v.co for v in me.vertices), key=lambda c: c.z, default=None)
                    ev.to_mesh_clear()
                    if co is None:
                        continue
                    if co.z < floor:
                        raise RuntimeError(f"lowest_skin: in '{name}' frame {f} {ob.name} at {tuple(round(c, 2) for c in co)} "
                                           f"is under {floor} m")
                    low = min(low, co.z)
    finally:
        rig.animation_data.action = active
        scene.frame_set(frame)
    return low
