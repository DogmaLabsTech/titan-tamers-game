"""Real folds for the townsfolk's clothes (build_folk.py): a garment starts as a smooth shape a little longer than the
body, then Blender's cloth lets it fall on the body while its hems and cuffs are pulled to where they sit, so the cloth
gathers there as it would.
"""

import hashlib
import os

import bpy
import numpy as np

import folk_sdf as sdf
from folk_mesh import Piece, from_blender, smooth_normals, to_blender


def edges_of(faces: np.ndarray) -> np.ndarray:
    e = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    return np.unique(e, axis=0)


def rims_of(faces: np.ndarray) -> list:
    """The open edges as loops of point numbers, each running so that the cloth lies on its left."""
    have = {(int(a), int(b)) for f in faces for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))}
    step = {a: b for a, b in have if (b, a) not in have}
    loops = []
    while step:
        first = next(iter(step))
        loop, at = [first], step.pop(first)
        while at != first and at in step:
            loop.append(at)
            at = step.pop(at)
        loops.append(loop)
    return sorted(loops, key=len, reverse=True)


def cut_away(points: np.ndarray, faces: np.ndarray, value: np.ndarray) -> tuple:
    """The part of the mesh where `value` is below 0, cut clean along 0."""
    points = list(points)
    v = np.where(np.abs(value) < 1e-5, 1e-5, value)
    made, out = {}, []

    def on_edge(a, b) -> int:
        key = (min(a, b), max(a, b))
        if key not in made:
            t = v[a] / (v[a] - v[b])
            made[key] = len(points)
            points.append(points[a] + (points[b] - points[a]) * t)
        return made[key]

    for f in faces:
        inside = [v[i] < 0.0 for i in f]
        if all(inside):
            out.append(tuple(f))
        elif any(inside):
            for k in range(3):  # turn it so that the odd one out is first
                if inside[k] != inside[(k + 1) % 3] and inside[k] != inside[(k + 2) % 3]:
                    a, b, c = f[k], f[(k + 1) % 3], f[(k + 2) % 3]
                    p, q = on_edge(a, b), on_edge(a, c)
                    out += [(a, p, q)] if inside[k] else [(p, b, c), (p, c, q)]
                    break
    points, out = np.array(points), np.array(out)
    return tidy(points, out)


def tidy(points: np.ndarray, faces: np.ndarray, least: float = 0.0) -> tuple:
    """Without points that no face uses, and without the specks that are not joined to the largest part."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = edges_of(faces)
    n = len(points)
    _, label = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)
    main = np.bincount(label[faces[:, 0]]).argmax()
    faces = faces[label[faces[:, 0]] == main]
    used = np.unique(faces)
    new = np.full(n, -1)
    new[used] = np.arange(len(used))
    return points[used], new[faces]


def even(points: np.ndarray, faces: np.ndarray, size: float, rounds: int = 5) -> tuple:
    """The same surface in even triangles about `size` long (marching cubes leaves slivers, which cloth hates)."""
    import bmesh
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in points]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    bm.verts.ensure_lookup_table()
    for _ in range(rounds):
        long = [e for e in bm.edges if e.calc_length() > size * 1.36]
        if long:
            bmesh.ops.subdivide_edges(bm, edges=long, cuts=1)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        rim = {v for e in bm.edges if e.is_boundary for v in e.verts}
        short = [e for e in bm.edges if e.calc_length() < size * 0.72 and not (e.verts[0] in rim or e.verts[1] in rim)]
        used, pick = set(), []
        for e in sorted(short, key=lambda e: e.calc_length()):
            around = {v for x in e.verts for y in x.link_edges for v in y.verts}
            if not around & used:
                pick.append(e)
                used |= around
        if pick:
            bmesh.ops.collapse(bm, edges=pick)
        bmesh.ops.beautify_fill(bm, faces=bm.faces[:], edges=[e for e in bm.edges if not e.is_boundary])
        for _k in range(2):
            moves = {}
            for v in bm.verts:
                if v.is_boundary or not v.link_edges:
                    continue
                mid = sum((e.other_vert(v).co for e in v.link_edges), v.co * 0.0) / len(v.link_edges)
                by = mid - v.co
                moves[v] = by - v.normal * by.dot(v.normal)
            for v, by in moves.items():
                v.co += by * 0.5
            bm.normal_update()
    bm.verts.index_update()
    out = np.array([v.co[:] for v in bm.verts]), np.array([[v.index for v in f.verts] for f in bm.faces if len(f.verts) == 3])
    bm.free()
    return out


KEEP = os.environ.get("FOLK_KEEP", "")
"""A folder where fallen cloth is kept, so that a change to a face does not wait for the clothes to fall again."""


def fall(points: np.ndarray, faces: np.ndarray, body: list, pins: np.ndarray, goal: np.ndarray, **how) -> np.ndarray:
    """fall_now(), or what it gave the last time for the very same cloth."""
    if not KEEP:
        return fall_now(points, faces, body, pins, goal, **how)
    mark = hashlib.sha256(repr(sorted(how.items())).encode())
    for part in (points, faces, pins, goal, *[x for b in body for x in b]):
        mark.update(np.ascontiguousarray(part).tobytes())
    file = os.path.join(KEEP, "fallen-%s.npy" % mark.hexdigest()[:20])
    if not os.path.exists(file):
        os.makedirs(KEEP, exist_ok=True)
        np.save(file, fall_now(points, faces, body, pins, goal, **how))
    return np.load(file)


def fall_now(points: np.ndarray, faces: np.ndarray, body: list, pins: np.ndarray, goal: np.ndarray, frames: int = 36, pull: int = 18, stiff: float = 12.0, bend: float = 1.2,
         weight: float = 1.0, shrink: float = 0.0, gap: float = 0.0035, own: bool = False, puff: float = 0.0) -> np.ndarray:
    """Where the cloth lies after falling on `body` [(points, faces), ...]: `pins` (0 to 1 a point) hold it, and carry it to
    `goal` over the first `pull` frames. Bend: how broad its folds are; puff: air inside it."""
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start, scene.frame_end = 1, frames
    colliders = []
    for i, (p, f) in enumerate(body):
        ob = to_blender(Piece("collider%d" % i, p, f, np.zeros_like(p)))
        ob.modifiers.new("Collision", "COLLISION")
        ob.collision.thickness_outer = gap
        ob.collision.cloth_friction = 6.0
        colliders.append(ob)
    ob = to_blender(Piece("cloth", points, faces, np.zeros_like(points)))
    group = ob.vertex_groups.new(name="pins")
    for i in np.nonzero(pins > 0.001)[0]:
        group.add([int(i)], float(pins[i]), "REPLACE")
    ob.shape_key_add(name="Basis")
    key = ob.shape_key_add(name="goal")
    key.data.foreach_set("co", goal.ravel())
    key.value = 0.0
    key.keyframe_insert("value", frame=1)
    key.value = 1.0
    key.keyframe_insert("value", frame=pull)
    mod = ob.modifiers.new("Cloth", "CLOTH")
    s, c = mod.settings, mod.collision_settings
    s.quality = 7
    s.mass = 0.25 * weight
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness = stiff * 0.5
    s.bending_stiffness = bend
    s.tension_damping = s.compression_damping = 8.0
    s.bending_damping = 1.0
    s.air_damping = 2.5
    s.vertex_group_mass = "pins"
    s.pin_stiffness = 1.0
    s.shrink_min = shrink
    if puff:
        s.use_pressure = True
        s.uniform_pressure_force = puff
    c.use_collision = True
    c.collision_quality = 3
    c.distance_min = gap
    c.use_self_collision = own
    c.self_distance_min = 0.004
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        if frame == frames:
            out, _ = from_blender(ob)
        else:
            ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    for o in colliders + [ob]:
        bpy.data.objects.remove(o)
    return out


def finer(points: np.ndarray, faces: np.ndarray, times: int = 1) -> tuple:
    """Rounded and four times as fine (Loop's rule), its rims kept."""
    for _ in range(times):
        e = edges_of(faces)
        n = len(points)
        index = {(int(a), int(b)): n + i for i, (a, b) in enumerate(e)}
        far = {}
        for f in faces:
            for k in range(3):
                a, b, c = int(f[k]), int(f[(k + 1) % 3]), int(f[(k + 2) % 3])
                far.setdefault((min(a, b), max(a, b)), []).append(c)
        mids = np.empty((len(e), 3))
        rim_near: dict = {}
        for i, (a, b) in enumerate(e):
            o = far[(int(a), int(b))]
            if len(o) == 2:
                mids[i] = 0.375 * (points[a] + points[b]) + 0.125 * (points[o[0]] + points[o[1]])
            else:
                mids[i] = 0.5 * (points[a] + points[b])
                rim_near.setdefault(int(a), []).append(int(b))
                rim_near.setdefault(int(b), []).append(int(a))
        total, count = np.zeros_like(points), np.zeros(n)
        np.add.at(total, e[:, 0], points[e[:, 1]])
        np.add.at(total, e[:, 1], points[e[:, 0]])
        np.add.at(count, e.ravel(), 1)
        beta = np.where(count == 3, 3.0 / 16.0, 3.0 / (8.0 * np.maximum(count, 1)))
        moved = points * (1.0 - count * beta)[:, None] + total * beta[:, None]
        for v, near in rim_near.items():
            moved[v] = 0.75 * points[v] + 0.125 * (points[near[0]] + points[near[1]]) if len(near) == 2 else points[v]
        new = []
        for a, b, c in faces:
            ab, bc, ca = (index[(min(x, y), max(x, y))] for x, y in ((a, b), (b, c), (c, a)))
            new += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        points, faces = np.concatenate([moved, mids]), np.array(new)
    return points, faces


def relaxed(points: np.ndarray, faces: np.ndarray, rounds: int = 2, share: float = 0.5) -> np.ndarray:
    """Smoothed without shrinking (Taubin), the rims held."""
    e = edges_of(faces)
    n = len(points)
    hold = np.zeros(n, bool)
    for loop in rims_of(faces):
        hold[loop] = True
    count = np.zeros(n)
    np.add.at(count, e.ravel(), 1)
    out = points.copy()
    for k in range(rounds * 2):
        total = np.zeros_like(out)
        np.add.at(total, e[:, 0], out[e[:, 1]])
        np.add.at(total, e[:, 1], out[e[:, 0]])
        by = total / count[:, None] - out
        by[hold] = 0.0
        out = out + by * (share if k % 2 == 0 else -share * 1.03)
    return out
