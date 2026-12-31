"""The clothing shop's kit (build_shop_room.py): pieces with round edges, painted by corner, gathered into a few meshes, then the
shade that a painter would put in: brushy patches, wood grain, lit edges, soft occlusion and the lamps' warm pools.
Everything is written in the game's axes (x right, y up, z towards the camera), metres; `finish` turns it for Blender.
"""
import math
import random

import bpy  # first: as a package it brings bmesh
import bmesh
import numpy as np
from mathutils import Matrix, Vector, noise
from mathutils.bvhtree import BVHTree

SHADE = np.array((0.40, 0.28, 0.28))          # what a deep corner leaves of the paint: warm, never grey
AO_FAR, AO_RAYS, AO_POWER = 0.85, 44, 1.25


def C(h: str) -> tuple:
    """"rrggbb" as linear light (vertex colours are kept so)."""
    v = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in v)


def mix(a: tuple, b: tuple, t: float) -> tuple:
    t = min(max(t, 0.0), 1.0)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def times(a: tuple, k: float) -> tuple:
    return tuple(x * k for x in a)


def move(x: float, y: float, z: float, turn: float = 0.0, tilt: float = 0.0, roll: float = 0.0, size: float = 1.0) -> Matrix:
    """To a place; turn round y, then tilt round x, then roll round z (radians)."""
    return (Matrix.Translation((x, y, z)) @ Matrix.Rotation(turn, 4, "Y") @ Matrix.Rotation(tilt, 4, "X") @ Matrix.Rotation(roll, 4, "Z")
            @ Matrix.Diagonal((size, size, size, 1.0)))


FACE_Z = Matrix.Rotation(math.pi / 2, 4, "X")   # a lathe's upright axis turned to look along +z


class Kit:
    def __init__(self, seed: int = 7) -> None:
        self.rng = random.Random(seed)
        self.group = "Room"
        self.parts: dict[str, list] = {}
        self.lamps: list = []                    # (place, colour, reach, strength): warm pools baked into the paint

    # --- the pieces ---------------------------------------------------------------------------------------------------------

    def add(self, bm: bmesh.types.BMesh, colour, mat: str = "Paint", m: Matrix | None = None, grain: str = "", vary: float = 1.0,
            turn_out: bool = True, form: float = 1.0) -> None:
        """colour: one, or f(corner, face's middle) in the piece's own space. grain: the way wood's lines run there ("x", "y", "z")."""
        if turn_out:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.verts.index_update()
        verts = [v.co.copy() for v in bm.verts]
        lit = bm.verts.layers.float.get("lit")
        edge = [v[lit] if lit else 0.0 for v in bm.verts]
        faces, paint, idx = [], [], []
        for f in bm.faces:
            mid = f.calc_center_median()
            ring = [v.index for v in f.verts]
            faces.append(ring)
            for i in ring:
                paint.append(colour(verts[i], mid) if callable(colour) else colour)
                idx.append(i)
        bm.free()
        lo = min(v.y for v in verts)
        hi = max(v.y for v in verts)
        m = m or Matrix.Identity(4)
        way = {"x": 0, "y": 1, "z": 2}.get(grain, -1)
        self.parts.setdefault(self.group, []).append({
            "v": [m @ v for v in verts], "own": verts, "f": faces, "c": paint, "i": idx, "edge": edge, "mat": mat, "grain": way,
            "vary": vary, "seed": self.rng.uniform(0, 90), "lo": lo, "hi": max(hi, lo + 1e-3), "form": form, "flip": m.determinant() < 0})

    def box(self, size: tuple, centre: tuple, colour, bevel: float = 0.02, m: Matrix | None = None, cuts: tuple = (1, 1, 1), mat: str = "Paint",
            grain: str = "", shape=None, edge: float = 1.0, vary: float = 1.0, form: float = 1.0, skip: str = "") -> None:
        """A box with truly round edges; cuts: pieces along each side; shape: moves each corner afterwards; skip: sides that nobody
        sees and are left out ("-z -y")."""
        h = [s / 2 for s in size]
        b = min(bevel, min(h) * 0.999)
        lines = []
        for k in range(3):
            inner = h[k] - b
            n = cuts[k]
            lines.append([-h[k]] + ([-inner + 2 * inner * i / n for i in range(n + 1)] if inner > 0.002 else [0.0]) + [h[k]])
        bm = bmesh.new()
        lit = bm.verts.layers.float.new("lit")
        seen: dict = {}

        def vert(p: tuple):
            key = tuple(round(c, 5) for c in p)
            if key not in seen:
                core = [min(max(c, -(h[k] - b)), h[k] - b) for k, c in enumerate(p)]
                out = Vector([c - d for c, d in zip(p, core)])
                sides = sum(1 for c in out if abs(c) > 1e-7)
                q = Vector(core) + (out.normalized() * b if out.length > 1e-7 else out)
                if shape:
                    q = Vector(shape(q))
                v = bm.verts.new(q)
                v[lit] = edge if sides >= 2 else 0.0
                seen[key] = v
            return seen[key]

        for k in range(3):
            u, w = (k + 1) % 3, (k + 2) % 3
            for s in (-1, 1):
                if "-+"[s > 0] + "xyz"[k] in skip:
                    continue
                for i in range(len(lines[u]) - 1):
                    for j in range(len(lines[w]) - 1):
                        ring = []
                        for a, c in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                            p = [0.0] * 3
                            p[k], p[u], p[w] = s * h[k], lines[u][a], lines[w][c]
                            ring.append(vert(tuple(p)))
                        ring = ring if s > 0 else ring[::-1]
                        if len(set(ring)) > 2:
                            bm.faces.new(ring)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        place = Matrix.Translation(centre)
        self.add(bm, colour, mat, (m @ place) if m else place, grain, vary, form=form)

    def lathe(self, profile: list, colour, m: Matrix | None = None, seg: int = 24, mat: str = "Paint", grain: str = "", shape=None, vary: float = 1.0,
              lit: tuple = (), form: float = 1.0) -> None:
        """profile [(radius, height), ...] turned about y. lit: the profile's points that catch the light."""
        bm = bmesh.new()
        layer = bm.verts.layers.float.new("lit")
        rings = []
        for i in range(seg):
            a = math.tau * i / seg
            ring = []
            for k, (r, y) in enumerate(profile):
                p = Vector((r * math.cos(a), y, r * math.sin(a)))
                v = bm.verts.new(shape(p) if shape else p)
                v[layer] = 1.0 if k in lit else 0.0
                ring.append(v)
            rings.append(ring)
        for i in range(seg):
            a, b = rings[i], rings[(i + 1) % seg]
            for j in range(len(profile) - 1):
                bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
        self.add(bm, colour, mat, m, grain, vary, form=form)

    def ball(self, r: float, centre: tuple, colour, m: Matrix | None = None, seg: int = 14, squash: tuple = (1.0, 1.0, 1.0), mat: str = "Paint", vary: float = 1.0) -> None:
        n = max(4, seg // 2)
        prof = [(r * math.sin(math.pi * i / n), -r * math.cos(math.pi * i / n)) for i in range(n + 1)]
        place = Matrix.Translation(centre)
        self.lathe(prof, colour, (m @ place) if m else place, seg, mat, shape=lambda p: Vector((p.x * squash[0], p.y * squash[1], p.z * squash[2])), vary=vary)

    def tube(self, path: list, radius, colour, sides: int = 8, m: Matrix | None = None, mat: str = "Paint", closed: bool = False, caps: bool = True,
             grain: str = "", flat: float = 1.0, up: Vector | None = None, vary: float = 1.0) -> None:
        """A round bar through the points; radius: one, or one for each point. flat: how thick it is across `up`."""
        pts = [Vector(p) for p in path]
        n = len(pts)
        bm = bmesh.new()
        rings, side = [], None
        for i, p in enumerate(pts):
            a = pts[(i - 1) % n] if closed or i else pts[0]
            b = pts[(i + 1) % n] if closed or i < n - 1 else pts[-1]
            way = (b - a).normalized()
            if up is not None:
                side = up.cross(way).normalized()
            else:
                side = (way.orthogonal() if side is None else side - way * side.dot(way)).normalized()
            over = way.cross(side)
            r = radius[i] if isinstance(radius, (list, tuple)) else radius
            rings.append([bm.verts.new(p + (side * math.cos(t) + over * math.sin(t) * flat) * r) for t in [math.tau * k / sides for k in range(sides)]])
        for i in range(n if closed else n - 1):
            a, b = rings[i], rings[(i + 1) % n]
            for k in range(sides):
                bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        if caps and not closed:
            bm.faces.new(rings[0])
            bm.faces.new(rings[-1])
        self.add(bm, colour, mat, m, grain, vary)

    def grid(self, f, nu: int, nv: int, colour, m: Matrix | None = None, mat: str = "Paint", grain: str = "", vary: float = 1.0, close: bool = False, form: float = 1.0,
             drop=None) -> None:
        """A cloth or a wall: f(u, v) for u, v from 0 to 1; it looks along (df/du x df/dv). drop(u, v): no face there."""
        bm = bmesh.new()
        rows = [[bm.verts.new(f(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu if close else nu + 1)]
        for i in range(nu):
            a, b = rows[i], rows[(i + 1) % len(rows)]
            for j in range(nv):
                if drop is None or not drop((i + 0.5) / nu, (j + 0.5) / nv):
                    bm.faces.new((a[j], b[j], b[j + 1], a[j + 1]))
        self.add(bm, colour, mat, m, grain, vary, turn_out=False, form=form)

    def flat(self, points: list, y: float, colour, m: Matrix | None = None, mat: str = "Paint", vary: float = 1.0) -> None:
        """A flat shape lying at height y, looking up; points (x, z)."""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new((x, y, z)) for x, z in points])
        f.normal_update()
        if f.normal.y < 0:
            f.normal_flip()
        self.add(bm, colour, mat, m, "", vary, turn_out=False, form=0.0)

    def slab(self, outline: list, thick: float, colour, m: Matrix | None = None, bevel: float = 0.008, mat: str = "Paint", grain: str = "", steps: int = 2, vary: float = 1.0) -> None:
        """An outline (x, y) as a board that looks along +z, from z = 0 to `thick`, its front edge rounded."""
        n = len(outline)
        area = sum(outline[i][0] * outline[(i + 1) % n][1] - outline[(i + 1) % n][0] * outline[i][1] for i in range(n))
        pts = outline if area > 0 else outline[::-1]

        def inset(d: float) -> list:
            out = []
            for i in range(n):
                p, a, b = Vector(pts[i]), Vector(pts[i - 1]), Vector(pts[(i + 1) % n])
                e, g = (p - a).normalized(), (b - p).normalized()
                na, nb = Vector((-e.y, e.x)), Vector((-g.y, g.x))
                w = (na + nb)
                w = w / max(w.dot(na), 0.45) if w.length > 1e-6 else na
                out.append(p + w * d)
            return out
        bm = bmesh.new()
        lit = bm.verts.layers.float.new("lit")
        rings = []
        for k in range(steps + 2):
            t = math.pi / 2 * (k - 1) / steps
            z, d = (0.0, 0.0) if k == 0 else (thick - bevel + bevel * math.sin(t), bevel * (1 - math.cos(t)))
            ring = [bm.verts.new((p[0], p[1], z)) for p in inset(d)]
            for v in ring:
                v[lit] = 1.0 if 0 < k < steps + 1 else 0.0
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        bm.faces.new(rings[-1])
        self.add(bm, colour, mat, m, grain, vary, turn_out=False)

    def streaks(self, wide: float, tall: float, n: int, colour, m: Matrix, along: str = "x", out: float = 0.0009) -> None:
        """Brush strokes of wood grain on a flat face, `wide` by `tall` round m, that looks along +z."""
        for _ in range(n):
            long, fat = (wide, tall) if along == "x" else (tall, wide)
            size = min(long * 0.8, self.rng.uniform(0.18, 0.55))
            a = self.rng.uniform(-long / 2 + 0.02, long / 2 - size - 0.02)
            y, w = self.rng.uniform(-0.40, 0.40) * fat, min(fat * 0.09, self.rng.uniform(0.0022, 0.005))
            pts = [(a, y), (a + size * 0.35, y - w), (a + size, y + w * 0.4), (a + size * 0.55, y + w)]
            ink = times(colour, self.rng.choice((0.70, 0.76, 0.82, 1.22)))
            bm = bmesh.new()
            f = bm.faces.new([bm.verts.new((p, q, out) if along == "x" else (q, p, out)) for p, q in pts])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            self.add(bm, ink, m=m, turn_out=False, form=0.0, vary=0.5)

    # --- the paint ----------------------------------------------------------------------------------------------------------

    def finish(self) -> list:
        """The gathered meshes as Blender objects, painted."""
        t = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
        every_v, every_f = [], []
        for parts in self.parts.values():
            for p in parts:
                if p["mat"].startswith("Glow"):
                    continue
                base = len(every_v)
                every_v += p["v"]
                every_f += [[i + base for i in f] for f in p["f"]]
        tree = BVHTree.FromPolygons(every_v, every_f)
        rays = hemisphere(AO_RAYS)
        obs = []
        for name, parts in self.parts.items():
            verts, faces, mats, names = [], [], [], []
            for p in parts:
                base = len(verts)
                verts += p["v"]
                faces += [[i + base for i in (f[::-1] if p["flip"] else f)] for f in p["f"]]
                if p["mat"] not in names:
                    names.append(p["mat"])
                mats += [names.index(p["mat"])] * len(p["f"])
            me = bpy.data.meshes.new(name)
            me.from_pydata(verts, [], faces)
            for n in names:
                me.materials.append(material(n))
            me.polygons.foreach_set("material_index", mats)
            me.polygons.foreach_set("use_smooth", [True] * len(faces))
            me.set_sharp_from_angle(angle=math.radians(50))
            ob = bpy.data.objects.new(name, me)
            bpy.context.scene.collection.objects.link(ob)
            w = ob.modifiers.new("Even", "WEIGHTED_NORMAL")
            w.keep_sharp, w.weight = True, 80
            bpy.context.view_layer.update()
            done = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            ob.modifiers.clear()
            ob.data = done
            done.name = name
            normals = np.empty(len(done.loops) * 3)
            done.corner_normals.foreach_get("vector", normals)
            colours = self.painted(parts, verts, normals.reshape(-1, 3), tree, rays)
            layer = done.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
            layer.data.foreach_set("color", np.concatenate([np.clip(colours, 0, 1), np.ones((len(colours), 1))], axis=1).ravel())
            done.transform(t.to_4x4())
            obs.append(ob)
        return obs

    def painted(self, parts: list, verts: list, normals: np.ndarray, tree: BVHTree, rays: np.ndarray) -> np.ndarray:
        out = np.empty((len(normals), 3))
        at = 0
        base = 0
        seen: dict = {}
        for p in parts:
            glow = p["mat"].startswith("Glow")
            strokes: dict = {}
            order = p["i"]
            if p["flip"]:
                raise ValueError("no mirrored pieces")
            for i, colour in zip(order, p["c"]):
                co = p["v"][i]
                c = np.array(colour, dtype=float)
                if not glow:
                    if i not in strokes:
                        own, s = p["own"][i], p["seed"]
                        q = Vector((co.x + s, co.y, co.z - s))
                        patch = noise.noise(q * 1.3) * 0.075 + noise.noise(q * 5.0) * 0.055
                        warm = noise.noise(q * 1.9 + Vector((7, 3, 1))) * 0.05
                        if p["grain"] >= 0:
                            g = Vector((own.x, own.y, own.z)) * 17.0
                            g[p["grain"]] *= 0.09
                            patch += noise.noise(g + Vector((s, s, s))) * 0.15
                        rise = (own.y - p["lo"]) / (p["hi"] - p["lo"])
                        strokes[i] = (patch * p["vary"], warm * p["vary"], rise)
                    patch, warm, rise = strokes[i]
                    n = normals[at]
                    key = (round(co.x, 3), round(co.y, 3), round(co.z, 3), round(n[0], 1), round(n[1], 1), round(n[2], 1))
                    if key not in seen:
                        seen[key] = self.light_at(co, n, tree, rays)
                    open_, pool = seen[key]
                    k = 1.0 + patch + p["form"] * (0.075 * n[1] + 0.07 * (rise - 0.5)) + 0.20 * p["edge"][i]
                    c = c * k * np.array((1.0 + warm, 1.0, 1.0 - warm))
                    c = c * (SHADE + (1.0 - SHADE) * open_) * (1.0 + pool)
                out[at] = c
                at += 1
            base += len(p["v"])
        return out

    def light_at(self, co: Vector, n: np.ndarray, tree: BVHTree, rays: np.ndarray) -> tuple:
        up = np.array((0.0, 1.0, 0.0)) if abs(n[1]) < 0.9 else np.array((1.0, 0.0, 0.0))
        u = np.cross(up, n)
        u /= max(np.linalg.norm(u), 1e-9)
        w = np.cross(n, u)
        eye = co + Vector(n) * 0.006
        shut = 0.0
        cast = tree.ray_cast
        for d in rays @ np.array((u, w, n)):
            far = cast(eye, d, AO_FAR)[3]
            if far is not None:
                shut += (1.0 - far / AO_FAR) ** 0.6
        open_ = max(0.0, 1.0 - shut / len(rays)) ** AO_POWER
        pool = np.zeros(3)
        for place, colour, reach, strong in self.lamps:
            way = Vector(place) - co
            far = way.length
            if far > reach * 3:
                continue
            way /= max(far, 1e-4)
            face = max(0.0, way.dot(Vector(n)) * 0.8 + 0.2)
            if face <= 0.0 or cast(eye, way, max(far - 0.16, 0.01))[3] is not None:
                continue
            pool += np.array(colour) * strong * face / (1.0 + (far / reach * 2.2) ** 2)
        return open_, pool


def hemisphere(n: int) -> np.ndarray:
    """Directions over a surface, closer together towards its normal (as light falls on it)."""
    out = []
    for i in range(n):
        r, a = math.sqrt((i + 0.5) / n), i * math.pi * (3 - math.sqrt(5))
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(max(0.0, 1 - r * r))))
    return np.array(out)


def material(name: str) -> bpy.types.Material:
    """Paint, Metal, Glow...: the game puts its own on by these names (FusionLab.painted)."""
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shade = nodes["Principled BSDF"]
    shade.inputs["Roughness"].default_value = 0.34 if name == "Metal" else 0.85
    paint = nodes.new("ShaderNodeVertexColor")
    paint.layer_name = "Color"
    links.new(paint.outputs["Color"], shade.inputs["Base Color"])
    if name.startswith("Glow"):
        links.new(paint.outputs["Color"], shade.inputs["Emission Color"])
        shade.inputs["Emission Strength"].default_value = 1.0
    return mat


def empty(name: str, place: tuple, turn: float = 0.0) -> bpy.types.Object:
    """A named place, its +z turned `turn` radians round y (0: towards the camera)."""
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.1
    x, y, z = place
    ob.location = (x, -z, y)
    ob.rotation_euler = (0.0, 0.0, turn)
    bpy.context.scene.collection.objects.link(ob)
    return ob
