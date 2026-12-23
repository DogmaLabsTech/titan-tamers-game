"""What the nature models share (rocks, cliffs, leaves, ferns, conifers): shapes built point by point, each point
with its own painted colour and its own normal, so a model is soft-shaded with few triangles and no texture.
Used by build_wild_props.py, build_river_props.py and build_town_pieces.py (this folder) and by
scripts/titans/blender/look_props.py. Blender axes: z up, -y towards the game's camera. Colours are linear.
"""

import math
import random

import bpy
from mathutils import Vector, noise

UP = Vector((0.0, 0.0, 1.0))

STONE = (0.155, 0.146, 0.14)
STONE_LIGHT = (0.335, 0.31, 0.275)
STONE_DARK = (0.045, 0.045, 0.06)
MOSS = (0.045, 0.12, 0.012)
MOSS_LIGHT = (0.13, 0.24, 0.026)


def mix(a, b, k: float) -> tuple:
    k = max(0.0, min(1.0, k))
    return tuple(x + (y - x) * k for x, y in zip(a, b))


def times(a, k: float) -> tuple:
    return tuple(x * k for x in a)


def soft(low: float, high: float, x: float) -> float:
    """0 at `low`, 1 at `high`, eased."""
    t = max(0.0, min(1.0, (x - low) / (high - low)))
    return t * t * (3.0 - 2.0 * t)


class Shape:
    """Points, faces, colours and normals, collected into one mesh by finish()."""

    def __init__(self) -> None:
        self.points: list = []
        self.faces: list = []
        self.colours: list = []
        self.normals: list = []

    def add(self, points: list, faces: list, colours: list, normals: list) -> None:
        first = len(self.points)
        self.points += [Vector(p) for p in points]
        self.colours += [tuple(c[:3]) for c in colours]
        self.normals += [Vector(n).normalized() for n in normals]
        self.faces += [tuple(first + i for i in f) for f in faces]

    def add_back(self, points: list, faces: list, colours: list, normals: list) -> None:
        """The same part from both sides (a thin leaf); the back a hair behind, so the two never flicker."""
        self.add(points, faces, colours, normals)
        behind = [Vector(p) - _face_way(points, faces) * 0.003 for p in points]
        self.add(behind, [tuple(reversed(f)) for f in faces], colours, normals)

    def finish(self, name: str, material: bpy.types.Material) -> bpy.types.Object:
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.points], [], self.faces)
        me.materials.append(material)
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        values = []
        for loop in me.loops:
            values += [*self.colours[loop.vertex_index], 1.0]
        attr.data.foreach_set("color", values)
        me.color_attributes.active_color = attr
        for poly in me.polygons:
            poly.use_smooth = True
        # A plain map from above, for the tools that want one (the export leaves it out).
        uv = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            p = self.points[loop.vertex_index]
            uv.data[loop.index].uv = (p.x * 0.2 + 0.5, (p.y + p.z * 0.7) * 0.2 + 0.5)
        me.normals_split_custom_set_from_vertices([tuple(n) for n in self.normals])
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        bpy.context.view_layer.objects.active = ob
        return ob


def _face_way(points: list, faces: list) -> Vector:
    out = Vector()
    for f in faces:
        a, b, c = (Vector(points[i]) for i in f[:3])
        out += (b - a).cross(c - a)
    return out.normalized() if out.length > 0.0 else UP


def smooth_normals(points: list, faces: list) -> list:
    out = [Vector() for _ in points]
    for f in faces:
        for k in range(1, len(f) - 1):
            a, b, c = Vector(points[f[0]]), Vector(points[f[k]]), Vector(points[f[k + 1]])
            way = (b - a).cross(c - a)
            for i in (f[0], f[k], f[k + 1]):
                out[i] += way
    return [n.normalized() if n.length > 0.0 else UP.copy() for n in out]


def bulge(points: list, faces: list, normals: list) -> list:
    """How far each point stands out from its neighbours, about -1 (a crease) to 1 (an edge or a tip)."""
    near: list = [set() for _ in points]
    for f in faces:
        for k, i in enumerate(f):
            near[i].add(f[k - 1])
            near[i].add(f[(k + 1) % len(f)])
    out = []
    for i, p in enumerate(points):
        lean = 0.0
        for j in near[i]:
            way = Vector(points[j]) - Vector(p)
            if way.length > 1e-6:
                lean -= way.normalized().dot(normals[i])
        out.append(max(-1.0, min(1.0, lean / max(len(near[i]), 1) * 2.4)))
    return out


def _round_box(cells: int) -> tuple:
    """A ball made of a cube's six faces, `cells` squares a side: even squares, no pinched poles."""
    index: dict = {}
    points: list = []
    faces: list = []

    def at(p: tuple) -> int:
        key = tuple(round(c, 4) for c in p)
        if key not in index:
            index[key] = len(points)
            # Even spacing over the ball.
            points.append(Vector([math.tan(c * math.pi / 4.0) for c in p]).normalized())
        return index[key]

    for axis in range(3):
        for side in (-1.0, 1.0):
            for i in range(cells):
                for j in range(cells):
                    corners = []
                    for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = [0.0, 0.0, 0.0]
                        p[axis] = side
                        p[(axis + 1) % 3] = -1.0 + 2.0 * (i + di) / cells
                        p[(axis + 2) % 3] = -1.0 + 2.0 * (j + dj) / cells
                        corners.append(at(tuple(p)))
                    faces.append(tuple(corners) if side > 0 else tuple(reversed(corners)))
    return points, faces


def stone(shape: Shape, seed: int, centre: tuple, half: tuple, cells: int, moss: float = 0.5, turn: float = 0.0,
          cuts: int = 9, sink: float = 0.32, tones: tuple = (STONE_DARK, STONE, STONE_LIGHT), wet: float = 0.0) -> None:
    """A boulder: a ball cut by a few flat planes and softened, so it has broad worn faces with rounded edges, its
    foot flat on the ground. `half` metres (x, y, z) about its middle; `moss` 0 to 1 is how much of its top the moss
    takes; `wet` darkens the foot this many metres up."""
    rng = random.Random(seed)
    points, faces = _round_box(cells)
    planes = []
    for k in range(cuts):
        a = 2.0 * math.pi * (k + rng.uniform(-0.3, 0.3)) / cuts
        rise = rng.uniform(-0.15, 0.75)
        planes.append((Vector((math.cos(a) * math.cos(rise), math.sin(a) * math.cos(rise), math.sin(rise))), rng.uniform(0.66, 0.86)))
    planes.append((Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.3, 0.1), 1.0)).normalized(), rng.uniform(0.6, 0.74)))
    offset = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))
    shaped, facing = [], []
    for p in points:
        u = p * (1.0 + noise.noise(p * 1.4 + offset) * 0.16)
        lie_on = Vector()
        for way, reach in planes:
            over = u.dot(way) - reach
            if over > 0.0:
                u = u - way * over * 0.94
                lie_on += way * min(over, 0.12)
        facing.append(lie_on.normalized() if lie_on.length > 0.0 else None)
        u = u * (1.0 + noise.noise(p * 3.7 + offset) * 0.035)
        u.z = max(u.z, -sink)
        shaped.append(u)
    # The planes' corners reach less than the ball did: back to the size asked for.
    grow = [max(abs(u[i]) for u in shaped) for i in range(3)]
    top = max(u.z for u in shaped)
    cos, sin = math.cos(turn), math.sin(turn)
    placed = []
    for u in shaped:
        x, y = u.x / grow[0] * half[0], u.y / grow[1] * half[1]
        z = (u.z + sink) / (top + sink) * half[2] * 2.0
        placed.append(Vector((centre[0] + x * cos - y * sin, centre[1] + x * sin + y * cos, centre[2] + z)))
    # Its flat foot is never seen.
    base = centre[2] + 1e-3
    faces = [f for f in faces if any(placed[i].z > base for i in f)]
    normals = smooth_normals(placed, faces)
    edge = bulge(placed, faces, normals)
    # A cut face is lit as the flat face it is; only its worn edges are rounded.
    for i, way in enumerate(facing):
        if way is not None:
            flat = Vector((way.x / half[0], way.y / half[1], way.z / half[2])).normalized()
            flat = Vector((flat.x * cos - flat.y * sin, flat.x * sin + flat.y * cos, flat.z))
            normals[i] = (normals[i] * 0.22 + flat * 0.78).normalized()
    tall = half[2] * 2.0
    size = max(half)
    dark, middle, light = tones
    colours = []
    for p, n, e in zip(placed, normals, edge):
        up = (p.z - centre[2]) / tall
        blotch = noise.noise(p * (2.1 / size) + offset) * 0.5 + noise.noise(p * (6.3 / size) + offset) * 0.3
        c = mix(middle, light, 0.2 + 0.5 * n.z + 0.6 * blotch + 1.3 * max(e - 0.08, 0.0))
        c = mix(c, dark, 0.8 * (1.0 - soft(0.0, 0.55, up)) + 1.2 * max(-e, 0.0) + 0.25 * max(-blotch, 0.0))
        # Moss lies where the stone faces the sky, in patches with broken edges.
        lie = soft(1.02 - moss * 0.75, 1.2 - moss * 0.75, n.z * 0.7 + 0.45 + blotch * 0.75)
        c = mix(c, mix(MOSS, MOSS_LIGHT, 0.45 + blotch + 0.7 * max(e, 0.0)), lie * soft(0.35, 0.7, up))
        if wet > 0.0:
            c = times(c, 0.5 + 0.5 * soft(0.0, wet, p.z - centre[2]))
        colours.append(c)
    shape.add(placed, faces, colours, normals)


def leaf(shape: Shape, root: tuple, way: float, long: float, wide: float, rise: float, droop: float, low: tuple,
         high: tuple, steps: int = 2, both: bool = False, widest: float = 0.45, jag: float = 0.0) -> None:
    """A leaf or blade from `root`, going out towards the angle `way` and up: `long` along the ground, `rise` metres
    up at its highest, its tip `droop` metres lower again; `jag` cuts the edge in steps like a fern's. Lit as part of
    the ground's soft surface (its normals lean to the sky)."""
    out = Vector((math.cos(way), math.sin(way), 0.0))
    side = Vector((-out.y, out.x, 0.0))
    points, colours, normals, faces = [], [], [], []
    for k in range(steps + 1):
        t = k / steps
        p = Vector(root) + out * long * t + UP * (rise * math.sin(min(t * 1.25, 1.0) * math.pi / 2.0) - droop * t * t)
        w = wide * 0.5 * (math.sin(math.pi * min(max((t * 0.92 + 0.08) ** (math.log(0.5) / math.log(widest)), 0.0), 1.0)) ** 0.8)
        c = mix(low, high, t)
        n = (UP * 0.9 + out * 0.35)
        if k == steps:
            points.append(p)
            colours.append(c)
            normals.append(n)
            i = len(points) - 1
            faces.append((i - 2, i - 1, i))
            break
        if jag and k:
            w *= 1.0 + (jag if k % 2 else -jag)
        for s in (-1.0, 1.0):
            points.append(p - side * w * s)
            colours.append(times(c, 1.0 + 0.1 * s))
            normals.append(n - side * s * 0.45)
        if k:
            i = len(points) - 4
            faces.append((i, i + 1, i + 3, i + 2))
    # Face up.
    if _face_way(points, faces).dot(UP * 0.8 - out * 0.6) < 0.0:
        faces = [tuple(reversed(f)) for f in faces]
    if both:
        shape.add_back(points, faces, colours, normals)
    else:
        shape.add(points, faces, colours, normals)


def stem(shape: Shape, foot: tuple, head: tuple, radius: float, colour: tuple, sides: int = 3) -> None:
    a, b = Vector(foot), Vector(head)
    points, normals, faces = [], [], []
    for p in (a, b):
        for i in range(sides):
            t = 2.0 * math.pi * i / sides
            d = Vector((math.cos(t), math.sin(t), 0.0))
            points.append(p + d * radius)
            normals.append(d + UP * 0.7)
    for i in range(sides):
        j = (i + 1) % sides
        faces.append((i, j, sides + j, sides + i))
    shape.add(points, faces, [times(colour, 0.6)] * sides + [colour] * sides, normals)


def bloom(shape: Shape, at: tuple, reach: float, petals: int, colour: tuple, heart: tuple, turn: float, cup: float = 0.25,
          tilt: tuple = (0.0, -0.35)) -> None:
    """An open flower at `at`: round petals `reach` metres long in a shallow cup, a domed heart, tipped towards the
    camera by `tilt` (x, y)."""
    face = Vector((tilt[0], tilt[1], 1.0)).normalized()
    u = Vector((1.0, 0.0, -face.x / max(face.z, 0.1))).normalized()
    v = face.cross(u)
    middle = Vector(at)
    points, colours, normals, faces = [], [], [], []
    for k in range(petals):
        a = turn + 2.0 * math.pi * k / petals
        d = u * math.cos(a) + v * math.sin(a)
        s = face.cross(d)
        w = math.pi / petals * 0.92
        first = len(points)
        points += [middle + d * reach * 0.12, middle + d * reach * 0.62 - s * reach * w * 0.62 + face * reach * cup * 0.55,
                   middle + d * reach + face * reach * cup, middle + d * reach * 0.62 + s * reach * w * 0.62 + face * reach * cup * 0.55]
        colours += [times(colour, 0.6), times(colour, 0.9), colour, times(colour, 1.0)]
        normals += [face, face * 0.8 - s * 0.3, face * 0.8 + d * 0.2, face * 0.8 + s * 0.3]
        faces += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
    first = len(points)
    rim = 5
    for k in range(rim):
        a = 2.0 * math.pi * k / rim
        d = u * math.cos(a) + v * math.sin(a)
        points.append(middle + d * reach * 0.27 + face * reach * 0.16)
        colours.append(times(heart, 0.75))
        normals.append(d * 0.6 + face)
    points.append(middle + face * reach * 0.36)
    colours.append(heart)
    normals.append(face)
    for k in range(rim):
        faces.append((first + k, first + (k + 1) % rim, first + rim))
    shape.add(points, faces, colours, normals)


def conifer(shape: Shape, rng: random.Random, foot: tuple, tall: float, reach: float, tiers: int, tips: int, dark: tuple,
            light: tuple, start: float = 0.12) -> None:
    """A fir: skirts of drooping branches, each darker where the one above shades it and light at its tips."""
    foot = Vector(foot)
    for t in range(tiers):
        share = t / tiers
        base = foot.z + tall * (start + (1.0 - start) * share * 0.92)
        high = min(base + tall * (1.0 - start) * (1.55 / tiers), foot.z + tall)
        if t == tiers - 1:
            high = foot.z + tall
        r = reach * (1.0 - share) ** 0.85 * rng.uniform(0.92, 1.08)
        turn = rng.uniform(0.0, math.pi)
        points, colours, normals, faces = [], [], [], []
        for i in range(tips * 2):
            a = turn + math.pi * i / tips
            tip = i % 2 == 0
            rr = r * (rng.uniform(0.92, 1.1) if tip else 0.7)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            points.append(Vector((foot.x, foot.y, base)) + d * rr + UP * (-0.1 * r if tip else 0.1 * r))
            colours.append(mix(dark, light, 0.85 if tip else 0.25))
            normals.append(d * 0.9 + UP * 0.55)
        points.append(Vector((foot.x, foot.y, high)))
        colours.append(mix(dark, light, 0.12 if t < tiers - 1 else 0.7))
        normals.append(UP)
        peak = len(points) - 1
        for i in range(tips * 2):
            faces.append((i, (i + 1) % (tips * 2), peak))
        shape.add(points, faces, colours, normals)
