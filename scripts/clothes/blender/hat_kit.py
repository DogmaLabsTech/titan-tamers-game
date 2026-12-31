"""The hat maker's kit: every hat of the clothing shop is made of parts, each a smooth surface given by a function, and
painted on that same function, so seams, stitches and stripes sit exactly where the shape has them.

Style: docs/art-style.md (round, soft volumes; painted, not photographic; folds drawn in broad strokes). Blender axes, in the
hero's own space (tamer.glb at rest): x the hero's right, y forward, z up, feet on z = 0, metres.

A part is Part(name, fn, nu, nv, rect, paint): fn(u, v) takes arrays from 0 to 1 and gives points (..., 3). Seen from outside, u runs to
the right and v up (then the faces look outwards). rect is the part's place in the picture (left, bottom, right, top; 0 to 1).
paint(c) gets a Canvas for that place and returns (colour (..., 3) in linear light, height in metres).

Makers of fn: revolve() (crowns and brims: a profile turned round the head), pillow() (visors, flaps, patches: an
outline filled and rounded), tube() (bands, cords, stems: a ring drawn along a curve).

build(name, parts) writes assets/clothes/hats/<name>.glb (one mesh, one material, one colour and one normal picture) and
holds/<name>.json, the hat's `hold`: how far from the head's middle the hat's inside is, each way, so HatFit can tuck the hair under it.
"""

import json
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "../../../assets/clothes/hats"))
TAU = math.tau

# The hero's head (tamer.glb): its middle, and how far the hair stands out from it at the height of a hat's rim (z 1.54):
# front, side, back. The scalp under the hair is about 0.15, so a hat may sit as close as HEAD_R (HatFit tucks the hair).
HEAD_C = np.array([0.0, -0.010, 1.500])
HEAD_R = (0.176, 0.170, 0.178)
HAIR_TOP = 1.652

HOLD_TURNS, HOLD_ROWS = 48, 32  # the `hold` table: steps round the head (from the front to the hero's left), steps from straight down to straight up


# ---------------------------------------------------------------- small maths


SWAP = {}  # another colour of a hat: which hex colours change into which (build_hats.py sets it before it reads the hat's file again)


def srgb(code):
    """A hex colour as linear light."""
    code = SWAP.get(code, code)
    c = np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def to_srgb(c):
    c = np.clip(c, 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def ease(x, lo=0.0, hi=1.0):
    """0 below lo, 1 above hi, soft between (lo may be the higher one)."""
    t = np.clip((np.asarray(x, float) - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bump(x, at, wide):
    """A soft hill of height 1 at `at`, gone `wide` away."""
    t = np.clip(np.abs(np.asarray(x, float) - at) / wide, 0.0, 1.0)
    return (1 - t * t) ** 2


def mix(a, b, t):
    t = np.asarray(t, float)
    if np.ndim(a) and np.shape(a)[-1:] == (3,) or np.ndim(b) and np.shape(b)[-1:] == (3,):
        t = t[..., None]
    return a * (1 - t) + b * t


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def spline(points, t):
    """A smooth curve (centripetal Catmull-Rom) through points (n, d) at t in 0..1, by length along it."""
    p = np.asarray(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    k = np.concatenate([[0], np.cumsum(np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1), 1e-9) ** 0.5)])
    s = np.linspace(k[1], k[-2], 64 * (len(p) - 3) + 1)
    i = np.clip(np.searchsorted(k, s, "right") - 1, 1, len(p) - 3)
    def lin(a, b, ka, kb):
        return (a * (kb - s)[:, None] + b * (s - ka)[:, None]) / (kb - ka)[:, None]
    k0, k1, k2, k3 = k[i - 1], k[i], k[i + 1], k[i + 2]
    a1, a2, a3 = lin(p[i - 1], p[i], k0, k1), lin(p[i], p[i + 1], k1, k2), lin(p[i + 1], p[i + 2], k2, k3)
    b1, b2 = lin(a1, a2, k0, k2), lin(a2, a3, k1, k3)
    c = lin(b1, b2, k1, k2)
    far = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    far /= far[-1]
    t = np.asarray(t, float)
    return np.stack([np.interp(t, far, c[:, d]) for d in range(c.shape[1])], axis=-1)


def on_profile(profile, at):
    """v (0..1) of a revolve() profile where it comes closest to each of the points `at` (r, z)."""
    k = np.array([HEAD_R[1], 1.0])
    return along(np.asarray(profile, float) * k, np.asarray(at, float) * k)


def along(points, at):
    """Where along spline(points) (0..1) it comes closest to each of the points `at`."""
    t = np.linspace(0, 1, 4001)
    c = spline(points, t)
    return [float(t[np.argmin(np.linalg.norm(c - np.asarray(a, float), axis=1))]) for a in at]


def noise(p, size, seed=0):
    """Smooth noise in space, -1 to 1, with patches about `size` metres."""
    q = np.asarray(p, float) / size + 137.13 + seed * 31.7
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * f * (f * (f * 6 - 15) + 10)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = ((i[..., 0] + dx) * 73856093) ^ ((i[..., 1] + dy) * 19349663) ^ ((i[..., 2] + dz) * 83492791) ^ (seed * 2654435)
                h = (h ^ (h >> 13)) * 1274126177 & 0x7FFFFFFF
                h = (h ^ (h >> 16)) & 0xFFFF
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * (h / 32767.5 - 1.0)
    return out


def turned(p, degrees, axis="x", about=(0, 0, 0)):
    """Points turned round an axis through `about` ("x": positive tips the front up)."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    m = {"x": [[1, 0, 0], [0, c, -s], [0, s, c]], "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]], "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]
    return (np.asarray(p) - about) @ np.array(m).T + about


# ---------------------------------------------------------------- makers of shapes


def head_oval(turn, r_front=HEAD_R[0], r_side=HEAD_R[1], r_back=HEAD_R[2]):
    """How far the head's oval is from its middle, for each turn (0 front, a quarter is the side)."""
    c, s = np.cos(turn), np.sin(turn)
    ry = np.where(c >= 0, r_front, r_back)
    return 1.0 / np.sqrt((c / ry) ** 2 + (s / r_side) ** 2)


def revolve(profile, shape=None, tilt=0.0, about=None, oval=True):
    """A profile turned round the head. profile: points (r, z) from the LAST inside point (v = 0) to the top's middle (v = 1), r as a share of
    the head's own oval (1.0 is snug on the head), z in metres over HEAD_C. shape(turn, r, z, v) may return a changed (r, z)
    (r in shares), for folds, brims that dip, pinches. tilt tips the hat (degrees; positive lifts the front).
    u = 0.5 is the front, u = 0 and 1 meet at the back."""
    about = HEAD_C if about is None else about
    metres = np.asarray(profile, float) * (HEAD_R[1], 1.0)

    def fn(u, v):
        turn = (np.asarray(u, float) - 0.5) * TAU
        rz = spline(metres, v)
        r, z = rz[..., 0] / HEAD_R[1], rz[..., 1]
        if shape is not None:
            r, z = shape(turn, r, z, np.asarray(v, float))
        if oval:
            o = head_oval(turn)
            far = o * np.minimum(r, 1.0) + np.maximum(r - 1.0, 0.0) * HEAD_R[1]  # past the head the brim is as wide all round
        else:
            far = r * HEAD_R[1]
        p = np.stack([-far * np.sin(turn), far * np.cos(turn), z], axis=-1) + HEAD_C
        return turned(p, tilt, "x", about) if tilt else p
    return fn


def pillow(outline, place, thick, edge=0.5, back=1.0):
    """An outline filled in and rounded: visors, flaps, patches, leaves. outline(turn) -> (a, b), flat, going round anticlockwise
    seen from outside, seen from its middle (0, 0) every point in sight. place(a, b) -> points of the surface it lies on, a to the right and b up seen from outside.
    thick: metres each way from that surface (a number, or a function of (share from the middle to the edge, a, b)).
    v = 1 is the front's middle, v = 0.5 the edge, v = 0 the back's middle. back: how thick the back is against the front."""

    def flat(u, v):
        turn = np.asarray(u, float) * TAU
        d = np.abs(2 * np.asarray(v, float) - 1)  # 1 at the middles, 0 at the edge
        share = 1 - d
        oa, ob = outline(turn)
        # Rings bunch up at the edge, where it rounds over.
        s = np.sin(np.clip(share, 0, 1) * math.pi / 2)
        return oa * s, ob * s, s

    keep = [1.0, 1.0]  # Fit narrows it here where the hat under it is stretched, so a round patch stays round

    def fn(u, v):
        a, b, s = flat(u, v)
        e = 1e-4
        x, y = a * keep[0], b * keep[1]
        p = place(x, y)
        n = unit(np.cross(place(x + e, y) - place(x - e, y), place(x, y + e) - place(x, y - e)))
        t = thick(s, a, b) if callable(thick) else thick
        full = np.power(np.clip(1 - s ** (2 / max(edge, 0.05)), 0, 1), 0.5)
        side = np.where(np.asarray(v, float) >= 0.5, 1.0, -back)
        return p + n * (t * full * side)[..., None]

    fn.flat, fn.place, fn.keep = flat, place, keep
    return fn


def tube(points, radius, flat=1.0, up=(0, 0, 1), closed=False, turn=0.0):
    """A ring drawn along a curve through `points`: cords, bands, stems, straps. radius: metres, or a function of v (0..1 along it). flat: how thick it is
    against how wide (across `up`). u goes round the ring, v along. Ends close by a radius of 0."""
    pts = np.asarray(points, float)
    if closed:
        pts = np.vstack([pts, pts[:1]])

    def fn(u, v):
        v = np.asarray(v, float)
        e = 1e-3
        if closed:
            wrap = np.vstack([pts[-3:-1], pts, pts[1:3]])
            lo, hi = along(wrap, [pts[0]])[0], None
            t = np.linspace(0, 1, 4001); c = spline(wrap, t)
            near = np.linalg.norm(c - pts[0], axis=1)
            half = len(t) // 2
            lo, hi = t[np.argmin(near[:half])], t[half + np.argmin(near[half:])]
            at = lambda w: spline(wrap, lo + (hi - lo) * w)
        else:
            at = lambda w: spline(pts, np.clip(w, 0, 1))
        p = at(v)
        way = unit(at(v + e) - at(v - e))
        side = unit(np.cross(way, np.asarray(up, float)))
        lift = np.cross(side, way)
        r = radius(v) if callable(radius) else radius
        a = np.asarray(u, float) * TAU + turn
        return p + side * (r * np.cos(a))[..., None] + lift * (r * flat * np.sin(a))[..., None]
    return fn


def ruffled(fn, nu, rows, much, seed, where=lambda u, v: 1.0, tufts=0.0):
    """The same shape with its corners pulled in and out, up to `much` metres, for a broken, fluffy outline; the light still falls on the smooth shape."""
    rows = np.asarray(rows, float)
    pull = np.random.default_rng(seed).uniform(-1, 1, (len(rows), nu, 3))
    turns = np.indices((len(rows), nu)).sum(axis=0) % 2 * 2 - 1  # every other corner out: little tufts
    pull[..., 0] = pull[..., 0] * (1 - tufts) + turns * tufts

    def out(u, v):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        p = fn(u, v)
        i, j = np.rint(u * nu).astype(int), np.argmin(np.abs(v[..., None] - rows), axis=-1)
        corner = (np.abs(u * nu - i) < 1e-6) & (np.abs(v - rows[j]) < 1e-9)
        if not np.any(corner):
            return p
        n, _, _ = facing(fn, u, v)
        d = pull[j, i % nu]
        d = n * d[..., :1] + 0.45 * (d - n * np.sum(d * n, -1, keepdims=True))
        return p + d * (much * corner * where(u, v))[..., None]
    return out


# ---------------------------------------------------------------- the paint


class Canvas:
    """One part's place in the picture: for every pixel u, v, the point p on the shape as its maker drew it, which way it faces (n) and how
    many metres u and v are long there (su, sv), both as the hat is worn (after its Fit)."""

    def __init__(self, part, size):
        x0, y0, x1, y1 = part.rect
        self.box = [int(round(q * size)) for q in (x0, y0, x1, y1)]
        w, h = self.box[2] - self.box[0], self.box[3] - self.box[1]
        pad = PAD
        self.u = (np.arange(w) + 0.5 - pad) / (w - 2 * pad)
        self.v = (np.arange(h) + 0.5 - pad) / (h - 2 * pad)
        self.u, self.v = np.meshgrid(np.clip(self.u, 0, 1), np.clip(self.v, 0, 1))
        self.p = part.fn(self.u, self.v)
        self.n, self.su, self.sv = facing(part.worn, self.u, self.v)
        self.part = part
        if hasattr(part.fn, "flat"):
            self.a, self.b, self.share = part.fn.flat(self.u, self.v)

    @property
    def turn(self):
        """For a revolve(): 0 at the front, + to the hero's left (the viewer's right), up to pi at the back."""
        return (self.u - 0.5) * TAU

    def noise(self, size, seed=0):
        return noise(self.p, size, seed)

    def fill(self, colour):
        return np.broadcast_to(np.asarray(colour, float), self.u.shape + (3,)).copy()

    def brushed(self, colour, much=0.06, size=0.08, seed=0):
        """A colour with soft patches in three sizes, as the hero's cloth is painted."""
        n = 0.6 * self.noise(size, seed) + 0.28 * self.noise(size * 0.35, seed + 1) + 0.12 * self.noise(size * 0.08, seed + 2)
        warm = np.stack([1 + much * n, 1 + much * 0.9 * n, 1 + much * 0.7 * n], axis=-1)
        return self.fill(colour) * warm


def dashes(off, far, wide=0.0011, dash=0.0065, gap=0.0040):
    """A row of stitches: `off` is how far a pixel is from the line, `far` how far along it (metres). Gives 0..1."""
    q = np.mod(far, dash + gap) - dash / 2
    x = np.maximum(np.abs(q) - dash / 2 + wide, 0.0)
    return ease(np.sqrt(np.asarray(off) ** 2 + x ** 2), wide * 1.35, wide * 0.65)


def groove(off, wide=0.0035):
    """A seam's dip: 1 on the line, 0 `wide` away."""
    return np.exp(-(np.asarray(off) / (wide * 0.45)) ** 2)


# ---------------------------------------------------------------- parts to a model

PAD = 8


class Part:
    def __init__(self, name, fn, nu, nv, rect, paint, ao=0.85, top=0.10, edge=0.16, grid_v=None, even=0.0, still=None):
        """nu, nv: faces round and up. ao: how dark creases get; top: how much lighter what faces up is; edge: light on raised edges of
        the height. grid_v: the rows' places if not even. even: share (0..1) of shading normals smoothed over (folds that must not break the light). still: Fit moves it without stretching it (True, or a
        name shared by the parts that stay together)."""
        self.name, self.fn, self.nu, self.nv, self.rect, self.paint = name, fn, nu, nv, rect, paint
        self.ao, self.top, self.edge, self.even = ao, top, edge, even
        self.grid_v = np.linspace(0, 1, nv + 1) if grid_v is None else np.asarray(grid_v, float)
        self.nv = len(self.grid_v) - 1
        self.still, self.worn = still, fn

    def grid(self):
        return np.meshgrid(np.linspace(0, 1, self.nu + 1), self.grid_v)


def facing(fn, u, v, e=1.5e-3):
    """Which way the surface faces, and how long u and v are (metres)."""
    v = np.clip(v, 2.5 * e, 1 - 2.5 * e)
    du = (fn(np.mod(u + e, 1.0), v) - fn(np.mod(u - e, 1.0), v))
    # (parts that do not close round u would jump at its ends)
    jump = np.linalg.norm(du, axis=-1) > 0.05
    if np.any(jump):
        w = np.clip(u, e, 1 - e)
        du = np.where(jump[..., None], fn(w + e, v) - fn(w - e, v), du)
    dv = fn(u, v + e) - fn(u, v - e)
    return unit(np.cross(du, dv)), np.linalg.norm(du, axis=-1) / (2 * e), np.linalg.norm(dv, axis=-1) / (2 * e)


def mesh_of(name, parts):
    verts, faces, uvs, normals, count = [], [], [], [], 0
    for part in parts:
        u, v = part.grid()
        p = part.worn(u, v)
        n, _, _ = facing(part.worn, u, v)
        if part.even > 0:
            m = n.copy()
            for _ in range(int(2 + part.nu / 12)):
                w = np.concatenate([m[:, -2:-1], m, m[:, 1:2]], axis=1)
                m = unit(w[:, :-2] + 2 * w[:, 1:-1] + w[:, 2:])
            n = unit(n * (1 - part.even) + m * part.even)
        x0, y0, x1, y1 = part.rect
        pad = PAD / SIZE
        uv = np.stack([x0 + pad + u * (x1 - x0 - 2 * pad), y0 + pad + v * (y1 - y0 - 2 * pad)], axis=-1)
        w = part.nu + 1
        verts.append(p.reshape(-1, 3)); normals.append(n.reshape(-1, 3)); uvs.append(uv.reshape(-1, 2))
        for j in range(part.nv):
            for i in range(part.nu):
                a = count + j * w + i
                quad = [a, a + 1, a + w + 1, a + w]
                q = p.reshape(-1, 3)[[k - count for k in quad]]
                keep = [quad[k] for k in range(4) if np.linalg.norm(q[k] - q[k - 1]) > 1e-7]
                if len(keep) >= 3:
                    faces.append(keep)
        count += p.shape[0] * p.shape[1]
    verts, normals, uvs = np.vstack(verts), np.vstack(normals), np.vstack(uvs)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in verts], [], faces)
    layer = me.uv_layers.new(name="UVMap")
    loops = np.array([l.vertex_index for l in me.loops])
    layer.data.foreach_set("uv", uvs[loops].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.normals_split_custom_set([tuple(q) for q in normals[loops]])
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def head_stand():
    """A stand-in for the head, so the shade inside a hat and under its brim is right."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(0, -0.010, 1.470))
    ob = bpy.context.object
    ob.scale = (0.158, 0.164, 0.170)
    return ob


def bake_shade(ob, size, reach):
    """How much of the sky each pixel sees (Cycles), 0 dark to 1 open."""
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    if scene.world is None:
        scene.world = bpy.data.worlds.new("w")
    scene.world.light_settings.distance = reach
    image = bpy.data.images.new("shade", size, size, float_buffer=True)
    image.generated_color = (1, 1, 1, 1)
    mat = bpy.data.materials.new("bake")
    mat.use_nodes = True
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    mat.node_tree.nodes.active = node
    ob.data.materials.clear(); ob.data.materials.append(mat)
    stand = head_stand()
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO", margin=4, use_clear=False)
    a = np.array(image.pixels[:], dtype=float).reshape(size, size, 4)[..., 0]
    bpy.data.objects.remove(stand)
    # smooth the grain
    for _ in range(3):
        a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 5
    return a


def blur(a, times):
    for _ in range(times):
        a = (a * 2 + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 6
    return a


SHADE = np.array([0.56, 0.42, 0.50])  # what a deep crease multiplies the paint by: warm plum, never grey (as tamer_hero.py)
SIZE = 2048


def paint_all(parts, shade):
    size = SIZE
    colour = np.full((size, size, 3), 0.5)
    normal = np.zeros((size, size, 3)); normal[..., 2] = 1.0
    if shade.shape[0] != size:
        k = size // shade.shape[0]
        shade = blur(np.kron(shade, np.ones((k, k))), 3)
    for part in parts:
        c = Canvas(part, size)
        rgb, h = part.paint(c)
        rgb = np.asarray(rgb, float)
        h = np.broadcast_to(np.asarray(h, float), c.u.shape)
        x0, y0, x1, y1 = c.box
        dark = np.clip(1.0 - shade[y0:y1, x0:x1], 0, 1)
        dark = ease(dark, 0.03, 0.95) * part.ao
        rgb = rgb * mix(np.ones(3), SHADE, dark)
        rgb = rgb * (1 + part.top * np.clip(c.n[..., 2], -0.6, 1.0))[..., None]
        gx = np.gradient(h, axis=1) / np.maximum(c.su / (x1 - x0), 1e-6)
        gy = np.gradient(h, axis=0) / np.maximum(c.sv / (y1 - y0), 1e-6)
        raised = h - blur(h, 24)
        rgb = rgb * (1 + part.edge * np.clip(raised / 0.0006, -1, 1))[..., None]
        n = unit(np.stack([-gx, -gy, np.ones_like(gx)], axis=-1))
        colour[y0:y1, x0:x1] = rgb
        normal[y0:y1, x0:x1] = n
    return to_srgb(colour), normal * 0.5 + 0.5


def picture(name, pixels, where, quality, is_data):
    h, w = pixels.shape[:2]
    image = bpy.data.images.new(name, w, h)
    if is_data:
        image.colorspace_settings.name = "Non-Color"
    image.pixels.foreach_set(np.dstack([pixels, np.ones((h, w))]).astype(np.float32).ravel())
    path = os.path.join(where, name + ".png")
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    kept = bpy.data.images.load(path)
    if is_data:
        kept.colorspace_settings.name = "Non-Color"
    return kept


def hold_of(ob):
    """How far from HEAD_C the hat's inside is, for HOLD_TURNS ways round and HOLD_ROWS from straight down to straight up (0: open there)."""
    tree = BVHTree.FromObject(ob, bpy.context.evaluated_depsgraph_get())
    at = Vector(HEAD_C)
    table = []
    for row in range(HOLD_ROWS):
        high = (row + 0.5) / HOLD_ROWS * math.pi - math.pi / 2
        for i in range(HOLD_TURNS):
            turn = i / HOLD_TURNS * TAU
            way = Vector((-math.sin(turn) * math.cos(high), math.cos(turn) * math.cos(high), math.sin(high)))
            hit = tree.ray_cast(at, way, 0.6)
            table.append(round(hit[3], 4) if hit[0] is not None and hit[3] < 0.30 else 0.0)
    return table


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)


WIDE_TURNS, WIDE_LAYERS, WIDE_LOW, WIDE_STEP = 24, 24, -0.18, 0.02  # the `wide` table: ways round, and layers from WIDE_LOW over HEAD_C up


BROW = 1.462  # the hero's eyebrows are at 1.459 to 1.472, the upper lashes at 1.431


class Fit:
    """Brings a hat from its maker's measures onto the hero's head: the rim down to the top of the brows, close round the hair, and the crown
    stretched so its top still clears the head (a hat only pulled down would press the skull flat).

    tilt: how the maker tipped it (degrees). rim, top: the heights (metres over HEAD_C, untipped) between which it is stretched; under the
    rim the brim's droop is multiplied by `dip`, over the top everything only moves. to: where `top` ends up. lean: how it is tipped
    now. side, front, back: how much narrower (1: as made), up to `reach` (shares of the head's oval); a brim past that keeps its width.
    taper: how much the crown draws in on its way up. brow: how high the lowest point of the front is (metres over the feet), `ahead` degrees to
    each side. hug: how much what hangs under the rim draws in to the cheeks, for each metre down."""

    def __init__(self, tilt, rim, top, to=0.160, lean=7.0, side=0.92, front=0.94, back=0.95, dip=1.0, taper=0.0, reach=1.10, brow=BROW, ahead=30.0, hug=0.0):
        self.tilt, self.rim, self.top, self.to, self.lean, self.dip, self.taper, self.reach = tilt, rim, top, to, lean, dip, taper, reach
        self.close, self.brow, self.ahead, self.hug = (side, front, back), brow, ahead, hug
        self.low = rim

    def move(self, p):
        q = turned(p, -self.tilt, "x", HEAD_C) - HEAD_C
        x, y, z = q[..., 0], q[..., 1], q[..., 2]
        side, front, back = self.close
        share = np.hypot(x, y) / head_oval(np.arctan2(-x, y))
        up = np.clip((z - self.rim) / (self.top - self.rim), 0, 1)
        slim = (1 - self.taper * up * up) * (1 - self.hug * np.maximum(self.rim - z, 0))
        cx, cy = x * side * slim, y * np.where(y >= 0, front, back) * slim
        past = np.clip(1 - self.reach / np.maximum(share, 1e-6), 0, 1)
        h = np.where(z < self.rim, self.low + (z - self.rim) * self.dip, self.low + (z - self.rim) * (self.to - self.low) / (self.top - self.rim))
        h = np.where(z > self.top, self.to + z - self.top, h)
        out = np.stack([cx + (x - cx) * past, cy + (y - cy) * past, h], axis=-1) + HEAD_C
        return turned(out, self.lean, "x", HEAD_C)

    def put_on(self, parts):
        for part in parts:
            part.worn = self._worn(part, parts)
        lo, hi = self.rim - 0.12, self.rim + 0.03
        for _ in range(22):
            self.low = (lo + hi) / 2
            lo, hi = (self.low, hi) if self.front_low(parts) < self.brow else (lo, self.low)
        print("  rim %.1f cm down, crown %.2f times as high" % ((self.rim - self.low) * 100, (self.to - self.low) / (self.top - self.rim)))

    def front_low(self, parts):
        low = 9.0
        for part in parts:
            p = (part.worn(*part.grid()) - HEAD_C).reshape(-1, 3)
            low = min(low, np.min(p[np.abs(np.degrees(np.arctan2(p[:, 0], p[:, 1]))) < self.ahead, 2], initial=9.0))
        return low + HEAD_C[2]

    def _worn(self, part, parts):
        if part.still is None:
            return lambda u, v: self.move(part.fn(u, v))
        if part.still is True and hasattr(part.fn, "place"):
            def fn(u, v):
                e, o = 1e-3, np.array(0.0)
                at = self.move(part.fn.place(o, o))
                part.fn.keep[:] = [1.0 / (np.linalg.norm(self.move(part.fn.place(o + a, o + b)) - at) / np.linalg.norm(part.fn.place(o + a, o + b) - part.fn.place(o, o)))
                                   for a, b in ((e, 0), (0, e))]
                return self.move(part.fn(u, v))
            return fn
        group = [q for q in parts if q is part or (part.still is not True and q.still == part.still)]
        p = np.vstack([q.fn(*q.grid()).reshape(-1, 3) for q in group])
        middle = (p.min(axis=0) + p.max(axis=0)) / 2
        return lambda u, v: turned(part.fn(u, v) - middle, self.lean - self.tilt) + self.move(middle)


def wide_of(ob):
    """How far the hat reaches out to the side, for each way round and each layer of height (0: nothing there), so the arms can keep clear."""
    me = ob.data
    v = np.array([tuple(q.co) for q in me.vertices]) - HEAD_C
    spots = [v] + [v[[i for i in f.vertices]].mean(axis=0, keepdims=True) for f in me.polygons]
    v = np.vstack(spots)
    turn = np.floor(np.mod(np.arctan2(-v[:, 0], v[:, 1]) / TAU, 1.0) * WIDE_TURNS + 0.5).astype(int) % WIDE_TURNS
    layer = np.clip(((v[:, 2] - WIDE_LOW) / WIDE_STEP).astype(int), 0, WIDE_LAYERS - 1)
    out = np.zeros((WIDE_LAYERS, WIDE_TURNS))
    np.maximum.at(out, (layer, turn), np.hypot(v[:, 0], v[:, 1]))
    return [round(float(x), 3) for x in out.ravel()]


PAINT_ONLY = ""  # the name of the colour, when only another picture for a finished hat is wanted
_shade = {}


def build(name, parts, out=None, reach=0.05, facts=None, fit=None):
    """Writes <out>/<name>.glb and <out>/holds/<name>.json. fit: a Fit, how it sits on the hero. Returns the object."""
    out = out or os.environ.get("HATS_OUT") or OUT
    os.makedirs(out, exist_ok=True)
    if fit is not None:
        fit.put_on(parts)
    if PAINT_ONLY:
        os.makedirs(os.path.join(out, "colours"), exist_ok=True)
        path = os.path.join(out, "colours", "%s--%s.jpg" % (name, PAINT_ONLY))
        colour, _ = paint_all(parts, _shade[name])
        image = bpy.data.images.new("other", SIZE, SIZE)
        image.pixels.foreach_set(np.dstack([colour, np.ones((SIZE, SIZE))]).astype(np.float32).ravel())
        image.filepath_raw, image.file_format = path, "JPEG"
        image.save(quality=90)
        bpy.data.images.remove(image)
        print("COLOUR %s, %s: %d KB" % (name, PAINT_ONLY, os.path.getsize(path) // 1024))
        return None
    ob = mesh_of(name, parts)
    shade = _shade[name] = bake_shade(ob, SIZE // 4, reach)
    colour, normal = paint_all(parts, shade)
    work = os.environ.get("HATS_TMP") or bpy.app.tempdir
    ci = picture("%s-colour" % name, colour, work, 92, False)
    ni = picture("%s-normal" % name, normal, work, 92, True)
    mat = bpy.data.materials.new("M_Hat_" + name.replace("-", "_"))
    mat.use_nodes = True
    tree = mat.node_tree
    shader = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    shader.inputs["Roughness"].default_value = 0.9
    tex = tree.nodes.new("ShaderNodeTexImage"); tex.image = ci
    tree.links.new(tex.outputs["Color"], shader.inputs["Base Color"])
    nt = tree.nodes.new("ShaderNodeTexImage"); nt.image = ni
    nm = tree.nodes.new("ShaderNodeNormalMap")
    tree.links.new(nt.outputs["Color"], nm.inputs["Color"])
    tree.links.new(nm.outputs["Normal"], shader.inputs["Normal"])
    mat.use_backface_culling = True
    ob.data.materials.clear(); ob.data.materials.append(mat)
    hold = hold_of(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    path = os.path.join(out, name + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_image_format="JPEG", export_image_quality=92,
                              export_animations=False, export_yup=True)
    facts_path = os.path.join(out, "holds", name + ".json")
    os.makedirs(os.path.dirname(facts_path), exist_ok=True)
    with open(facts_path, "w") as f:
        json.dump({"middle": [float(x) for x in HEAD_C], "turns": HOLD_TURNS, "rows": HOLD_ROWS, "hold": hold,
                   "wide_turns": WIDE_TURNS, "wide_layers": WIDE_LAYERS, "wide_low": WIDE_LOW, "wide_step": WIDE_STEP, "wide": wide_of(ob), **(facts or {})}, f, separators=(",", ":"))
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print("HAT %s: %d triangles, %d KB" % (name, tris, os.path.getsize(path) // 1024))
    return ob
