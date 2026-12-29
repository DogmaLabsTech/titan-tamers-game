"""What the fused titans' builders share (scripts/titans/blender/build_<id>.py of a titan in data/fusions.json): a fusion is made
from the finished models of its two titans (assets/titans/<id>.glb), not sculpted anew, so rebuilding either of them and running the
fusion's builder again brings the new look along.

One titan gives the skeleton and the moves (the frame); the other gives parts, fitted onto that skeleton (`refit`) or riding on one
of its bones with their own small moves (`ride_along`). Then both skins are painted over at once, worked out here from where every
pixel of the picture lies on the body (`Paint`), so that the colours of one run into the other's.
Front faces -Y, +X is the titan's own left, metres; pictures are kept as they show (sRGB), 0 to 1.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import itertools

import titan_kit as k

CLIPS = ("attack", "hit", "idle", "walk")
MODELS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../assets/titans"))


def fresh() -> None:
    """An empty file (a second model must not meet the first build's leftovers)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # The moves are 30 pictures a second. On Blender's own 24 their last frame falls between two, and a walk no longer meets itself.
    bpy.context.scene.render.fps = 30


class Titan:
    """One finished titan read back from its GLB: `ob` its mesh, `rig` its skeleton, `clips` its moves by name."""

    def __init__(self, titan_id: str):
        self.id = titan_id
        before, moves = set(bpy.data.objects), set(bpy.data.actions)
        bpy.ops.import_scene.gltf(filepath=os.path.join(MODELS, titan_id + ".glb"))
        made = [o for o in bpy.data.objects if o not in before]
        self.ob = next(o for o in made if o.type == "MESH" and o.find_armature())
        self.rig = self.ob.find_armature()
        for o in made:
            if o not in (self.ob, self.rig):
                bpy.data.objects.remove(o)
        self.clips = {}
        for act in [a for a in bpy.data.actions if a not in moves]:
            name = act.name.split(".")[0]
            act.name = f"{titan_id}:{name}"
            self.clips[name] = act
        if self.rig.animation_data:
            self.rig.animation_data.action = None
            for track in list(self.rig.animation_data.nla_tracks):
                self.rig.animation_data.nla_tracks.remove(track)
        for pb in self.rig.pose.bones:
            pb.matrix_basis = Matrix()

    def points(self) -> np.ndarray:
        return points(self.ob)

    def faces_of(self, *materials: str) -> np.ndarray:
        """Which faces wear one of these materials."""
        at = [i for i, m in enumerate(self.ob.data.materials) if m.name.split(".")[0] in materials]
        return np.isin(_get(self.ob.data.polygons, "material_index", 1, np.int32), at)

    def weight(self, *bones: str) -> np.ndarray:
        """How much of each point these bones hold (a name ending in * takes every bone that starts so)."""
        return weight(self.ob, *bones)


def _get(things, what: str, wide: int, kind=np.float32) -> np.ndarray:
    out = np.empty(len(things) * wide, kind)
    things.foreach_get(what, out)
    return out.reshape(-1, wide) if wide > 1 else out


def _only(*obs) -> None:
    """Selects these objects alone, the first one active."""
    bpy.context.view_layer.update()
    for o in bpy.context.view_layer.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]


def points(ob: bpy.types.Object) -> np.ndarray:
    return _get(ob.data.vertices, "co", 3).astype(float)


def weight(ob: bpy.types.Object, *bones: str) -> np.ndarray:
    held = np.zeros(len(ob.data.vertices))
    wanted = {g.index for g in ob.vertex_groups
              if any(g.name == b or (b.endswith("*") and g.name.startswith(b[:-1])) for b in bones)}
    for v in ob.data.vertices:
        for g in v.groups:
            if g.group in wanted:
                held[v.index] += g.weight
    return held


def of_faces(ob: bpy.types.Object, per_point: np.ndarray) -> np.ndarray:
    """A number of every point as the mean over each face (triangles)."""
    return per_point[_get(ob.data.polygons, "vertices", 3, np.int32)].mean(axis=1)


def keep(ob: bpy.types.Object, faces: np.ndarray) -> None:
    """Only these faces stay. The split normals stay as they were, so a cut edge is lit as before."""
    me = ob.data
    normals = _get(me.corner_normals, "vector", 3)
    me.attributes.new("fuse_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", normals.ravel())
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~faces)], context="FACES")
    bm.to_mesh(me)
    bm.free()
    normals = _get(me.attributes["fuse_normal"].data, "vector", 3)
    me.attributes.remove(me.attributes["fuse_normal"])
    set_normals(ob, normals)


def set_normals(ob: bpy.types.Object, per_corner: np.ndarray) -> None:
    long = np.maximum(np.linalg.norm(per_corner, axis=1, keepdims=True), 1e-9)
    ob.data.normals_split_custom_set((per_corner / long).tolist())


def move(ob: bpy.types.Object, matrix: Matrix) -> None:
    """Moves the points (and turns the normals) of a part."""
    normals = _get(ob.data.corner_normals, "vector", 3).astype(float)
    m = np.array(matrix)
    ob.data.vertices.foreach_set("co", (points(ob) @ m[:3, :3].T + m[:3, 3]).astype(np.float32).ravel())
    set_normals(ob, normals @ np.linalg.inv(m[:3, :3]))
    ob.data.update()


def bend(ob: bpy.types.Object, to: np.ndarray) -> None:
    """Puts the points at `to`, keeping how each corner's normal leaned against its face."""
    me = ob.data
    normals = _get(me.corner_normals, "vector", 3).astype(float)
    tri = _get(me.polygons, "vertices", 3, np.int32)

    def frames(co):
        a, b = co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]
        n = np.cross(a, b)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        a = a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-12)
        return np.stack([a, np.cross(n, a), n], axis=2)
    was, now = frames(points(ob)), frames(to)
    loops = _get(me.loops, "vertex_index", 1, np.int32)
    starts = _get(me.polygons, "loop_start", 1, np.int32)
    face = np.empty(len(loops), np.int32)
    for i in range(3):
        face[starts + i] = np.arange(len(starts))
    turned = np.einsum("nij,nkj,nk->ni", now[face], was[face], normals)
    me.vertices.foreach_set("co", to.astype(np.float32).ravel())
    set_normals(ob, turned)
    me.update()


def _rest(rig: bpy.types.Object, name: str) -> Matrix:
    return rig.data.bones[name].matrix_local


def refit(part: Titan, frame: Titan, pairs: dict, scale: float, loose: dict | None = None) -> None:
    """Fits `part`'s mesh onto `frame`'s skeleton: every bone's flesh goes along to where the frame's bone of the same job rests (as
    its skin would follow it there), grown by `scale`. pairs: the part's bone -> the frame's; a bone that has none goes with its
    nearest parent that has. loose: frame bone -> (scale of its own, a move) for one that must sit otherwise."""
    loose = loose or {}
    bones = part.rig.data.bones
    into, moved = {}, {}
    for b in bones:
        at = b
        while at is not None and at.name not in pairs:
            at = at.parent
        into[b.name] = pairs[at.name] if at else None
        if at and at.name == b.name:
            to = pairs[b.name]
            own, shift = loose.get(to, (scale, Vector()))
            was, now = _rest(part.rig, b.name), _rest(frame.rig, to)
            turn = _way(part.rig, b.name, [c.name for c in b.children if c.name in pairs]).rotation_difference(
                _way(frame.rig, to, [pairs[c.name] for c in b.children if c.name in pairs]))
            moved[b.name] = (Matrix.Translation(now.translation + Vector(shift)) @ turn.to_matrix().to_4x4()
                             @ Matrix.Scale(own, 4) @ Matrix.Translation(-was.translation))
        elif at:
            moved[b.name] = moved[at.name]
    ob = part.ob
    co = points(ob)
    out, total = np.zeros_like(co), np.zeros(len(co))
    names = [g.name for g in ob.vertex_groups]
    share = {n: np.zeros(len(co)) for n in names}
    for v in ob.data.vertices:
        for g in v.groups:
            share[names[g.group]][v.index] = g.weight
    joined: dict = {}
    for n in names:
        if into.get(n) is None:
            if share[n].max(initial=0.0) > 0.001:
                raise ValueError(f"refit: {part.id}'s {n} holds skin and has no bone on {frame.id}")
            continue
        m = np.array(moved[n])
        out += share[n][:, None] * (co @ m[:3, :3].T + m[:3, 3])
        total += share[n]
        joined[into[n]] = joined.get(into[n], 0.0) + share[n]
    bend(ob, out / total[:, None])
    set_weights(ob, {n: w / total for n, w in joined.items()})


def _way(rig: bpy.types.Object, name: str, on: list) -> Vector:
    """Which way a limb runs at this bone: on to the joints after it (`on`), or, at its end, out of the joint before it."""
    here = rig.data.bones[name]
    if on:
        ends = [rig.data.bones[n].head_local for n in on]
        return (sum(ends, Vector()) / len(ends) - here.head_local).normalized()
    return (here.head_local - here.parent.head_local).normalized() if here.parent else Vector((0, 0, 1))


def set_weights(ob: bpy.types.Object, shares: dict) -> None:
    ob.vertex_groups.clear()
    for name, w in shares.items():
        g = ob.vertex_groups.new(name=name)
        for i in np.flatnonzero(w > 1e-4):
            g.add([int(i)], float(w[i]), "REPLACE")


def rename_weights(ob: bpy.types.Object, to) -> None:
    """Hands every bone's hold to the bone to(name)."""
    shares: dict = {}
    for g in ob.vertex_groups:
        shares[to(g.name)] = shares.get(to(g.name), 0.0) + weight(ob, g.name)
    set_weights(ob, {n: w for n, w in shares.items() if w.max(initial=0.0) > 1e-3})


def _curves(act: bpy.types.Action):
    return act.layers[0].strips[0].channelbags[0].fcurves


def ride_along(part: Titan, frame: Titan, tops: dict, place: Matrix, called: dict | None = None) -> None:
    """The part's bones `tops` (each -> the frame's bone it hangs from) and all below them join the frame's skeleton with their moves,
    `place` saying where the part goes. A move of another length is stretched to the frame's. called: new names for bones the frame
    has one of already."""
    called = called or {}
    scale = place.to_scale().x
    names: list = []

    def gather(b):
        names.append(b.name)
        for c in b.children:
            gather(c)
    for top in tops:
        gather(part.rig.data.bones[top])
    rest = {n: (place @ part.rig.data.bones[n].matrix_local, part.rig.data.bones[n].length * scale,
                part.rig.data.bones[n].parent.name) for n in names}
    _only(frame.rig)
    bpy.ops.object.mode_set(mode="EDIT")
    for n in names:
        m, long, parent = rest[n]
        eb = frame.rig.data.edit_bones.new(called.get(n, n))
        eb.head, eb.tail = (0, 0, 0), (0, long, 0)
        loc, rot, _ = m.decompose()
        eb.matrix = Matrix.LocRotScale(loc, rot, None)
        eb.parent = frame.rig.data.edit_bones[tops[n] if n in tops else called.get(parent, parent)]
    bpy.ops.object.mode_set(mode="OBJECT")
    for pb in frame.rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
    for clip in CLIPS:
        src, dst = part.clips[clip], frame.clips[clip]
        (first, last), (start, end) = src.frame_range, dst.frame_range
        slow = (end - start) / (last - first)
        into = _curves(dst)
        for fc in _curves(src):
            bone = fc.data_path.split('"')[1] if '"' in fc.data_path else ""
            if bone not in names:
                continue
            new = into.new(fc.data_path.replace(f'"{bone}"', f'"{called.get(bone, bone)}"'), index=fc.array_index)
            size = scale if fc.data_path.endswith("location") else 1.0
            new.keyframe_points.add(len(fc.keyframe_points))
            at = _get(fc.keyframe_points, "co", 2).astype(float)
            new.keyframe_points.foreach_set("co", ((at - (first, 0)) * (slow, size) + (start, 0)).astype(np.float32).ravel())
            for p in new.keyframe_points:
                p.interpolation = "LINEAR"
            new.update()


def hang(ob: bpy.types.Object, bone: str) -> None:
    """The whole part rides one bone."""
    set_weights(ob, {bone: np.ones(len(ob.data.vertices))})


def ramp(x, stops: list) -> np.ndarray:
    """Colours along x: [(where, (r, g, b)), ...]."""
    at = [s[0] for s in stops]
    return np.stack([np.interp(x, at, [s[1][i] for s in stops]) for i in range(3)], axis=-1)


def hue(rgb: np.ndarray, *colours) -> list:
    """How much each pixel is of these kinds: "blue", "white", "lime", "orange", "cyan" (0 to 1)."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    top, low = rgb.max(axis=-1), rgb.min(axis=-1)
    full = (top - low) / np.maximum(top, 1e-6)
    kinds = {
        "blue": step(0.30, 0.55, full) * step(0.0, 0.12, b - np.maximum(r, g)),
        "cyan": step(0.25, 0.5, full) * step(0.0, 0.1, np.minimum(g, b) - r) * step(0.16, 0.06, np.abs(b - g)),
        "white": step(0.42, 0.26, full) * step(0.35, 0.6, top),
        "lime": step(0.35, 0.6, full) * step(0.0, 0.10, g - np.maximum(r * 0.92, b)),
        "orange": step(0.35, 0.6, full) * step(0.04, 0.2, r - np.maximum(g, b)),
    }
    return [kinds[c][..., None] for c in colours]


def bolt(u: np.ndarray, v: np.ndarray, width: float) -> np.ndarray:
    """How far inside a lightning bolt (u across, v along, both 1 at its ends) a spot is, in the same units (below zero: outside)."""
    line = [(0.30, 1.0), (-0.16, 0.12), (0.18, 0.16), (-0.30, -1.0)]
    far = np.full(u.shape, 9.0)
    for (ax, ay), (bx, by) in itertools.pairwise(line):
        dx, dy = bx - ax, by - ay
        t = np.clip(((u - ax) * dx + (v - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        far = np.minimum(far, np.hypot(u - ax - t * dx, v - ay - t * dy) + 0.12 * np.abs(v))
    return width - far


def step(lo: float, hi: float, x) -> np.ndarray:
    t = np.clip((np.asarray(x) - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def light(rgb: np.ndarray) -> np.ndarray:
    return rgb @ np.array([0.3, 0.59, 0.11])


_GRID: dict = {}


def noise(p: np.ndarray, size: float, seed: int = 0) -> np.ndarray:
    """Soft noise in space, -1 to 1: lumps about `size` metres wide."""
    if seed not in _GRID:
        n = 64
        far = np.minimum(np.arange(n), n - np.arange(n)) ** 2
        blur = np.exp(-(far[:, None, None] + far[None, :, None] + far[None, None, :]) / 2.0)
        grid = np.fft.ifftn(np.fft.fftn(np.random.default_rng(seed).normal(size=(n, n, n))) * np.fft.fftn(blur)).real
        _GRID[seed] = grid / np.abs(grid).max()
    grid = _GRID[seed]
    flat = p.reshape(-1, 3) / size * 2.0 + 17.3
    low = np.floor(flat).astype(int)
    part = flat - low
    out = np.zeros(len(flat))
    for corner in np.ndindex(2, 2, 2):
        at = (low + corner) % len(grid)
        out += np.prod(np.where(corner, part, 1.0 - part), axis=1) * grid[at[:, 0], at[:, 1], at[:, 2]]
    return out.reshape(p.shape[:-1])


def cells(p: np.ndarray, on: np.ndarray, size: float, seed: int = 0) -> tuple:
    """Space broken into lumps about `size` metres wide, like cooled lava: how far each pixel is from the crack between two of them
    (metres), and a number of its own (0 to 1) for every lump. Only where `on`."""
    q = p[on] / size
    table = np.random.default_rng(seed).random((4096, 4))
    at = np.floor(q).astype(int)
    first, second, mine = np.full(len(q), 9.0), np.full(len(q), 9.0), np.zeros(len(q))
    for corner in np.ndindex(3, 3, 3):
        c = at + np.array(corner) - 1
        r = table[(c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791) & 4095]
        far = np.linalg.norm(q - c - r[:, :3], axis=1)
        nearer = far < first
        second = np.where(nearer, first, np.minimum(second, far))
        mine = np.where(nearer, r[:, 3], mine)
        first = np.minimum(first, far)
    edge, own = np.full(on.shape, 9.0), np.zeros(on.shape)
    edge[on], own[on] = (second - first) * size * 0.5, mine
    return edge, own


class Paint:
    """The pictures of one material, and where on the body each pixel lies: `at` and `out` (the normal), both (size, size, 3),
    `on` where there is skin. `colour` and `glow` are changed in place; save() puts them back."""

    def __init__(self, ob: bpy.types.Object, material: str, size: int | None = None):
        self.ob = ob
        slot = next(i for i, m in enumerate(ob.data.materials) if m.name.split(".")[0] == material)
        self.mat = ob.data.materials[slot]
        self.images = {}
        tree = self.mat.node_tree
        for n in tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                kind = n.image.name.split(".")[0].split("-")[-1]
                self.images[kind] = n
        main = self.images.get("colour") or self.images.get("splash")
        self.size = size or main.image.size[0]
        self.colour = self._read(main)
        self.glow = self._read(self.images["glow"]) if "glow" in self.images else None
        self._main = main
        me = ob.data
        faces = np.flatnonzero(_get(me.polygons, "material_index", 1, np.int32) == slot)
        corners = _get(me.polygons, "loop_start", 1, np.int32)[faces][:, None] + np.arange(3)
        uv = _get(me.uv_layers.active.data, "uv", 2).astype(float)[corners]
        ends = _get(me.loops, "vertex_index", 1, np.int32)[corners]
        self.at, self.out, self.on = _spread(uv, points(ob)[ends], _get(me.corner_normals, "vector", 3)[corners], self.size)

    def _read(self, node) -> np.ndarray:
        img = node.image
        if img.size[0] != self.size:
            img = img.copy()
            img.scale(self.size, self.size)
        px = np.empty(self.size * self.size * 4, np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(self.size, self.size, 4)[:, :, :3].astype(float)

    def light_up(self) -> None:
        """Gives a material that has none a picture of what glows (`glow`), black to begin with."""
        self.glow = np.zeros_like(self.colour)
        tree = self.mat.node_tree
        node = tree.nodes.new("ShaderNodeTexImage")
        shade = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        tree.links.new(node.outputs["Color"], shade.inputs["Emission Color"])
        shade.inputs["Emission Strength"].default_value = 1.0
        self.images["glow"] = node

    def shrink(self, kind: str, size: int) -> None:
        """A picture that is only read (the normal map, the surface) at a smaller size."""
        if kind in self.images and self.images[kind].image.size[0] > size:
            self.images[kind].image.scale(size, size)

    def save(self, titan_id: str, folder: str, tag: str = "") -> None:
        """Puts the painted pictures in, called <titan>-<tag>colour and <titan>-<tag>glow; what lies between the pieces of skin takes
        the nearest skin's colour (seen from afar the game reads the picture shrunk)."""
        os.makedirs(folder, exist_ok=True)
        for kind, px, node in (("colour", self.colour, self._main), ("glow", self.glow, self.images.get("glow"))):
            if px is None:
                continue
            name = f"{titan_id}-{tag}{kind}"
            img = bpy.data.images.new(name, self.size, self.size, alpha=False)
            img.colorspace_settings.name = "sRGB"
            full = np.ones((self.size, self.size, 4), np.float32)
            full[:, :, :3] = np.clip(_fill(px, self.on), 0.0, 1.0)
            img.pixels.foreach_set(full.ravel())
            img.filepath_raw = os.path.join(folder, name + ".png")
            img.file_format = "PNG"
            img.save()
            node.image = img
        for kind, node in self.images.items():
            if kind in ("normal", "surface"):
                node.image.name = f"{titan_id}-{tag}{kind}"


def _fill(px: np.ndarray, on: np.ndarray) -> np.ndarray:
    """What lies between the pieces of skin takes the colours nearest to it, softer and softer further out (field_kit.fill_round)."""
    levels = [(px * on[:, :, None], on.astype(float))]
    while levels[-1][1].shape[0] > 1:
        colour, weight_ = (x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1).sum(axis=(1, 3)) for x in levels[-1])
        weight_ = weight_[:, :, 0]
        share = np.minimum(1.0, weight_)
        levels.append((colour * (share / np.maximum(weight_, 1e-6))[:, :, None], share))
    full = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)[:, :, None]
    for colour, weight_ in reversed(levels[:-1]):
        full = colour + full.repeat(2, axis=0).repeat(2, axis=1) * (1.0 - weight_)[:, :, None]
    return full


def _spread(uv: np.ndarray, co: np.ndarray, nor: np.ndarray, size: int) -> tuple:
    at, out = np.zeros((size, size, 3)), np.zeros((size, size, 3))
    on = np.zeros((size, size), bool)
    px = uv * size - 0.5
    lo = np.maximum(np.floor(px.min(axis=1)).astype(int), 0)
    hi = np.minimum(np.ceil(px.max(axis=1)).astype(int), size - 1)
    d = (px[:, 1, 1] - px[:, 2, 1]) * (px[:, 0, 0] - px[:, 2, 0]) + (px[:, 2, 0] - px[:, 1, 0]) * (px[:, 0, 1] - px[:, 2, 1])
    for t in np.flatnonzero(np.abs(d) > 1e-9):
        xs, ys = np.meshgrid(np.arange(lo[t, 0], hi[t, 0] + 1), np.arange(lo[t, 1], hi[t, 1] + 1))
        a, b, c = px[t]
        u = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d[t]
        v = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d[t]
        w = 1.0 - u - v
        inside = np.minimum(np.minimum(u, v), w) > -0.02
        if not inside.any():
            continue
        bary = np.stack([u[inside], v[inside], w[inside]], axis=1)
        y, x = ys[inside], xs[inside]
        at[y, x], out[y, x], on[y, x] = bary @ co[t], bary @ nor[t], True
    long = np.linalg.norm(out, axis=2, keepdims=True)
    return at, out / np.maximum(long, 1e-9), on


def paint_points(ob: bpy.types.Object, faces: np.ndarray, how) -> None:
    """Changes the colours painted on the corners of these faces: how(where, normals, colours in sRGB) -> colours in sRGB."""
    me = ob.data
    layer = me.color_attributes.active_color or me.color_attributes[0]
    if layer.domain != "CORNER":
        raise ValueError(f"paint_points: {ob.name}'s colours are not kept by corner")
    corners = (_get(me.polygons, "loop_start", 1, np.int32)[faces][:, None] + np.arange(3)).ravel()
    px = _get(layer.data, "color_srgb", 4)
    ends = _get(me.loops, "vertex_index", 1, np.int32)[corners]
    px[corners, :3] = np.clip(how(points(ob)[ends], _get(me.corner_normals, "vector", 3)[corners], px[corners, :3].astype(float)), 0, 1)
    layer.data.foreach_set("color_srgb", px.ravel())


def split(ob: bpy.types.Object, material: str, new: str, faces: np.ndarray, rough: float = 0.25,
          glow: tuple = (0.0, 0.0, 0.0)) -> None:
    """These faces of a material get one of their own with the same pictures, but for the one that says how wet and clear it is."""
    slot = next(i for i, m in enumerate(ob.data.materials) if m.name.split(".")[0] == material)
    mat = ob.data.materials[slot].copy()
    mat.name = new
    ob.data.materials.append(mat)
    shade = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    for what, value in (("Roughness", rough), ("Metallic", 0.0)):
        for link in list(shade.inputs[what].links):
            mat.node_tree.links.remove(link)
        shade.inputs[what].default_value = value
    if any(glow):
        shade.inputs["Emission Color"].default_value = (*glow, 1.0)
        shade.inputs["Emission Strength"].default_value = 1.0
    at = _get(ob.data.polygons, "material_index", 1, np.int32)
    at[(at == slot) & faces] = len(ob.data.materials) - 1
    ob.data.polygons.foreach_set("material_index", at)
    ob.data.update()


def slim(ob: bpy.types.Object, target: int, faces: np.ndarray) -> None:
    """Thins `faces` out to about `target` triangles, calm places first; its pictures and its hold on the bones stay."""
    corners = _get(ob.data.polygons, "vertices", 3, np.int32)
    g = ob.vertex_groups.new(name="fuse_slim")
    g.add([int(i) for i in np.unique(corners[faces])], 1.0, "REPLACE")
    others = np.unique(corners[~faces])
    if len(others):
        g.remove([int(i) for i in others])
    normals = _get(ob.data.corner_normals, "vector", 3)
    ob.data.attributes.new("fuse_normal", "FLOAT_VECTOR", "CORNER").data.foreach_set("vector", normals.ravel())
    mod = ob.modifiers.new("slim", "DECIMATE")
    mod.ratio = 1.0 - (faces.sum() - target) / len(faces)
    mod.vertex_group = "fuse_slim"
    mod.use_collapse_triangulate = True
    _only(ob)
    while ob.modifiers[0] != mod:
        bpy.ops.object.modifier_move_up(modifier=mod.name)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.vertex_groups.remove(ob.vertex_groups["fuse_slim"])
    normals = _get(ob.data.attributes["fuse_normal"].data, "vector", 3)
    ob.data.attributes.remove(ob.data.attributes["fuse_normal"])
    set_normals(ob, normals)


def pieces(ob: bpy.types.Object, faces: np.ndarray, near: float = 0.0) -> list:
    """The loose pieces among these faces, each as the numbers of its faces; ones closer than `near` metres (box to box) count as one."""
    tri = _get(ob.data.polygons, "vertices", 3, np.int32)
    top = np.arange(len(ob.data.vertices))
    # Points at the same place are one (a hard edge has two there).
    _, same = np.unique(np.round(points(ob), 5), axis=0, return_inverse=True)
    tri = same.reshape(-1)[tri]

    def root(i):
        while top[i] != i:
            top[i] = top[top[i]]
            i = top[i]
        return i
    mine = np.flatnonzero(faces)
    for i in mine:
        r = root(tri[i, 0])
        top[root(tri[i, 1])] = r
        top[root(tri[i, 2])] = r
    whose = np.array([root(i) for i in tri[mine, 0]])
    found = [mine[whose == r] for r in np.unique(whose)]
    co, corners = points(ob), _get(ob.data.polygons, "vertices", 3, np.int32)
    boxes = [(co[corners[i]].min(axis=(0, 1)), co[corners[i]].max(axis=(0, 1))) for i in found]
    joined = True
    while near > 0 and joined:
        joined = False
        for i, j in itertools.combinations(range(len(found)), 2):
            (lo, hi), (low, high) = boxes[i], boxes[j]
            if np.all(low - hi < near) and np.all(lo - high < near):
                found[i] = np.concatenate([found[i], found.pop(j)])
                boxes[i] = (np.minimum(lo, low), np.maximum(hi, high))
                boxes.pop(j)
                joined = True
                break
    return found


class Garden:
    """Plants pieces of one titan (thorns, flowers, crystals) on another's skin: each stands where a line from `start` towards `way`
    meets the skin, along the skin's normal there (or `up`, or between them: lean 0 to 1), and moves as that spot does."""

    def __init__(self, frame: Titan):
        from mathutils.bvhtree import BVHTree
        self.frame = frame
        self.co = points(frame.ob)
        self.tri = _get(frame.ob.data.polygons, "vertices", 3, np.int32)
        self.tree = BVHTree.FromPolygons([tuple(c) for c in self.co], [tuple(t) for t in self.tri.tolist()])
        self.names = [g.name for g in frame.ob.vertex_groups]
        self.made: list = []

    def spot(self, start, way) -> tuple:
        """Where that line meets the skin, and the skin's normal there."""
        at, out, _, _ = self.tree.ray_cast(Vector(start), Vector(way).normalized())
        if at is None:
            raise ValueError(f"Garden: nothing at {tuple(start)} towards {tuple(way)}")
        return at, (out if out.dot(Vector(way)) < 0 else -out)

    def plant(self, part: Titan, piece: np.ndarray, foot, tip, start, way, size: float, up=None, lean: float = 0.0, sink: float = 0.0,
              turn: float = 0.0) -> bpy.types.Object:
        at, out = self.spot(start, way)
        out = out.lerp(Vector(up).normalized(), lean).normalized() if up else out
        ob = part.ob.copy()
        ob.data = part.ob.data.copy()
        bpy.context.collection.objects.link(ob)
        only = np.zeros(len(ob.data.polygons), bool)
        only[piece] = True
        keep(ob, only)
        was = (Vector(tip) - Vector(foot)).normalized()
        move(ob, Matrix.Translation(at - out * sink) @ Matrix.Rotation(turn, 4, out) @ was.rotation_difference(out).to_matrix().to_4x4()
             @ Matrix.Scale(size, 4) @ Matrix.Translation(-Vector(foot)))
        nearest = int(np.argmin(np.linalg.norm(self.co - np.array(at), axis=1)))
        hold = {self.names[g.group]: g.weight for g in self.frame.ob.data.vertices[nearest].groups}
        total = sum(hold.values())
        set_weights(ob, {n: np.full(len(ob.data.vertices), w / total) for n, w in hold.items()})
        self.made.append(ob)
        return ob


def ends(ob: bpy.types.Object, piece: np.ndarray) -> tuple:
    """The foot and the tip of a pointed piece (a thorn, a crystal): the middle of its wide end, and the far point of its thin one."""
    at = np.unique(_get(ob.data.polygons, "vertices", 3, np.int32)[piece])
    co = points(ob)[at]
    mid = co.mean(axis=0)
    axis = np.linalg.svd(co - mid, full_matrices=False)[2][0]
    along = (co - mid) @ axis
    wide = [np.linalg.norm(np.cross(co[m] - mid, axis), axis=1).max() for m in (along > along.max() * 0.6, along < along.min() * 0.6)]
    if wide[0] > wide[1]:
        axis, along = -axis, -along
    return mid + axis * along.min(), mid + axis * along.max()


def join(frame: Titan, *parts) -> bpy.types.Object:
    """One mesh of them all, on the frame's skeleton."""
    for p in parts:
        for mod in [m for m in p.modifiers if m.type == "ARMATURE"]:
            p.modifiers.remove(mod)
    _only(frame.ob, *parts)
    bpy.ops.object.join()
    _only(frame.ob)
    bpy.ops.object.material_slot_remove_unused()
    return frame.ob


def on_the_ground(frame: Titan, *bones: str, room: float = 0.003, reach: float = 0.30) -> None:
    """Lifts the points of `bones` (weight()'s names) that dip under the ground in any move (a foot from the other parent stands a little otherwise in this one's
    moves), and softly what is over them up to `reach` metres."""
    ob, rig, scene = frame.ob, frame.rig, bpy.context.scene
    names = [g.name for g in ob.vertex_groups]
    p = np.c_[points(ob), np.ones(len(ob.data.vertices))]
    hold = np.zeros((len(p), len(names)), np.float32)
    for v in ob.data.vertices:
        for g in v.groups:
            hold[v.index, g.group] = g.weight
    hold /= np.maximum(hold.sum(1, keepdims=True), 1e-6)
    lowest = p[:, 2].copy()
    if rig.animation_data is None:
        rig.animation_data_create()
    for act in frame.clips.values():
        rig.animation_data.action = act
        rig.animation_data.action_slot = act.slots[0]
        for at in range(int(act.frame_range[0]), int(act.frame_range[1]) + 1):
            scene.frame_set(at)
            up = np.zeros((len(names), 4))
            for i, n in enumerate(names):
                if n in rig.pose.bones:
                    up[i] = np.array(rig.pose.bones[n].matrix @ rig.data.bones[n].matrix_local.inverted())[2]
            lowest = np.minimum(lowest, (hold @ up * p).sum(1))
    rig.animation_data.action = None
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
    under = np.maximum(room - lowest, 0) * (lowest < 0) * (weight(ob, *bones) > 0.5)
    main = hold.argmax(1)
    lift = np.zeros(len(p))
    for bone in np.unique(main[under > 0]):
        mine = main == bone
        lift[mine] = under[mine].max()
        print(f"  {names[bone]}: up by {under[mine].max() * 100:.1f} cm")
    # Whatever stands close by goes along, less and less.
    raised = np.nonzero(lift)[0]
    if len(raised) == 0:
        return
    for i in np.nonzero((lift == 0) & (p[:, 2] < reach * 2))[0]:
        far = np.linalg.norm(p[raised, :3] - p[i, :3], axis=1)
        k_near = far.argmin()
        lift[i] = lift[raised[k_near]] * max(0.0, 1 - far[k_near] / reach) ** 2
    p[:, 2] += lift
    ob.data.vertices.foreach_set("co", p[:, :3].astype(np.float32).ravel())
    ob.data.update()


def finish(titan_id: str, frame: Titan, out: str) -> None:
    """Names it, leaves only the frame's moves in the file, and writes the GLB (titan_kit.export)."""
    for act in list(bpy.data.actions):
        if act not in frame.clips.values():
            bpy.data.actions.remove(act)
    for name, act in frame.clips.items():
        act.name = name
    title = titan_id.capitalize()
    frame.ob.name = frame.ob.data.name = title
    frame.rig.name = frame.rig.data.name = title + "Rig"
    if frame.rig.animation_data is None:
        frame.rig.animation_data_create()
    k.export(frame.ob, frame.rig, out)
    tris = len(frame.ob.data.polygons)
    print(f"triangles: {tris}  bytes: {os.path.getsize(out)}  bones: {len(frame.rig.data.bones)}  materials: "
          f"{[m.name for m in frame.ob.data.materials]}")
