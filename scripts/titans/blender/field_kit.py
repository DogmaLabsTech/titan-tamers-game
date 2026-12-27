"""Smooth shapes as fields, and an even skin laid exactly on them: for titans that must read as something wet or melted
(water, slime, lava, ice), where the lumps of a metaball sculpt show in the gloss, or whose fur grows out of the coat with
no seam (Tuft).

build_magmite.py is a plain example, build_coalcub.py one with fur, build_voltjaw.py one with plates
(driplet_shapes.py has the same few helpers without Blender). A field takes an (n, 3)
array of points and gives each one's distance to a surface (metres, negative inside). Join shapes with melt(), then
skin_of() makes the closed mesh. The recipe is docs/titan-bar.md.
"""

import math

import bmesh
import bpy
import numpy as np
from mathutils import Vector

import titan_kit as k


class Curve:
    """A smooth curve through (x, y) knots, going on straight past its ends."""

    def __init__(self, knots: list):
        self.x, self.y = (np.array(c, dtype=float) for c in zip(*knots))
        self.m = np.gradient(self.y, self.x)

    def at(self, x: np.ndarray) -> tuple:
        """(value, slope) at each x."""
        i = np.clip(np.searchsorted(self.x, x) - 1, 0, len(self.x) - 2)
        h = self.x[i + 1] - self.x[i]
        u = np.clip((x - self.x[i]) / h, 0.0, 1.0)
        y0, y1, m0, m1 = self.y[i], self.y[i + 1], self.m[i] * h, self.m[i + 1] * h
        y = (2 * u ** 3 - 3 * u ** 2 + 1) * y0 + (u ** 3 - 2 * u ** 2 + u) * m0 + (3 * u ** 2 - 2 * u ** 3) * y1 + (u ** 3 - u ** 2) * m1
        dy = ((6 * u ** 2 - 6 * u) * (y0 - y1) + (3 * u ** 2 - 4 * u + 1) * m0 + (3 * u ** 2 - 2 * u) * m1) / h
        past = x - np.clip(x, self.x[0], self.x[-1])
        return y + past * dy, dy


def melt(a: np.ndarray, b: np.ndarray, soft) -> np.ndarray:
    """Two shapes run together, the seam filled `soft` metres wide."""
    h = np.clip(0.5 + 0.5 * (b - a) / soft, 0.0, 1.0)
    return b * (1 - h) + a * h - soft * h * (1 - h)


def tube(p: np.ndarray, path: list, radii: list, steps: int = 18) -> np.ndarray:
    """The distance to a rope along a smooth path through the points, its radius going through `radii`."""
    share = np.linspace(0.0, 1.0, len(path))
    t = np.linspace(0.0, 1.0, steps + 1)
    line = np.stack([Curve(list(zip(share, [q[i] for q in path]))).at(t)[0] for i in range(3)], axis=1)
    thick = Curve(list(zip(np.linspace(0.0, 1.0, len(radii)), radii))).at(t)[0]
    best = np.full(len(p), np.inf)
    for a, b, ra, rb in zip(line, line[1:], thick, thick[1:]):
        ab = b - a
        u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
        best = np.minimum(best, np.linalg.norm(p - a - u[:, None] * ab, axis=1) - (ra + (rb - ra) * u))
    return best


class Tuft:
    """One big tuft of fur as a field: a leaf shape that grows out of a skin, broad most of the way and drawn out to a soft point.
    `root`: where it leaves the skin; `out`: the way out of the skin there; `comb`: the way the coat is brushed; `lift` (degrees) how
    far it stands off the skin; `bend` (a share of its length) lifts its point further (over 0) or lays it back on the skin; `sway`
    (a share of its length) curves its point to one side; `sharp`: over 0.8 draws it out to a keener point."""

    def __init__(self, root, out, comb, length: float, width: float, thick: float, lift: float = 18.0, bend: float = 0.0, sway: float = 0.0, sharp: float = 0.8):
        out, comb = (np.array(v, dtype=float) for v in (out, comb))
        out /= np.linalg.norm(out)
        flat = comb - out * (comb @ out)
        flat /= np.linalg.norm(flat)
        a = math.radians(lift)
        self.along = flat * math.cos(a) + out * math.sin(a)
        self.up = out * math.cos(a) - flat * math.sin(a)
        self.side = np.cross(self.up, self.along)
        self.root = np.array(root, dtype=float) - out * thick * 0.55
        self.length, self.width, self.thick, self.bend, self.sway, self.sharp = length, width, thick, bend, sway, sharp

    def share(self, p: np.ndarray) -> np.ndarray:
        """How far along it each point is: 0 at its root, 1 at its point."""
        return (p - self.root) @ self.along / self.length

    def field(self, p: np.ndarray) -> np.ndarray:
        d = np.full(len(p), 1.0)
        middle = self.root + self.along * self.length * 0.5
        far = np.linalg.norm(p - middle, axis=1)
        near = far < self.length * 0.75 + self.width
        d[~near] = far[~near] - self.length * 0.5 - self.width * 0.2
        q = p[near] - self.root
        u = q @ self.along / self.length
        t = np.clip(u, 0.0, 1.0)
        leaf = ((1.0 - t) * (1.0 + 1.6 * t)) ** self.sharp
        wide, high = np.maximum(self.width * leaf, 0.0065), np.maximum(self.thick * leaf ** 0.7, 0.0060)
        v = (q @ self.side - self.sway * self.length * t * t) / wide
        w = (q @ self.up - self.bend * self.length * t * t) / high
        e = np.where(u > 1.0, (u - 1.0) * self.length, np.where(u < 0.0, -u * self.length, 0.0)) / high
        r = np.sqrt(v * v + w * w + e * e)
        g = np.sqrt((v / wide) ** 2 + (w / high) ** 2 + (e / high) ** 2)
        d[near] = (r - 1.0) * r / np.maximum(g, 1e-6)
        return d


def onto(field, inside, way, far: float = 0.7) -> tuple:
    """(the point, the way out) where a line from a point inside a shape leaves it, found from outside."""
    way = np.array(way, dtype=float)
    way /= np.linalg.norm(way)
    at = np.array(inside, dtype=float) + way * far
    for i in range(120):
        step = float(field(at[None])[0])
        at = at - way * step * 0.9 * 0.97 ** i  # shorter and shorter: in a crease it would swing to and fro
        if abs(step) < 1e-5:
            break
    if abs(step) > 0.003:
        raise RuntimeError(f"onto: no skin found on the way {way.round(3)} from {np.array(inside).round(3)}")
    h = 2e-3 * np.eye(3)
    out = field(at + h) - field(at - h)
    return at, out / np.linalg.norm(out)


def towards(field, p: np.ndarray, rounds: int = 1) -> np.ndarray:
    """The points moved onto the field's surface."""
    h = 4e-4
    for _ in range(rounds):
        d = field(p)
        g = np.stack([field(p + h * e) - field(p - h * e) for e in np.eye(3)], axis=1) / (2 * h)
        step = (d / np.maximum((g * g).sum(axis=1), 0.05))[:, None] * g
        p = p - np.clip(step, -0.01, 0.01)
    return p


def mend(f: np.ndarray) -> int:
    """Fills the places where two folds of a shape come nearer than a cell, so the net on it cannot tear: where the corners of a
    grid square lie in, out, in, out going round it, the outside corner nearest the shape is made inside. Returns how many."""
    filled = 0
    for _ in range(40):
        inside, now = f < 0, 0
        for a, b in ((0, 1), (0, 2), (1, 2)):
            def at(da: int, db: int, x: np.ndarray) -> np.ndarray:
                cut = [slice(None)] * 3
                cut[a], cut[b] = slice(da, x.shape[a] - 1 + da), slice(db, x.shape[b] - 1 + db)
                return x[tuple(cut)]
            s00, s01, s10, s11 = (at(*c, inside) for c in ((0, 0), (0, 1), (1, 0), (1, 1)))
            for one, two, cross in (((0, 1), (1, 0), s00 & s11 & ~s01 & ~s10), ((0, 0), (1, 1), s01 & s10 & ~s00 & ~s11)):
                if not cross.any():
                    continue
                x, y = at(*one, f), at(*two, f)
                first = cross & (x <= y)
                x[first] = -1e-4
                y[cross & ~first] = -1e-4
                now += int(cross.sum())
        filled += now
        if not now:
            break
    return filled


def net(field, lo: np.ndarray, hi: tuple, cell: float, close: bool = False) -> tuple:
    """Surface nets: (points, four-sided faces, edges, how many edges do not join exactly two faces): one point in
    every cell the surface crosses."""
    n = np.ceil((np.array(hi) - lo) / cell).astype(int) + 1
    grid = np.stack(np.meshgrid(*(np.arange(c) for c in n), indexing="ij"), axis=-1)
    f = field(lo + cell * grid.reshape(-1, 3)).reshape(n)
    if close:
        mend(f)
    corners = np.array([(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)])
    base = grid[:-1, :-1, :-1].reshape(-1, 3)
    at = [f[tuple((base + c).T)] for c in corners]
    inside = sum((a < 0).astype(int) for a in at)
    crossed = (inside > 0) & (inside < 8)
    cells, at = base[crossed], [a[crossed] for a in at]
    total, count = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for i, a in enumerate(corners):
        for j, b in enumerate(corners):
            if j > i and np.abs(a - b).sum() == 1:
                cut = (at[i] < 0) != (at[j] < 0)
                t = np.where(cut, at[i] / np.where(cut, at[i] - at[j], 1.0), 0.0)
                total += np.where(cut[:, None], a + t[:, None] * (b - a), 0.0)
                count += cut
    p = lo + cell * (cells + total / count[:, None])
    number = np.full(n, -1)
    number[tuple(cells.T)] = np.arange(len(cells))
    faces = []
    for axis in range(3):
        one, u, v = np.eye(3, dtype=int)[axis], np.eye(3, dtype=int)[(axis + 1) % 3], np.eye(3, dtype=int)[(axis + 2) % 3]
        g = grid.reshape(-1, 3)
        g = g[(g[:, axis] < n[axis] - 1) & (g[:, (axis + 1) % 3] > 0) & (g[:, (axis + 2) % 3] > 0)]
        here, there = f[tuple(g.T)] < 0, f[tuple((g + one).T)] < 0
        g, out = g[here != there], here[here != there]
        quad = np.stack([number[tuple(q.T)] for q in (g, g - u, g - u - v, g - v)], axis=1)
        faces.append(np.where(out[:, None], quad, quad[:, ::-1]))
    faces = np.concatenate(faces)
    edges = np.sort(np.concatenate([faces[:, [i, (i + 1) % 4]] for i in range(4)]), axis=1)
    edges, uses = np.unique(edges, axis=0, return_counts=True)
    return p, faces, edges, int((uses != 2).sum() + (faces < 0).sum())


def skin_of(name: str, field, lo: tuple, hi: tuple, cell: float, settle: int = 14, close: bool = False) -> bpy.types.Object:
    """A closed, even skin on a field: a net of points `cell` metres apart, spread evenly along the surface and laid
    exactly on it. Where two folds of the surface share a cell the net tears: then it is laid a little finer and a
    little to the side. `close` fills the folds that are too narrow instead (tufts of fur that lie close to a coat)."""
    for i in range(20):
        p, faces, edges, torn = net(field, np.array(lo) - cell * np.array([0.37, 0.61, 0.23]) * (i % 5), hi, cell, close)
        if not torn:
            break
        cell *= 0.996
    else:
        raise RuntimeError(f"{name}: its skin is not one closed surface ({torn} bad edges at a cell of {cell:.4f} m)")
    print(f"{name}: {len(faces)} faces at a cell of {cell:.5f} m")
    each = np.bincount(edges.ravel(), minlength=len(p))[:, None]
    for _ in range(settle):
        near = np.zeros_like(p)
        np.add.at(near, edges[:, 0], p[edges[:, 1]])
        np.add.at(near, edges[:, 1], p[edges[:, 0]])
        p = towards(field, p + 0.5 * (near / each - p))
    p = towards(field, p, 4)
    me = bpy.data.meshes.new(name)
    me.from_pydata(p.tolist(), [], faces.tolist())
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method="SHORT_EDGE")
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(me)
    bm.free()
    return k.link(name, me)


def true_normals(me: bpy.types.Mesh, field) -> None:
    """Lights every point as the field itself faces there (over a few millimetres), not as its few triangles do."""
    p = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", p)
    p, h = p.reshape(-1, 3), 5e-3
    g = np.stack([field(p + h * e) - field(p - h * e) for e in np.eye(3)], axis=1)
    me.normals_split_custom_set_from_vertices((g / np.linalg.norm(g, axis=1)[:, None]).tolist())


def light_flat(ob: bpy.types.Object, facing) -> None:
    """Lights a drawn part (an eye) flat again, as titan_kit.part(facing=...) does: call it after moving its points. The mesh keeps
    those lights as leanings off its own faces, so a moved point leans wrong, its tangent with it, and the eye, which the game
    shuts along the tangents, closes askew. Its faces that look back into the head go: nobody sees them, and in the game
    their points move the wrong way when it shuts, a thin dark curve across the head."""
    way = facing.normalized()
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[face for face in bm.faces if face.normal.dot(way) < 0.0], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.normals_split_custom_set([way] * len(ob.data.loops))


KIT_NET = k.uv_unwrap


def lay_net(piece):
    """A stand-in for titan_kit.uv_unwrap that cuts the skin into pieces first: piece(the middle of a face) says which it belongs to
    (a bool or a number). Laid in one piece with a round body, an arm, a nose or a tail can come to lie on top of it, and each then
    shows the other's paint in speckles. It fails when any of the net still lies double."""
    def lay(ob) -> None:
        cut = ob.copy()
        cut.data = ob.data.copy()
        bpy.context.collection.objects.link(cut)
        bm = bmesh.new()
        bm.from_mesh(cut.data)
        of = {face.index: piece(face.calc_center_median()) for face in bm.faces}
        bmesh.ops.split_edges(bm, edges=[e for e in bm.edges if len({of[face.index] for face in e.link_faces}) == 2])
        bm.to_mesh(cut.data)
        bm.free()
        KIT_NET(cut)
        uv = np.empty(len(cut.data.loops) * 2)
        cut.data.uv_layers.active.data.foreach_get("uv", uv)
        layer = ob.data.uv_layers.active or ob.data.uv_layers.new(name="UVMap")
        layer.data.foreach_set("uv", uv)
        bpy.data.objects.remove(cut)
        bpy.context.view_layer.update()  # the kit walks the layer's objects next
        twice = lies_double(ob.data, uv.reshape(-1, 2))
        print(f"the skin's net lies double on {twice:.3%}")
        if twice > 0.0005:
            raise RuntimeError(f"{twice:.2%} of the skin's net lies on another part of it")
    return lay


def lay_charts(ob: bpy.types.Object, piece: np.ndarray, spread: float = 60.0, least: int = 36) -> None:
    """The skin's net for a body of many parts (plates): cut into charts that lie on one part each (`piece`: a number for every
    face) and bend less than `spread` degrees, every chart pressed flat along its own way out and packed. titan_kit.uv_unwrap cuts
    along every crease and leaves a thousand crumbs of one triangle, which take most of the picture. Charts of fewer than `least`
    faces go to the neighbour they share most of their edge with, on another part or bent a little further too."""
    me = ob.data
    n, centre, area = (np.empty(len(me.polygons) * c) for c in (3, 3, 1))
    me.polygons.foreach_get("normal", n)
    me.polygons.foreach_get("center", centre)
    me.polygons.foreach_get("area", area)
    n = n.reshape(-1, 3)
    beside: dict = {}
    for face in me.polygons:
        for key in face.edge_keys:
            beside.setdefault(key, []).append(face.index)
    near = [[] for _ in me.polygons]
    for (a, b), faces in beside.items():
        if len(faces) == 2:
            length = (me.vertices[a].co - me.vertices[b].co).length
            near[faces[0]].append((faces[1], length))
            near[faces[1]].append((faces[0], length))
    chart, ways, limit = np.full(len(n), -1), [], math.cos(math.radians(spread))
    for seed in np.argsort(-area):
        if chart[seed] >= 0:
            continue
        mine, way = len(ways), n[seed].copy()
        chart[seed], edge, total = mine, [seed], n[seed] * area[seed]
        while edge:
            now, edge = edge, []
            for i in now:
                for j, _ in near[i]:
                    if chart[j] < 0 and piece[j] == piece[seed] and n[j] @ way > limit:
                        chart[j] = mine
                        total += n[j] * area[j]
                        edge.append(j)
            way = total / np.linalg.norm(total)
        ways.append(way)
    ways = np.array(ways)
    for _ in range(12):
        size = np.bincount(chart, minlength=len(ways))
        moved = 0
        for small in np.nonzero((size > 0) & (size < least))[0]:
            faces = np.nonzero(chart == small)[0]
            shared: dict = {}
            for i in faces:
                for j, length in near[i]:
                    if chart[j] != small and (n[faces] @ ways[chart[j]]).min() > 0.25:
                        shared[chart[j]] = shared.get(chart[j], 0.0) + length
            if shared:
                chart[faces] = max(shared, key=shared.get)
                moved += 1
        if not moved:
            break
    layer = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    uv, centre = np.empty((len(me.loops), 2)), centre.reshape(-1, 3)
    wait, laid = [np.nonzero(chart == c)[0] for c in np.unique(chart)], 0
    while wait:
        faces = wait.pop()
        z = Vector((n[faces] * area[faces, None]).sum(axis=0)).normalized()
        x = z.orthogonal().normalized()
        y = z.cross(x)
        loops = [loop for i in faces for loop in me.polygons[i].loop_indices]
        at = np.array([tuple(me.vertices[me.loops[loop].vertex_index].co) for loop in loops])
        flat = np.stack([at @ np.array(x), at @ np.array(y)], axis=1)
        low, wide = flat.min(axis=0), max(1e-6, float(np.ptp(flat, axis=0).max()))
        uv[loops] = (flat - low) / wide
        if len(faces) > 3 and lies_double(me, uv, 256, faces) > 0.002:  # it curls over itself: cut it in two across its longest way
            away = centre[faces] - centre[faces].mean(axis=0)
            along = away @ np.linalg.svd(away, full_matrices=False)[2][0]
            half = along > np.median(along)
            if half.any() and not half.all():
                wait += [faces[half], faces[~half]]
                continue
        uv[loops] = flat - low + np.array((10.0 * laid, 0.0))  # each chart on its own patch of floor
        laid += 1
    layer.data.foreach_set("uv", uv.ravel())
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin_method="ADD", margin=0.009)
    bpy.ops.object.mode_set(mode="OBJECT")
    flat = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", flat)
    twice = lies_double(me, flat.reshape(-1, 2))
    print(f"the skin's net: {laid} charts, lies double on {twice:.3%}")
    if twice > 0.0008:
        raise RuntimeError(f"{twice:.2%} of the skin's net lies on another part of it")


def where(ob: bpy.types.Object, size: int) -> tuple:
    """(the place, the way out) of the skin under every pixel of its net, as two (size * size, 3) arrays: for marks that are worked
    out here at once and handed to the bakes as one picture (`picture`). Eighty of them as shader nodes take minutes."""
    out = []
    for what in ("Position", "Normal"):
        img = bpy.data.images.new(what, size, size, alpha=False, float_buffer=True, is_data=True)
        mat = bpy.data.materials.new(what)
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        light, end = nodes.new("ShaderNodeEmission"), nodes.new("ShaderNodeOutputMaterial")
        links.new(nodes.new("ShaderNodeNewGeometry").outputs[what], light.inputs["Color"])
        links.new(light.outputs[0], end.inputs["Surface"])
        k._bake(ob, mat, img, "EMIT", 1)
        px = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(px)
        out.append(px.reshape(-1, 4)[:, :3].astype(float))
        bpy.data.images.remove(img)
        bpy.data.materials.remove(mat)
    return tuple(out)


def fill_round(name: str, covered: np.ndarray) -> None:
    """Fills what lies round the charts of a baked picture (its name) with the colours nearest to them, softer and softer further out. Seen from
    afar the game reads the picture shrunk, and black between the charts would show as dirt along their edges. covered: where the
    skin is, one row after the other, at any size a power of two times the picture's."""
    img = bpy.data.images[name]
    size = img.size[0]
    px = np.empty(size * size * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(size, size, 4)
    step_ = int(round(math.sqrt(len(covered)))) // size
    mask = covered.reshape(size * step_, size * step_).reshape(size, step_, size, step_).all(axis=(1, 3)).astype(np.float32)
    levels = [(px[:, :, :3] * mask[:, :, None], mask)]
    while levels[-1][1].shape[0] > 1:
        colour, weight = (x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, -1).sum(axis=(1, 3)) for x in levels[-1])
        weight = weight[:, :, 0]
        share = np.minimum(1.0, weight)
        levels.append((colour * (share / np.maximum(weight, 1e-6))[:, :, None], share))
    full = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)[:, :, None]
    for colour, weight in reversed(levels[:-1]):
        full = colour + full.repeat(2, axis=0).repeat(2, axis=1) * (1.0 - weight)[:, :, None]
    px[:, :, :3] = full
    img.pixels.foreach_set(px.ravel())
    img.save()


def picture(name: str, values: np.ndarray, size: int) -> bpy.types.Image:
    """One number for every pixel of the net (red, green and blue alike), or three (a colour), as a picture the bakes can read."""
    img = bpy.data.images.new(name, size, size, alpha=False, float_buffer=True, is_data=True)
    px = np.ones((size * size, 4), np.float32)
    px[:, :3] = values.reshape(len(px), -1)
    img.pixels.foreach_set(px.ravel())
    img.pack()
    return img


def lies_double(mesh, uv: np.ndarray, size: int = 1024, faces=None) -> float:
    """How much of the net (or of these faces of it) lies under another part of it, 0 to 1."""
    seen = np.zeros((size, size), np.int16)
    for face in mesh.polygons if faces is None else (mesh.polygons[i] for i in faces):
        p = uv[face.loop_start:face.loop_start + face.loop_total] * size - 0.5
        lo, hi = np.maximum(np.ceil(p.min(0)), 0).astype(int), np.minimum(np.floor(p.max(0)), size - 1).astype(int)
        if (hi < lo).any():
            continue
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        side = [(b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(p, np.roll(p, -1, 0))]
        seen[y, x] += np.all([d > 1e-6 for d in side], axis=0) | np.all([d < -1e-6 for d in side], axis=0)
    return float((seen > 1).sum() / max(1, (seen > 0).sum()))
