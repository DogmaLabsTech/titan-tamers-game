"""Titans made of parts: shapes put together from balls, rods, rings and boxes, each part a closed skin that rides its bones, all of
them on one net with one set of pictures. For titans of iron, shell, bone or plates (Chugbug, Boilhorn), and for soft ones whose
part bends (`Part(bend=...)`).

A Shape is a list of simple solids run together (`add`) or taken away (`cut`), each named for what it is made of. A Part is a Shape
on a bone. `build` makes the skins and lays the net, `Paint` works out the colour, the light of its own, the gloss and the relief of
every pixel from which solid lies nearest there, `bake` hands them to titan_kit's bakes. Shapes are laid out in units of their own and `scale`
brings them to metres, so a titan can be drawn large and made small. The recipe is docs/titan-bar.md.
"""

import math

import bpy
import numpy as np
from mathutils import Quaternion, Vector

import field_kit as f
import titan_kit as k

PIECE = "Piece"  # per point of the skin: which part it belongs to


# ---- small helpers ---------------------------------------------------------------------------
def linear(colour) -> np.ndarray:
    """A colour as a painter writes it ("#b3161c"), in the linear numbers the pictures are worked out in."""
    if not isinstance(colour, str):
        return np.array(colour, float)
    c = np.array([int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def step(lo: float, hi: float, x) -> np.ndarray:
    """k.smoothstep on whole arrays."""
    t = np.clip((np.asarray(x, dtype=float) - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def over(c: np.ndarray, colour, much) -> np.ndarray:
    """`colour` laid over `c`, `much` of it at each point."""
    return c + (np.asarray(colour) - c) * np.clip(much, 0.0, 1.0)[:, None]


def turned(x: float = 0.0, y: float = 0.0, z: float = 0.0) -> np.ndarray:
    """A turn about x, then y, then z (degrees)."""
    a, b, c = (math.radians(v) for v in (x, y, z))
    rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
    ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return rz @ ry @ rx


def curve(points: list, n: int = 16) -> np.ndarray:
    """A smooth line through the points (Catmull-Rom); they may carry more numbers than three, such as a radius."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    each, out = max(2, n // (len(p) - 3)), []
    for i in range(len(p) - 3):
        a, b, c, d = p[i:i + 4]
        last = i == len(p) - 4
        for t in np.linspace(0, 1, each + last, endpoint=last):
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(out)


class Noise:
    """Soft noise in space, 0 to 1, from a small block of random numbers that repeats."""

    def __init__(self, seed: int, n: int = 32):
        self.n, self.v = n, np.random.default_rng(seed).random((n, n, n))

    def __call__(self, p: np.ndarray, size: float, rounds: int = 2) -> np.ndarray:
        out, much = np.zeros(len(p)), 0.0
        for r in range(rounds):
            q = p / size * 2 ** r + 7.3 * r
            i = np.floor(q).astype(int)
            t = q - i
            t = t * t * (3 - 2 * t)
            i %= self.n
            j = (i + 1) % self.n
            total = 0.0
            for a in (0, 1):
                for b in (0, 1):
                    for c in (0, 1):
                        w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2])
                        total = total + w * self.v[(j if a else i)[:, 0], (j if b else i)[:, 1], (j if c else i)[:, 2]]
            out += total * 0.5 ** r
            much += 0.5 ** r
        return out / much


NOISE = Noise(5)


def cells(p: np.ndarray, size: float, seed: int = 0) -> tuple:
    """Space cut into cells about `size` across: (how far to the nearest cell's heart, how far the next one is beyond that: 0 on a border,
    a number of its own for each cell, 0 to 1); the lengths are shares of `size`."""
    n = 24
    v = np.random.default_rng(seed).random((n, n, n, 4))
    q = p / size
    base = np.floor(q).astype(int)
    near, after, own = np.full(len(p), 9.0), np.full(len(p), 9.0), np.zeros(len(p))
    for off in np.ndindex(3, 3, 3):
        i = base + np.array(off) - 1
        heart = v[tuple((i % n).T)]
        d = np.linalg.norm(i + heart[:, :3] - q, axis=1)
        first = d < near
        after = np.where(first, near, np.minimum(after, d))
        own = np.where(first, heart[:, 3], own)
        near = np.where(first, d, near)
    return near, after - near, own


# ---- solids: (how far it is, its low corner, its high corner) ----------------------------------
def ball(at, half, turn: np.ndarray | None = None) -> tuple:
    """A ball, or an egg with three half widths."""
    at, r = np.array(at, float), np.broadcast_to(np.array(half, float), (3,)).copy()
    m = np.eye(3) if turn is None else turn

    def far(p: np.ndarray) -> np.ndarray:
        q = (p - at) @ m
        a, b = np.linalg.norm(q / r, axis=1), np.linalg.norm(q / (r * r), axis=1)
        return a * (a - 1.0) / np.maximum(b, 1e-6)
    out = np.sqrt(((m * r) ** 2).sum(axis=1))
    return far, at - out, at + out


def rod(a, b, ra: float, rb: float) -> tuple:
    """A round rod between two points, its radius going from `ra` to `rb`."""
    a, b = np.array(a, float), np.array(b, float)
    ab, m = b - a, max(ra, rb)
    long = max(1e-9, ab @ ab)

    def far(p: np.ndarray) -> np.ndarray:
        t = np.clip((p - a) @ ab / long, 0.0, 1.0)
        return np.linalg.norm(p - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)
    return far, np.minimum(a, b) - m, np.maximum(a, b) + m


def box(at, half, turn: np.ndarray | None = None, round_: float = 0.02) -> tuple:
    at, h = np.array(at, float), np.array(half, float)
    m = np.eye(3) if turn is None else turn

    def far(p: np.ndarray) -> np.ndarray:
        q = np.abs((p - at) @ m) - h + round_
        return np.linalg.norm(np.maximum(q, 0.0), axis=1) + np.minimum(q.max(axis=1), 0.0) - round_
    out = np.abs(m) @ h
    return far, at - out, at + out


def drum(at, axis, r: float, half: float, round_: float = 0.02) -> tuple:
    """A drum: a flat-ended cylinder, `half` its length either way along `axis`."""
    at, ax = np.array(at, float), np.array(axis, float) / np.linalg.norm(axis)

    def far(p: np.ndarray) -> np.ndarray:
        q = p - at
        z = q @ ax
        a, b = np.linalg.norm(q - z[:, None] * ax, axis=1) - r + round_, np.abs(z) - half + round_
        return np.minimum(np.maximum(a, b), 0.0) + np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) - round_
    out = np.abs(ax) * half + np.sqrt(np.maximum(0.0, 1 - ax * ax)) * r
    return far, at - out, at + out


def ring(at, axis, r: float, thick: float) -> tuple:
    at, ax = np.array(at, float), np.array(axis, float) / np.linalg.norm(axis)

    def far(p: np.ndarray) -> np.ndarray:
        q = p - at
        z = q @ ax
        return np.hypot(np.linalg.norm(q - z[:, None] * ax, axis=1) - r, z) - thick
    out = np.sqrt(np.maximum(0.0, 1 - ax * ax)) * r + thick
    return far, at - out, at + out


def blade(base, tip, wide, half: float, thin: float, belly: float = 0.35) -> tuple:
    """A leaf or a plate with a point: from `base` to `tip`, `half` its half width along `wide` and `thin` its half thickness where it is widest
    (`belly` of the way up)."""
    a, b, w = np.array(base, float), np.array(tip, float), np.array(wide, float)
    up = b - a
    long = np.linalg.norm(up)
    up /= long
    w = w - up * (w @ up)
    w /= np.linalg.norm(w)
    n = np.cross(up, w)

    def far(p: np.ndarray) -> np.ndarray:
        q = p - a
        z = q @ up
        t = np.clip(z / long, 0.0, 1.0)
        s = np.where(t < belly, 0.72 + 0.28 * np.sin(0.5 * np.pi * t / belly), np.cos(0.5 * np.pi * (t - belly) / (1.0 - belly)) ** 0.85)
        s = np.maximum(s, 0.03)
        r = np.stack([q @ w / (half * s), q @ n / (thin * s)], 1)
        g = np.stack([r[:, 0] / (half * s), r[:, 1] / (thin * s)], 1)
        d = np.linalg.norm(r, axis=1)
        side = d * (d - 1.0) / np.maximum(np.linalg.norm(g, axis=1), 1e-6)
        return np.hypot(np.maximum(side, 0.0), np.maximum(np.abs(z - long * 0.5) - long * 0.5, 0.0)) + np.minimum(side, 0.0)
    lo, hi = np.minimum(a, b) - half, np.maximum(a, b) + half
    return far, lo, hi


def mirrored(solid: tuple) -> tuple:
    far, lo, hi = solid
    flip = np.array([-1.0, 1.0, 1.0])
    return (lambda p: far(p * flip)), np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])


class Shape:
    """Solids run together, in the order they are named."""

    def __init__(self):
        self.solids: list = []  # (far, lo, hi, what it is made of, how softly it runs into the rest, is it taken away)

    def add(self, solid: tuple, of: str, soft: float = 0.03, both: bool = False, cut: bool = False) -> "Shape":
        for one in [solid, mirrored(solid)] if both else [solid]:
            self.solids.append((*one, of, max(soft, 1e-4), cut))
        return self

    def cut(self, solid: tuple, of: str, soft: float = 0.01, both: bool = False) -> "Shape":
        return self.add(solid, of, soft, both, True)

    def rope(self, points: list, of: str, soft: float = 0.02, both: bool = False, n: int = 14) -> "Shape":
        """A bent rope through (x, y, z, radius) points."""
        q = curve(points, n)
        for a, b in zip(q, q[1:]):
            self.add(rod(a[:3], b[:3], a[3], b[3]), of, soft, both)
        return self

    def field(self, p: np.ndarray) -> np.ndarray:
        d = np.full(len(p), 0.4)
        for far, lo, hi, _, soft, cut in self.solids:
            near = np.nonzero(((p > lo - soft - 0.05) & (p < hi + soft + 0.05)).all(axis=1))[0]
            if len(near):
                one, was = far(p[near]), d[near]
                d[near] = -f.melt(-was, one, soft) if cut else f.melt(was, one, soft)
        return d

    def nearest(self, p: np.ndarray) -> tuple:
        """(which solid's own surface lies nearest, how much further the nearest one of another stuff lies, and the next one of any)."""
        off = np.full((len(p), len(self.solids)), 0.3)
        for i, (far, lo, hi, *_) in enumerate(self.solids):
            near = np.nonzero(((p > lo - 0.06) & (p < hi + 0.06)).all(axis=1))[0]
            if len(near):
                off[near, i] = np.abs(far(p[near]))
        first = off.argmin(axis=1)
        names = np.array([s[3] for s in self.solids])
        other = np.where(names[None, :] == names[first][:, None], 9.0, off).min(axis=1)
        two = np.partition(off, 1, axis=1) if off.shape[1] > 1 else np.hstack([off, off + 9.0])
        return first, other - off.min(axis=1), two[:, 1] - two[:, 0]

    def box(self) -> tuple:
        lo = np.min([s[1] for s in self.solids if not s[5]], axis=0)
        hi = np.max([s[2] for s in self.solids if not s[5]], axis=0)
        return lo - 0.03, hi + 0.03


class Part:
    """A shape on a bone. `tris`: how many triangles its skin may have; `cell`: how fine it is made first; `bend(points) -> {bone: weights}`
    for a soft part that goes with several bones; `paint(spot)` lays more on it (see Paint); `flat`: nothing of it under the ground."""

    def __init__(self, name: str, bone: str, label: str, group: str, tris: int, shape: Shape, cell: float = 0.014, bend=None, paint=None, flat: bool = False):
        self.name, self.bone, self.label, self.group, self.tris, self.shape, self.cell = name, bone, label, group, tris, shape, cell
        self.bend, self.paint, self.flat = bend, paint, flat


def along(joints: list, names: list, soft: float = 0.12):
    """`bend` of a part that goes with a chain of bones: bone `names[i]` lies between `joints[i]` and `joints[i + 1]`, and each runs over into the next
    within `soft` either way."""
    q = np.array(joints, float)
    step_, long = q[1:] - q[:-1], np.linalg.norm(q[1:] - q[:-1], axis=1)
    start = np.concatenate([[0.0], np.cumsum(long)])

    def weights(p: np.ndarray) -> dict:
        best, at = np.full(len(p), 9e9), np.zeros(len(p))
        for i in range(len(step_)):
            t = np.clip((p - q[i]) @ step_[i] / long[i] ** 2, 0.0, 1.0)
            d = np.linalg.norm(p - q[i] - t[:, None] * step_[i], axis=1)
            at, best = np.where(d < best, start[i] + t * long[i], at), np.minimum(best, d)
        gone = [np.ones(len(p))] + [step(start[i] - soft, start[i] + soft, at) for i in range(1, len(names))] + [np.zeros(len(p))]
        return {name: gone[i] - gone[i + 1] for i, name in enumerate(names)}
    return weights


def near(bones: dict, soft: float):
    """`bend` of a soft body with its legs in one skin: `bones` {name: (one end, other end, how thick it is there)}; each point goes with the bones whose
    flesh it lies in or next to, `soft` how far one runs over into another."""
    def weights(p: np.ndarray) -> dict:
        off = []
        for a, b, thick in bones.values():
            a, b = np.array(a, float), np.array(b, float)
            t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0.0, 1.0)
            off.append(np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - thick)
        off = np.array(off)
        w = np.exp(-(off - off.min(axis=0)) / soft)
        w[w < 0.02] = 0.0
        w /= w.sum(axis=0)
        return dict(zip(bones, w))
    return weights


# ---- skins -----------------------------------------------------------------------------------
def skin(i: int, one: Part, scale: float) -> bpy.types.Object:
    def field(p: np.ndarray) -> np.ndarray:
        return one.shape.field(p / scale) * scale
    lo, hi = one.shape.box()
    ob = f.skin_of(one.name, field, tuple(lo * scale), tuple(hi * scale), one.cell * scale, settle=2, close=True)
    k.decimate(ob, one.tris)
    p = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", p)
    p = f.towards(field, p.reshape(-1, 3), 2)
    if one.flat:
        p[:, 2] = np.maximum(p[:, 2], 0.0)
    ob.data.vertices.foreach_set("co", p.ravel())
    ob.data.update()
    f.true_normals(ob.data, field)
    at = ob.data.color_attributes.new(PIECE, "FLOAT_COLOR", "POINT")
    at.data.foreach_set("color", np.tile(np.array([i, 0, 0, 1], np.float32), len(ob.data.vertices)))
    k._set_part_attr(ob.data, [k.part_id(one.label, "soft", one.group)] * len(ob.data.vertices))
    if one.bend is None:
        ob.vertex_groups.new(name=one.bone).add(list(range(len(p))), 1.0, "REPLACE")
    else:
        for bone, weight in one.bend(p / scale).items():
            group = ob.vertex_groups.new(name=bone)
            for j in np.nonzero(weight > 0.004)[0]:
                group.add([int(j)], float(weight[j]), "REPLACE")
    return ob


def build(name: str, parts: list, scale: float, angle: float = 62.0) -> tuple:
    """(the whole skin on one net, {part name: a copy of its own skin, to lay an eye on})."""
    skins = [skin(i, one, scale) for i, one in enumerate(parts)]
    own = {}
    for one, ob in zip(parts, skins):
        copy = ob.copy()
        copy.data = ob.data.copy()
        own[one.name] = copy
    body = skins[0]
    k.join_all(body, skins[1:])
    body.data.name = body.name = name
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob is body)
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0025, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    body.data.uv_layers.active.name = "UVMap"
    k.uv_unwrap = lambda ob: None  # its net is laid
    uv = np.empty(len(body.data.loops) * 2)
    body.data.uv_layers.active.data.foreach_get("uv", uv)
    twice = f.lies_double(body.data, uv.reshape(-1, 2))
    print(f"the skin's net lies double on {twice:.3%}")
    if twice > 0.003:
        raise RuntimeError(f"{twice:.2%} of the skin's net lies on another part of it")
    return body, own


def on(own: bpy.types.Object):
    """What titan_kit lays an eye on, for a part that is not in the scene (build's second answer)."""
    from mathutils.bvhtree import BVHTree
    me = own.data
    return BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])


# ---- paint -----------------------------------------------------------------------------------
class Stuff:
    """What a solid is made of: its colour, lit from above, turned from the light; how it takes the light (`rough`; `soft` 1: fluff);
    `glow`: light of its own; `worn`: how much the colour drifts."""

    def __init__(self, colour, top=None, under=None, rough: float = 0.5, soft: float = 0.0, glow=None, worn: float = 0.18):
        self.colour = linear(colour)
        self.top = linear(top) if top is not None else self.colour * 1.5
        self.under = linear(under) if under is not None else self.colour * 0.55
        self.rough, self.soft, self.glow, self.worn = rough, soft, None if glow is None else linear(glow), worn


class Spot:
    """The pixels of one part while it is painted: where they lie (`p`, in the shape's own units), the way out (`n`), which solid and which
    stuff (`of`) is nearest, and what is painted so far."""

    def __init__(self, p, n, solid, of, gap, near_other=None):
        self.p, self.n, self.solid, self.of, self.gap, self.near_other = p, n, solid, of, gap, near_other
        self.colour, self.glow = np.zeros((len(p), 3)), np.zeros((len(p), 3))
        self.rough, self.soft, self.height = np.full(len(p), 0.5), np.zeros(len(p)), np.zeros(len(p))

    def lay(self, colour, much, rough: float | None = None, glow=None) -> None:
        much = np.clip(np.asarray(much, float), 0.0, 1.0)
        self.colour = over(self.colour, linear(colour), much)
        self.glow = over(self.glow, 0.0 * self.glow if glow is None else linear(glow), much)
        if rough is not None:
            self.rough += (rough - self.rough) * much


def flames(spot: Spot, on, bright: float = 1.0) -> None:
    """Fire on part of a spot: white-gold at its heart, red where it is thin."""
    n = NOISE(spot.p * np.array([1.0, 1.0, 0.6]), 0.16, 2)
    hot = step(0.35, 0.70, n)[:, None]
    c = linear("#e83a04") * (1 - hot) + linear("#ffc23a") * hot
    m = np.asarray(on, float)[:, None]
    spot.colour = spot.colour * (1 - m) + c * m
    spot.glow = spot.glow * (1 - m) + c * m * 0.75 * bright


class Paint:
    """Colour, light, gloss and relief for every pixel of the net."""

    def __init__(self, body, parts: list, stuffs: dict, scale: float, size: int, seam: float = 0.010, seam_dark: float = 0.8):
        at, way = f.where(body, size)
        which = self._read(body, size)
        used = np.linalg.norm(way, axis=1) > 0.5
        n = size * size
        self.size, self.used = size, used
        self.colour, self.glow = np.zeros((n, 3)), np.zeros((n, 3))
        self.rough, self.soft, self.height = np.full(n, 0.5), np.zeros(n), np.zeros(n)
        for i, one in enumerate(parts):
            px = np.nonzero(used & (which == i))[0]
            if not len(px):
                continue
            p, out = at[px] / scale, way[px]
            solid, gap, next_ = one.shape.nearest(p)
            of = np.array([s[3] for s in one.shape.solids])[solid]
            spot = Spot(p, out, solid, of, gap, next_)
            drift, fine = NOISE(p, 0.30), NOISE(p, 0.06)
            for name in np.unique(of):
                on_, s = of == name, stuffs[name]
                c = np.tile(s.colour, (int(on_.sum()), 1))
                c = over(c, s.top, step(0.05, 0.95, out[on_, 2]) * (0.55 + 0.6 * drift[on_]))
                c = over(c, s.under, step(0.05, -0.80, out[on_, 2]) * 0.9)
                spot.colour[on_] = c * (1.0 + s.worn * (2.0 * (0.6 * drift[on_] + 0.4 * fine[on_]) - 1.0))[:, None]
                spot.rough[on_], spot.soft[on_] = s.rough, s.soft
                if s.glow is not None:
                    spot.glow[on_] = s.glow
            line = seam_dark * step(seam, seam * 0.25, gap)  # a fine dark line where one stuff meets another
            spot.colour *= (1.0 - line)[:, None]
            spot.glow *= (1.0 - line)[:, None]
            if one.paint is not None:
                one.paint(spot)
            self.colour[px], self.glow[px] = spot.colour, spot.glow
            self.rough[px], self.soft[px], self.height[px] = spot.rough, spot.soft, spot.height * scale

    @staticmethod
    def _read(ob, size: int) -> np.ndarray:
        """Which part lies under every pixel of the net."""
        img = bpy.data.images.new("Read", size, size, alpha=False, float_buffer=True, is_data=True)
        mat = bpy.data.materials.new("Read")
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        nodes.clear()
        light, end, from_ = (nodes.new(x) for x in ("ShaderNodeEmission", "ShaderNodeOutputMaterial", "ShaderNodeAttribute"))
        from_.attribute_name = PIECE
        links.new(from_.outputs["Color"], light.inputs["Color"])
        links.new(light.outputs[0], end.inputs["Surface"])
        k._bake(ob, mat, img, "EMIT", 1)
        px = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        bpy.data.materials.remove(mat)
        return np.round(px[::4]).astype(int)

    def shade(self):
        """What titan_kit's bakes call: it reads the four pictures."""
        size = self.size
        look = {"colour": f.picture("PaintColour", self.colour, size), "glow": f.picture("PaintGlow", self.glow, size),
                "height": f.picture("PaintHeight", self.height * 20 + 0.5, size), "skin": f.picture("PaintSkin", np.stack([0.5 + 0.5 * self.soft, self.rough, 0 * self.rough], 1), size)}

        def shade_(sh: k.Shader) -> None:
            def read(name: str):
                tex = sh.node("ShaderNodeTexImage", image=look[name], interpolation="Linear")
                sh.link(sh.node("ShaderNodeTexCoord").outputs["UV"], tex.inputs["Vector"])
                return tex.outputs["Color"]
            sh.colour = read("colour")
            sh.add_height(sh.node_out_bw(read("height")), 1 / 20)
            split = sh.node("ShaderNodeSeparateColor")
            sh.link(read("skin"), split.inputs[0])
            sh.nature, sh.roughness = split.outputs[0], split.outputs[1]
            if hasattr(sh, "glow"):  # only the last bake paints light of its own (k.bake_glow)
                sh.glow = read("glow")
        return shade_


def bake(body, titan_id: str, paint: Paint, a, ao: float = 0.5, top: float = 0.06, rich: float = 0.5, glow: float = 1.2) -> None:
    shade = paint.shade()
    k.paint_fields(body, lambda co, n: (0, 0, 0), lambda co, n: (0, 0, 0))
    k.bake_body(body, titan_id, shade, a.blend_dir, a.texture_size, roughness=0.5, ao=ao, top=top, rich=rich, keep_paint=True)
    k.bake_glow(body, titan_id, shade, a.blend_dir, a.texture_size, strength=glow)
    body.data.color_attributes.remove(body.data.color_attributes[PIECE])


# ---- walking on many legs --------------------------------------------------------------------
def walk_on(rig, name: str, frames: int, legs: dict, body_pose, stride: float, lift: float, down: float = 0.60, tip: float = 16.0, heel: float = 1.0) -> None:
    """Keys a walk on the spot from where the feet go: `legs` {(upper, lower, foot): when in the round it sets off, 0 to 1}; each foot stands
    `down` of the round, sliding back `stride` metres under the body, and swings forward through the air for the rest, `lift` metres high, its toes
    dipping `tip` degrees as it leaves. A long foot that stands up on its toes, as a hoofed one, leans: `heel` is the share of the stride its upper end goes.
    `body_pose(t) -> (rot, loc[, scale])` is the body's own part. Every leg bends the way it is built."""
    scene, bones = bpy.context.scene, rig.pose.bones
    k.new_clip(rig, name)
    at = {leg: (bones[leg[1]].bone.tail_local.copy(), bones[leg[2]].bone.matrix_local.to_quaternion()) for leg in legs}
    for frame in range(frames + 1):
        t = (frame % frames) / frames
        scene.frame_set(frame)
        k.pose(rig, *body_pose(t))
        bpy.context.view_layer.update()
        for leg, set_off in legs.items():
            u = (t - set_off) % 1.0
            if u < down:
                y, z, turn = -0.5 + u / down, 0.0, 0.0  # forward is -y: a foot lands ahead and goes back
            else:
                v = (u - down) / (1.0 - down)
                y, z, turn = 0.5 - k.smoothstep(0.0, 1.0, v), math.sin(math.pi * v), tip * math.sin(2 * math.pi * v)
            hock, rest = at[leg]
            long = bones[leg[2]].bone.length
            lean = math.asin(max(-0.9, min(0.9, y * stride * (1.0 - heel) / long)))
            turn += math.degrees(lean)
            z = z * lift - long * (1.0 - math.cos(lean))
            turn = Quaternion(Vector((1, 0, 0)), math.radians(turn)) @ rest
            to, upper = hock + Vector((0, y * stride * heel, z)), bones[leg[0]]
            k._turn(upper, bones[leg[1]].tail - upper.head, to - upper.head)  # swung there whole first, so a nearly straight leg still bends to its own side
            bpy.context.view_layer.update()
            missed = k._reach(upper, bones[leg[1]], bones[leg[2]], to, turn)
            if missed > k.REACH_TOLERANCE:
                raise RuntimeError(f"walk_on: {leg[2]} sits {missed:.3f} m out of its leg's reach in frame {frame}")
        k.key_all(rig, frame)
