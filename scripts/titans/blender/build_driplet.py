"""Builds Driplet (the little raindrop, Splashfin's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_driplet.py -- \
      --out assets/titans/driplet.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the water parts' colours in water_kit.py; the recipe is docs/titan-bar.md.

From the card: a glossy sky-blue raindrop, fullest a little below its middle, one clean curve up into a
soft point that leans and curls at its tip; a deep blue band round its foot with a bright line of light
over it; big shiny brown eyes and a small closed smile; two small flippers hanging from narrow
shoulders; two little feet peeking out under a round belly; and a splash frozen round the base of its
point: one thick ring of water, tall at the sides and low over the face, running down the forehead in
scallops, long fingers leaning out of it that pinch to a neck and end in a bead. About 0.77 m tall to
the tip (Splashfin, its next stage, is taller by more than 1.3 times); front faces -Y.

Water must read as water, so nothing here is made of lumps: the body and the splash are smooth fields
(section 1: distances to a raindrop, flippers, feet, a leaning wall of water and its fingers, melted
together), and their skins are laid exactly on them (`skin_of`). A glossy skin shows every wobble.

Moves with weight, sampled on every frame, feet held where they stand. The whole drop squashes and
stretches on one bone (`jelly`, wider as it gets shorter), the point and the splash follow late, and the
beads throw off drops (`fly_drops`), which rest hidden inside them. The face acts too (`act_face`): brows,
squeezed eyes and an open mouth wait under the skin and come up when a move needs them.
`idle` (4 s): breathes, looks to one side and to the other, then a happy wobble that tosses up two drops.
`attack` (1.3 s): sinks and spreads, springs off the ground and throws its water forward in one jet, lands
in a squash and wobbles home. `hit` (1 s): knocked flat and back, eyes squeezed shut, drops flying off.
`walk` (0.73 s): a bouncy waddle, rolling over the standing foot.
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import water_kit as w  # noqa: E402

TITAN_ID = "driplet"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.16, 0.05, 0.01), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.03, 0.012, 0.006), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.012, 0.03, 0.09), 0.6, 0.0, 0.0),  # INK, for the eyes' lid lines
    "M_Splash": ((1.0, 1.0, 1.0), 0.2, 0.0, 0.0),  # its picture is painted by paint_splash
    "M_Face": ((1.0, 1.0, 1.0), 0.6, 0.0, 0.0),  # painted by vertex: the mouths and the squeezed eyes
    "M_Sparkle": ((1.0, 0.56, 0.04), 0.3, 0.0, 0.45),  # deeper than the kit's: a strong glow washes gold out
    "M_Foam": ((1.0, 1.0, 1.0), 0.25, 0.0, 0.0),  # painted by vertex: the bubbles and the loose drops
}
INK = (0.012, 0.03, 0.09)  # the lines of its face
MOUTH, TONGUE = (0.05, 0.012, 0.05), (0.62, 0.13, 0.17)
# The skin, deeper than the card: the game's light lifts it back to sky blue.
WATER_TOP = Vector((0.035, 0.45, 0.95))
WATER = Vector((0.014, 0.25, 0.86))
WATER_LOW = Vector((0.006, 0.10, 0.56))
BAND = (0.004, 0.065, 0.46)  # the deep band round its foot
TIP = Vector((0.13, 0.66, 1.0))
LIGHT_LINE = (0.10, 0.72, 1.0)  # the light pooled over the band
GLOSS = (0.86, 0.96, 1.0)
WEB = (0.12, 0.62, 1.0)
BLUSH = (0.45, 0.2, 0.72)
EYE_WHITE = (0.9, 0.95, 1.0)
EYE_SIZE = (0.058, 0.069)
EYE_WAY = Vector((0.45, -1.0, 0.09))  # from FACE, the left eye's (+X)
EYE_FAR = 0.25  # how far from FACE the skin is there (m)
FACE = Vector((0.0, 0.0, 0.30))
# The splash's paint: deep at its foot, pale where it is thin, foam where it breaks: an icy blue, as the sun turns white to cream.
SPLASH_DEEP = (0.008, 0.21, 0.84)
SPLASH = (0.03, 0.42, 0.95)
SPLASH_PALE = (0.20, 0.70, 1.0)
FOAM = (0.62, 0.89, 1.0)
SPLASH_GLOW = (0.0, 0.07, 0.17)  # light comes through it: its shade is never grey

ARM = [(0.205, -0.01, 0.286), (0.272, -0.02, 0.247), (0.314, -0.034, 0.200), (0.338, -0.045, 0.142)]  # shoulder, elbow, wrist, tip (+X)
LEG = [(0.092, 0.0, 0.135), (0.098, -0.008, 0.092), (0.1, 0.0, 0.045), (0.1, -0.085, 0.02)]  # hip, knee, ankle, toe
CELL_BODY = 0.0172  # metres between the points of the skin
CELL_SPLASH = 0.0092
TRIS_SPLASH = 7600  # the splash is thinned out to this where it bends least


# ---- 1. the shapes, as fields ----------------------------------------------------------------
# A field takes an (n, 3) array of points and gives each one's distance to a surface, negative inside.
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


def bumps(theta: np.ndarray, base: float, at: list) -> np.ndarray:
    """A value round the splash: `base` plus soft bumps (degrees from the front towards its own left, height, half width)."""
    out = np.full(np.shape(theta), base, dtype=float)
    for deg, height, half in at:
        d = (theta - math.radians(deg) + math.pi) % math.tau - math.pi
        out = out + height * np.exp(-(d / math.radians(half)) ** 2)
    return out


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


# The raindrop: its half width at each height (squared below, which keeps both its ends round).
PROFILE = [(0.055, 0.0), (0.075, 0.112), (0.11, 0.177), (0.16, 0.225), (0.215, 0.253), (0.27, 0.261), (0.33, 0.249), (0.39, 0.219),
           (0.45, 0.178), (0.51, 0.136), (0.57, 0.101), (0.63, 0.073), (0.68, 0.052), (0.725, 0.035), (0.757, 0.0215), (0.774, 0.0)]
WIDTH2 = Curve([(z, r * r) for z, r in PROFILE])
DEEP = 0.94  # how deep the drop is from front to back, a share of its width


def lean(z) -> tuple:
    """Where the drop's middle runs at a height: straight up, then the point leans to its own left and back."""
    s = np.clip((z - 0.47) / 0.30, 0.0, 1.3)
    return 0.062 * s ** 2.4, 0.046 * s ** 2


def drop(p: np.ndarray) -> np.ndarray:
    ox, oy = lean(p[:, 2])
    rho2 = (p[:, 0] - ox) ** 2 + ((p[:, 1] - oy) / DEEP) ** 2
    wide2, slope = WIDTH2.at(p[:, 2])
    return (rho2 - wide2) / np.sqrt(4 * rho2 + slope ** 2 + 1e-4)


def skin_at(theta: np.ndarray, z: np.ndarray) -> np.ndarray:
    """How far from the upright axis the drop's skin is, at an angle (0 the front, + its own left) and a height."""
    wide2, _ = WIDTH2.at(z)
    return np.sqrt(np.maximum(wide2, 1e-6) / (np.sin(theta) ** 2 + (np.cos(theta) / DEEP) ** 2))


def limbs(p: np.ndarray) -> tuple:
    """(the flippers, the feet), both sides at once: the +X side's shapes, mirrored."""
    q = np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)
    flat = q * np.array([1.0, 1.06, 1.0])  # a flipper is a little flat
    arm = tube(flat, [(a[0], a[1] * 1.06, a[2]) for a in ((0.186, -0.008, 0.296), (0.256, -0.016, 0.262), (0.302, -0.03, 0.218), (0.326, -0.038, 0.180))],
               [0.040, 0.044, 0.053, 0.056]) / 1.03
    leg = tube(q, [LEG[0], (0.098, -0.004, 0.09), (0.1, -0.012, 0.05)], [0.04, 0.044, 0.05], steps=8)
    toe = np.linalg.norm((q - np.array([0.102, -0.03, 0.036])) / np.array([0.056, 0.066, 0.042]), axis=1)
    foot = melt(leg, (toe - 1.0) * 0.05, 0.03)
    return arm, foot


def body_field(p: np.ndarray) -> np.ndarray:
    arm, foot = limbs(p)
    shoulder = np.linalg.norm(np.stack([np.abs(p[:, 0]) - 0.225, p[:, 1], p[:, 2] - 0.285], axis=1), axis=1)
    d = melt(drop(p), arm, 0.006 + 0.060 * np.exp(-(shoulder / 0.075) ** 2))  # melted at the shoulder, free at the hand
    d = melt(d, foot, 0.02)
    return -melt(-d, p[:, 2], 0.01)  # flat soles, their rim rounded


# The splash: a wall of water leaning out all round the base of the point, and its fingers.
FOOT = [(24, -0.010, 30), (-98, 0.008, 34), (150, -0.010, 32), (75, 0.004, 24)]
LIP = [(4, -0.024, 30), (-72, 0.060, 24), (80, 0.050, 24), (132, 0.020, 18), (-138, 0.034, 20), (180, -0.012, 18)]
OUT = [(-72, 0.036, 28), (80, 0.040, 28), (-138, 0.018, 20), (132, 0.018, 20)]
# Where it runs down the skin below its foot: degrees round, how far (m), how thick.
RUNS = [(27, 0.042, 0.0215), (-46, 0.050, 0.0225), (147, 0.046, 0.022), (-147, 0.036, 0.0205), (88, 0.034, 0.020)]
# Each finger: degrees round, out, up and sideways to its bead (m), its neck's and its bead's radius.
FINGERS = [(-76, 0.050, 0.094, 0.006, 0.0135, 0.027), (-50, 0.030, 0.046, -0.010, 0.0125, 0.0185), (84, 0.076, 0.104, 0.010, 0.0115, 0.0235),
           (60, 0.074, 0.040, -0.012, 0.0110, 0.019), (128, 0.040, 0.078, 0.008, 0.0115, 0.0205), (-139, 0.046, 0.088, -0.010, 0.0120, 0.0225)]
STUBS = [(28, 0.012, 0.024, 0.0, 0.014, 0.0155), (-18, 0.008, 0.02, 0.0, 0.014, 0.015), (178, 0.02, 0.034, 0.0, 0.013, 0.0165), (106, 0.012, 0.03, 0.0, 0.013, 0.015),
         (-108, 0.016, 0.03, 0.0, 0.013, 0.0155)]


def wall_at(theta: np.ndarray) -> tuple:
    """The wall's middle line at an angle: its foot, a bend and its lip, each (how far out, how high)."""
    low, high = bumps(theta, 0.482, FOOT), bumps(theta, 0.546, LIP)
    foot_out = skin_at(theta, low) + 0.003
    out, tall = bumps(theta, 0.060, OUT), high - low
    return (foot_out, low), (foot_out + 0.30 * out + 0.014, low + 0.56 * tall), (foot_out + out, high)


def round_the_axis(theta: float, out: float, up: float, side: float = 0.0) -> Vector:
    return Vector((math.sin(theta) * out + math.cos(theta) * side, -math.cos(theta) * out + math.sin(theta) * side, up))


def finger_path(finger: tuple) -> list:
    """From inside the lip, up and out along the wall's own lean, to the middle of its bead."""
    theta = math.radians(finger[0])
    _, _, (out, high) = (tuple(float(c[0]) for c in q) for q in wall_at(np.array([theta])))
    _, o, u, s = finger[:4]
    return [round_the_axis(theta, out - 0.004, high - 0.012), round_the_axis(theta, out + 0.30 * o, high + 0.42 * u, 0.15 * s),
            round_the_axis(theta, out + 0.62 * o, high + 0.76 * u, 0.5 * s), round_the_axis(theta, out + o, high + u, s)]


def splash_field(p: np.ndarray) -> np.ndarray:
    theta = np.arctan2(p[:, 0], -p[:, 1])
    rho, z = np.hypot(p[:, 0], p[:, 1]), p[:, 2]
    foot, bend, lip = wall_at(theta)
    d = np.full(len(p), np.inf)
    steps = 20
    points = []
    roll = 1.0 + 0.5 * np.sin(3 * theta + 0.7) + 0.25 * np.sin(5 * theta + 2.0)  # its lip rolls over fatter here and thinner there
    for i in range(steps + 1):  # a bent line from foot to lip, thick at its foot, swelling again in the lip
        t = i / steps
        a, b, c = (1 - t) ** 2, 2 * t * (1 - t), t * t
        points.append((a * foot[0] + b * bend[0] + c * lip[0], a * foot[1] + b * bend[1] + c * lip[1],
                       0.0265 * (1 - t) ** 1.5 + 0.0135 + 0.006 * t ** 3 * roll))
    for (x0, y0, r0), (x1, y1, r1) in zip(points, points[1:]):
        dx, dy = x1 - x0, y1 - y0
        u = np.clip(((rho - x0) * dx + (z - y0) * dy) / (dx * dx + dy * dy), 0.0, 1.0)
        d = np.minimum(d, np.hypot(rho - x0 - u * dx, z - y0 - u * dy) - (r0 + (r1 - r0) * u))
    for finger in FINGERS + STUBS:
        path = np.array([tuple(q) for q in finger_path(finger)])
        neck, bead = finger[4:]
        near = ((p > path.min(axis=0) - 0.06) & (p < path.max(axis=0) + 0.06)).all(axis=1)
        q = p[near]
        rope = tube(q, path, [0.02, neck * 1.1, neck, neck], steps=12)
        ball = np.linalg.norm(q - path[-1], axis=1) - bead
        d[near] = melt(d[near], melt(rope, ball, 0.012), 0.022)
    for deg, long_, thick in RUNS:
        angle = np.array([math.radians(deg)])
        high = float(bumps(angle, 0.482, FOOT)[0])
        path = np.array([tuple(round_the_axis(float(angle[0]), float(skin_at(angle, np.array([z]))[0]) - 0.001, z)) for z in (high + 0.02, high - 0.4 * long_, high - long_)])
        near = ((p > path.min(axis=0) - 0.07) & (p < path.max(axis=0) + 0.07)).all(axis=1)
        d[near] = melt(d[near], tube(p[near], path, [thick * 0.8, thick * 0.8, thick], steps=8), 0.036)
    return d


def towards(field, p: np.ndarray, rounds: int = 1) -> np.ndarray:
    """The points moved onto the field's surface."""
    h = 4e-4
    for _ in range(rounds):
        d = field(p)
        g = np.stack([field(p + h * e) - field(p - h * e) for e in np.eye(3)], axis=1) / (2 * h)
        step = (d / np.maximum((g * g).sum(axis=1), 0.05))[:, None] * g
        p = p - np.clip(step, -0.01, 0.01)
    return p


def net(field, lo: np.ndarray, hi: tuple, cell: float) -> tuple:
    """Surface nets: (points, four-sided faces, edges, how many edges do not join exactly two faces): one point in
    every cell the surface crosses."""
    n = np.ceil((np.array(hi) - lo) / cell).astype(int) + 1
    grid = np.stack(np.meshgrid(*(np.arange(c) for c in n), indexing="ij"), axis=-1)
    f = field(lo + cell * grid.reshape(-1, 3)).reshape(n)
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


def skin_of(name: str, field, lo: tuple, hi: tuple, cell: float, settle: int = 14) -> bpy.types.Object:
    """A closed, even skin on a field: a net of points `cell` metres apart, spread evenly along the surface and laid
    exactly on it. Where two folds of the surface share a cell the net tears: then it is laid a little finer and a
    little to the side."""
    for i in range(20):
        p, faces, edges, torn = net(field, np.array(lo) - cell * np.array([0.37, 0.61, 0.23]) * (i % 5), hi, cell)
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


def body_blobs() -> list:
    """Rough blobs that say which part a point of the skin belongs to (the part map)."""
    blobs = k.labelled("Body", [((0, 0, 0.27), (0.26, 0.245, 0.215)), ((0, 0, 0.42), (0.2, 0.19, 0.12))])
    blobs += k.labelled("Point", [((0.004, 0.004, 0.56), (0.11, 0.105, 0.06)), ((0.02, 0.02, 0.65), (0.065, 0.06, 0.06)), ((0.04, 0.038, 0.74), (0.03, 0.03, 0.04))])
    for s in (1, -1):
        blobs += k.labelled(f"{k.side(s)} arm", k.chain(k.mirror((0.22, -0.01, 0.27), s), k.mirror((0.326, -0.038, 0.180), s), 0.036, 0.055, 3), "Arms")
        blobs += k.labelled(f"{k.side(s)} foot", [(tuple(k.mirror((0.102, -0.025, 0.036), s)), (0.056, 0.066, 0.042))], "Feet")
    return blobs


def round_the_tip(body) -> None:
    """The net is too wide for the point's little round end, which it cuts off flat: there it is split finer, twice at
    the very end, and laid on the field again."""
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for above in (0.705, 0.748):
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if min(v.co.z for v in e.verts) > above], cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        near = [v for v in bm.verts if v.co.z > above - 0.01]
        for _ in range(8):
            bmesh.ops.smooth_vert(bm, verts=near, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            for v, at in zip(near, towards(drop, np.array([tuple(v.co) for v in near]), 4)):
                v.co = at
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(body.data)
    bm.free()


def build_body() -> bpy.types.Object:
    body = skin_of("Driplet", body_field, (-0.37, -0.29, -0.03), (0.37, 0.28, 0.81), CELL_BODY)
    for v in body.data.vertices:
        v.co.z = max(0.0, v.co.z)
    round_the_tip(body)
    k.label_soft(body, body_blobs())
    return body


# ---- 2. paint --------------------------------------------------------------------------------
def one(field, co: Vector) -> float:
    return float(field(np.array([tuple(co)]))[0])


def base_colour(co: Vector, n: Vector) -> tuple:
    """One clean fall of colour, as on the card: light at the top of the drop, deep at its foot and under the splash."""
    c = WATER_LOW.lerp(WATER, k.smoothstep(0.03, 0.24, co.z)).lerp(WATER_TOP, k.smoothstep(0.25, 0.46, co.z) * 0.9)
    c = c.lerp(WATER_LOW, 0.55 * k.smoothstep(0.60, 0.51, co.z) * k.smoothstep(0.45, 0.50, co.z))  # deep where the point stands in the splash
    c = c.lerp(TIP, 0.8 * k.smoothstep(0.62, 0.765, co.z))  # and light runs up it to its end
    foot = float(bumps(np.array([math.atan2(co.x, -co.y)]), 0.482, FOOT)[0])
    under = k.smoothstep(foot - 0.062, foot - 0.02, co.z) * k.smoothstep(foot + 0.13, foot + 0.05, co.z)
    return tuple(c.lerp(WATER_LOW, 0.62 * under))  # the splash's own soft shade on the skin


def masks(co: Vector, n: Vector) -> tuple:
    """(the drop itself, not its limbs; where the water's web shows: low, at the sides and the back; not used)."""
    on_drop = k.smoothstep(0.02, 0.004, one(drop, co))
    face = k.smoothstep(-0.05, -0.16, co.y) * k.smoothstep(0.2, 0.12, abs(co.x)) * k.smoothstep(0.14, 0.2, co.z)
    return (on_drop, on_drop * (1.0 - face) * k.smoothstep(0.44, 0.3, co.z), 0.0)


BUBBLES = [(-58, 0.20, 0.0135), (-66, 0.235, 0.008), (-49, 0.165, 0.0065), (52, 0.175, 0.0115), (62, 0.21, 0.007), (112, 0.22, 0.015), (124, 0.26, 0.009),
           (103, 0.275, 0.006), (-118, 0.19, 0.0125), (-128, 0.235, 0.0075), (168, 0.17, 0.014), (-176, 0.215, 0.009), (158, 0.235, 0.006),
           (-12, 0.128, 0.0095), (4, 0.15, 0.006), (20, 0.122, 0.007), (88, 0.335, 0.0085), (99, 0.365, 0.005), (-92, 0.33, 0.0075),
           (-137, 0.35, 0.0095), (-150, 0.385, 0.0055), (150, 0.33, 0.0065),
           (-66, 0.590, 0.0060), (-82, 0.630, 0.0040), (24, 0.585, 0.0055), (97, 0.600, 0.0070), (112, 0.640, 0.0042), (166, 0.590, 0.0075), (-158, 0.625, 0.0050), (178, 0.655, 0.0038)]  # degrees round, height, radius (m)


def shade(sh: k.Shader) -> None:
    glow = hasattr(sh, "glow")  # only the third bake paints light of its own (k.bake_glow)
    on_drop = sh.masks[0]

    # Light bent through the drop: a deep band round its foot with a crisp edge, a line of light lying along it.
    shell = sh.node("ShaderNodeVectorMath", operation="SUBTRACT")
    sh.link(sh.pos, shell.inputs[0])
    shell.inputs[1].default_value = (0.0, 0.0, 0.318)
    size = sh.node("ShaderNodeVectorMath", operation="DIVIDE")
    sh.link(shell.outputs[0], size.inputs[0])
    size.inputs[1].default_value = (0.268, 0.252, 0.225)
    length = sh.node("ShaderNodeVectorMath", operation="LENGTH")
    sh.link(size.outputs[0], length.inputs[0])
    out = length.outputs["Value"]
    low = sh.ramp(sh.comp(2), 0.27, 0.17)
    band = sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(out, 0.985, 1.03), low), on_drop)
    line = sh.math("MULTIPLY", sh.math("MULTIPLY", sh.ramp(out, 0.86, 0.975), sh.ramp(out, 1.012, 0.985)), sh.math("MULTIPLY", low, on_drop))
    sh.tint(line, LIGHT_LINE, 0.62)
    sh.tint(band, BAND, 0.66)

    # The web of light the sun draws through water, in slow broken lines, off the face.
    warp = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    warp.inputs["Detail"].default_value = 1.0
    sh.link(sh.scaled_pos(1 / 0.12), warp.inputs["Vector"])
    bent = sh.node("ShaderNodeVectorMath", operation="ADD")
    sh.link(sh.scaled_pos(1 / 0.085), bent.inputs[0])
    sh.link(warp.outputs["Color"], bent.inputs[1])
    web = sh.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="SMOOTH_F1")
    web.inputs["Smoothness"].default_value = 0.35
    sh.link(bent.outputs[0], web.inputs["Vector"])
    lines = sh.math("MULTIPLY", sh.ramp(web.outputs["Distance"], 0.5, 0.86), sh.masks[1])
    sh.tint(lines, WEB, 0.46)

    # Light that came in at the top gathers low on every side but the face: it glows there, as in any drop of water.
    for at, way, half in (((0.0, 0.24, 0.190), (0.0, 1.0, -0.2), (0.150, 0.050)), ((0.235, 0.05, 0.180), (1.0, 0.2, -0.2), (0.085, 0.040)), ((-0.235, 0.05, 0.180), (-1.0, 0.2, -0.2), (0.085, 0.040))):
        pool = sh.math("MULTIPLY", sh.oval(at, way, half, soft=1.0, bend=0.25), on_drop)
        sh.tint(pool, LIGHT_LINE, 0.5)
        if glow:
            sh.add_glow(pool, (0.004, 0.07, 0.12))

    # Little bubbles hanging in it: a thin bright ring, light at its foot, a glint at its top.
    for deg, z, r in BUBBLES:
        theta = math.radians(deg)
        at = round_the_axis(theta, float(skin_at(np.array([theta]), np.array([z]))[0]), z) + Vector((*(float(c) for c in lean(np.array(z))), 0.0))
        way = round_the_axis(theta, 1.0, 0.0)
        ring = sh.math("SUBTRACT", sh.oval(at, way, (r, r), soft=0.25), sh.oval(at, way, (r * 0.8, r * 0.8), soft=0.3))
        sh.tint(sh.oval(at, way, (r, r), soft=0.2), WEB, 0.22)
        sh.tint(ring, GLOSS, 0.5)
        sh.tint(sh.oval(at + Vector((0, 0, 0.42 * r)) - round_the_axis(theta, 0.0, 0.0, 0.3 * r), way, (r * 0.28, r * 0.24), soft=0.4), GLOSS, 0.9)

    for s in (1, -1):
        way = k.mirror(EYE_WAY, s).normalized()
        sh.tint(sh.oval(FACE + way * EYE_FAR, way, (EYE_SIZE[0] * 1.34, EYE_SIZE[1] * 1.3), soft=0.45), WATER_LOW, 0.3)  # each eye sits in a soft shade
        sh.tint(sh.oval((0.168 * s, -0.2, 0.232), (0.7 * s, -1.0, 0.0), (0.036, 0.021), soft=0.8), BLUSH, 0.72)  # cheeks
        # the flippers: a soft light down the outside and a glint
        sh.tint(sh.oval((0.318 * s, -0.085, 0.226), (0.55 * s, -1.0, 0.35), (0.010, 0.022), turn=24 * s, soft=0.55), GLOSS, 0.72)
    # the card's gloss marks: a long crescent and a dot at the upper left of the face as you look at it, one up the
    # point, a small one low on the other side, the card's
    # little star on the point; on its back a long one down one shoulder, one up the point, and a dot under each
    marks = [((-0.150, -0.155, 0.405), (-0.62, -1.0, 0.45), (0.0165, 0.040), -40, 0.35), ((-0.196, -0.135, 0.342), (-0.8, -1.0, 0.25), (0.0105, 0.012), 0, 0.0),
             ((-0.030, -0.045, 0.640), (-0.55, -1.0, 0.2), (0.0085, 0.036), -20, 0.2), ((0.158, -0.16, 0.168), (0.7, -1.0, -0.4), (0.026, 0.0075), 32, 0.4),
             ((0.140, 0.17, 0.392), (0.6, 1.0, 0.45), (0.0155, 0.040), -38, 0.35), ((0.188, 0.14, 0.322), (0.8, 1.0, 0.2), (0.0105, 0.012), 0, 0.0),
             ((0.066, 0.062, 0.632), (0.62, 1.0, 0.2), (0.0085, 0.034), -14, 0.2), ((0.082, 0.045, 0.578), (0.8, 1.0, 0.2), (0.0065, 0.008), 0, 0.0),
             ((0.047, -0.045, 0.645), (0.55, -1.0, 0.2), (0.0034, 0.0185), 0, 0.0), ((0.047, -0.045, 0.645), (0.55, -1.0, 0.2), (0.0125, 0.0034), 0, 0.0)]
    for at, way, half, turn, bend in marks:
        mark = sh.oval(at, way, half, turn=turn, soft=0.42, bend=bend)
        sh.tint(mark, GLOSS, 0.88)
        if glow:
            sh.add_glow(mark, (0.30, 0.36, 0.42))
    if glow:  # the light it holds: soft in the day, there when the sun is gone
        sh.add_glow(line, (0.006, 0.10, 0.17))
        sh.add_glow(lines, (0.003, 0.045, 0.085))


# ---- 3. hard parts ---------------------------------------------------------------------------
def on_face(bvh, a: float, b: float) -> tuple:
    """Where a line from FACE meets the skin, a across (to its own left) and b up for every 1 forward: (point, normal)."""
    return k.surface(bvh, FACE, Vector((a, -1.0, b)))


def build_face(body, mats: dict) -> tuple:
    """(its face's parts by the bone each rides, where each bone sits and which way it faces). Big shiny brown eyes set wide apart
    and a small closed smile; and what it changes them for in a move, kept SUNK under the skin until then (act_face):
    eyes squeezed shut, brows and a wide open mouth."""
    bvh = k.body_bvh(body)
    parts, seats = {}, {}
    for s, side_ in ((1, "L"), (-1, "R")):
        way = k.mirror(EYE_WAY, s)
        parts[f"eye.{side_}"] = k.cartoon_eye(bvh, FACE, way, mats, s, size=EYE_SIZE, lid_width=0.006, white=EYE_WHITE, iris_share=(0.86, 0.92), look=(-0.06, 0.05))
        seats[f"eye.{side_}"] = k.surface(bvh, FACE, way)
        # squeezed shut: one stroke bent like an arrowhead, its point towards the nose
        a0, b0 = s * EYE_WAY.x, EYE_WAY.z - 0.01
        path = []
        for i in range(15):
            t = i / 7 - 1.0  # -1 its lower end, 0 its point, 1 its upper end
            path.append((a0 + s * 0.17 * (math.sqrt(t * t + 0.02) - 0.5), b0 + 0.13 * t))
        line = [q + n * 0.0015 for q, n in (on_face(bvh, *q) for q in path)]
        parts[f"shut.{side_}"] = [inked(f"Shut{side_}", k.tube(line, [0.0092 * (1 - (i / 7 - 1) ** 4 * 0.75) for i in range(15)], 6), INK, mats, f"{k.side(s)} eye", "Eyes")]
        seats[f"shut.{side_}"] = on_face(bvh, a0, b0)
        # a brow over the eye, low and thick at its inner end
        brow = [q + n * 0.0015 for q, n in (on_face(bvh, a0 + s * (-0.17 + 0.34 * i / 12), EYE_WAY.z + 0.385 + 0.035 * math.sin(math.pi * i / 12)) for i in range(13))]
        parts[f"brow.{side_}"] = [inked(f"Brow{side_}", k.tube(brow, [0.0088 * (1 - 0.55 * i / 12) * max(0.2, math.sin(math.pi * (i + 0.6) / 13.2)) ** 0.4 for i in range(13)], 6), INK, mats, f"{k.side(s)} eye", "Eyes")]
        seats[f"brow.{side_}"] = on_face(bvh, a0, EYE_WAY.z + 0.385)
    angles = [math.radians(-68 + i * 136 / 24) for i in range(25)]
    smile = [Vector((0.165 * math.sin(a), -1, -0.135 - 0.14 * math.cos(a))) for a in angles]
    radii = [0.0066 * max(0.012, math.sin(math.pi * i / 24)) ** 0.55 for i in range(25)]  # tapering to its ends
    parts["smile"] = [inked("Smile", k.tube(k.curve_on(bvh, FACE, smile, lift=0.0002), radii, 8), INK, mats, "Mouth")]
    seats["smile"] = on_face(bvh, 0.0, -0.24)
    parts["shout"] = [open_mouth(bvh, mats)]
    seats["shout"] = on_face(bvh, 0.0, -0.235)
    for bone in ("shut.L", "shut.R", "brow.L", "brow.R", "shout"):
        for ob in parts[bone]:
            for v in ob.data.vertices:
                v.co -= seats[bone][1] * SUNK
    return parts, seats


def inked(name: str, bm, colour, mats: dict, label: str, group: str = ""):
    return k.part(name, bm, mats["M_Face"], smooth=True, label=label, group=group, colours={v: colour for v in bm.verts})


def open_mouth(bvh, mats: dict):
    """A happy open mouth laid on the skin: flat on top, round below, dark inside with a tongue, a dark line round it."""
    segs, colours = 26, {}
    bm = bmesh.new()

    def spot(t: float, r: float, lift: float) -> Vector:
        x, y = math.cos(t), math.sin(t)
        q, n = on_face(bvh, 0.155 * r * x, -0.215 + r * (0.045 * y if y > 0 else 0.165 * y))
        return q + n * lift

    def ring(r: float, lift: float, colour) -> list:
        out = []
        for i in range(segs):
            t = math.tau * i / segs
            v = bm.verts.new(spot(t, r, lift))
            tongue = colour is None and r * math.sin(t) < -0.42 + 0.2 * (r * math.cos(t)) ** 2
            colours[v] = colour or (TONGUE if tongue else MOUTH)
            out.append(v)
        return out

    rows = [ring(0.3, 0.0022, None), ring(0.55, 0.0024, None), ring(0.86, 0.0026, None), ring(0.90, 0.0034, INK), ring(1.0, 0.0032, INK), ring(1.03, -0.006, INK)]
    front, back = bm.verts.new(spot(0.0, 0.0, 0.0022)), bm.verts.new(spot(0.0, 0.0, -0.016))
    colours[front], colours[back] = MOUTH, INK
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((front, rows[0][i], rows[0][j]))
        bm.faces.new((back, rows[-1][j], rows[-1][i]))
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[i], b[i], b[j], a[j]))
    return k.part("Shout", bm, mats["M_Face"], smooth=True, label="Mouth", colours=colours)


def up_the_wall(p: np.ndarray) -> tuple:
    """(angle round the splash, how far up its wall: 0 at its foot, 1 at its lip, more on a finger) of each point."""
    theta = np.arctan2(p[:, 0], -p[:, 1])
    (_, low), _, (_, high) = wall_at(theta)
    return theta, (p[:, 2] - low) / (high - low)


def ease(lo: float, hi: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def scatter(cell: np.ndarray, salt: float) -> np.ndarray:
    """A steady random number, 0 to 1, for each whole-numbered cell."""
    return np.modf(np.abs(np.sin(cell @ np.array([127.1, 311.7, 74.7]) + salt) * 43758.5453))[0]


def cloudy(q: np.ndarray, salt: float = 0.0) -> np.ndarray:
    """Soft noise, 0 to 1, in three sizes."""
    total = np.zeros(len(q))
    for i, share in enumerate((0.57, 0.29, 0.14)):
        x = q * 2.0 ** i + 11.3 * i
        base = np.floor(x)
        f = x - base
        f = f * f * (3 - 2 * f)
        for corner in np.ndindex(2, 2, 2):
            c = np.array(corner)
            total += share * scatter(base + c, salt) * np.prod(np.where(c == 1, f, 1 - f), axis=1)
    return total


def specks(p: np.ndarray, size: float, keep: float, salt: float) -> np.ndarray:
    """Little round bubbles, one in some of the cells `size` metres wide (the share `keep`), 1 inside each."""
    base = np.floor(p / size)
    out = np.zeros(len(p))
    for corner in np.ndindex(3, 3, 3):
        cell = base + np.array(corner) - 1
        at = (cell + 0.2 + 0.6 * np.stack([scatter(cell, salt + j) for j in (1.0, 2.0, 3.0)], axis=1)) * size
        r = size * (0.10 + 0.17 * scatter(cell, salt + 4.0))
        here = scatter(cell, salt + 5.0) < keep
        out = np.maximum(out, np.where(here, ease(1.15, 0.85, np.linalg.norm(p - at, axis=1) / r), 0.0))
    return out


def splash_paint(p: np.ndarray) -> np.ndarray:
    """The splash's colour (linear) at points on it: clear and deep at its foot, paler as it thins, a broken line of foam along
    its crest with bubbles under it, a bright edge where it lies on the skin, light caught in every bead."""
    theta, u = up_the_wall(p)
    rho = np.hypot(p[:, 0], p[:, 1])
    foot, bend, lip = wall_at(theta)
    t = np.clip(u, 0.0, 1.0)
    outside = ease(-0.004, 0.004, rho - ((1 - t) ** 2 * foot[0] + 2 * t * (1 - t) * bend[0] + t * t * lip[0]))
    slow, fine = cloudy(p * 11.0), cloudy(p * 30.0, 5.0)
    off = drop(p)

    def mix(c: np.ndarray, to: tuple, much: np.ndarray) -> np.ndarray:
        return c + (np.array(to) - c) * np.clip(much, 0.0, 1.0)[:, None]

    c = np.tile(np.array(SPLASH_DEEP), (len(p), 1))
    c = mix(c, SPLASH, ease(-0.05, 0.5, u + 0.35 * (slow - 0.5)))
    c = mix(c, SPLASH_PALE, 0.7 * ease(0.62, 1.05, u + 0.25 * (slow - 0.5)))
    web = ease(0.055, 0.015, np.abs(cloudy(p * np.array([15.0, 15.0, 11.0]), 9.0) - 0.5))  # lines of light in the water
    c = mix(c, SPLASH_PALE, 0.55 * web * ease(1.0, 0.6, u) * ease(-0.3, 0.1, u))
    c = mix(c, SPLASH_DEEP, 0.75 * (1 - outside) * ease(0.055, 0.012, off))  # deep down in the hollow round the point
    c = mix(c, SPLASH_PALE, 0.85 * ease(0.0075, 0.0025, off) * ease(0.3, 0.1, u) * outside)  # its edge on the skin
    crest = ease(0.86, 0.95, u + 0.30 * (slow - 0.5) + 0.16 * (fine - 0.5)) * ease(1.75, 1.25, u + 0.4 * (fine - 0.5))
    c = mix(c, FOAM, 0.95 * crest)
    c = mix(c, FOAM, 0.9 * specks(p, 0.019, 0.55, 1.0) * ease(0.2, 0.55, u) * ease(1.5, 1.2, u))
    c = mix(c, FOAM, 0.8 * specks(p, 0.0105, 0.5, 2.0) * ease(0.5, 0.8, u + 0.3 * (slow - 0.5)) * ease(1.3, 1.1, u))
    for deg, at, long_, wide in ((-27, 0.50, 0.24, 0.045), (-20.5, 0.30, 0.07, 0.035), (50, 0.52, 0.20, 0.040), (-88, 0.45, 0.22, 0.045), (118, 0.5, 0.2, 0.045), (172, 0.46, 0.2, 0.045)):  # glints
        d = np.hypot(((theta - math.radians(deg) + math.pi) % math.tau - math.pi + 0.22 * (u - at)) / wide, (u - at) / long_)
        c = mix(c, (0.9, 0.98, 1.0), 0.85 * ease(1.0, 0.72, d) * outside)
    for middle, r in beads():
        way = (p - np.array(tuple(middle))) / r
        near = ease(1.35, 1.1, np.linalg.norm(way, axis=1))
        c = mix(c, SPLASH, near * 0.75)
        c = mix(c, SPLASH_PALE, near * ease(-0.2, -0.8, way[:, 2]))  # light gathers low in it
        c = mix(c, (0.95, 0.99, 1.0), near * ease(0.86, 0.93, way @ np.array([-0.42, -0.55, 0.722])))
    return c


def paint_splash(ob: bpy.types.Object, mats: dict, blend_dir: str, size: int) -> None:
    """Gives the splash a picture of its own (`driplet-splash`): each of its pixels asks splash_paint for its colour at its place
    in space, so the foam's edge stays crisp and no seam shows, however few triangles lie under it."""
    bpy.context.view_layer.update()  # parts have been made and removed: the kit walks the layer's objects
    k.uv_unwrap(ob)
    me = ob.data
    me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    uv = np.empty(len(me.loops) * 2)
    me.uv_layers.active.data.foreach_get("uv", uv)
    co, uv = co.reshape(-1, 3), uv.reshape(-1, 2) * size - 0.5
    place, full = np.zeros((size, size, 3)), np.zeros((size, size), dtype=bool)
    for tri in me.loop_triangles:
        a, b, c = uv[list(tri.loops)]
        lo = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1, 0)
        hi = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2, size)
        x, y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1]))
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9:
            continue
        v = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / area
        z = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / area
        inside = (v > -0.02) & (z > -0.02) & (v + z < 1.02)
        p0, p1, p2 = co[list(tri.vertices)]
        place[y[inside], x[inside]] = (p0 + v[..., None] * (p1 - p0) + z[..., None] * (p2 - p0))[inside]
        full[y[inside], x[inside]] = True
    picture = np.zeros((size, size, 3))
    picture[full] = splash_paint(towards(splash_field, place[full]))
    for _ in range(10):  # its colours run on past every island's edge
        total, count = np.zeros_like(picture), np.zeros((size, size))
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            there = np.roll(full, step, axis)
            total += np.roll(picture, step, axis) * there[..., None]
            count += there
        new = ~full & (count > 0)
        picture[new] = total[new] / count[new][:, None]
        full |= new
    picture[~full] = SPLASH
    srgb = np.where(picture <= 0.0031308, picture * 12.92, 1.055 * np.maximum(picture, 1e-6) ** (1 / 2.4) - 0.055)
    img = bpy.data.images.new(f"{TITAN_ID}-splash", size, size, alpha=False)
    img.pixels.foreach_set(np.concatenate([srgb, np.ones((size, size, 1))], axis=2).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(os.path.abspath(blend_dir), img.name + ".png")
    img.file_format = "PNG"
    os.makedirs(blend_dir, exist_ok=True)
    img.save()
    tree = mats["M_Splash"].node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Emission Color"].default_value = (*SPLASH_GLOW, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 1.0


def beads() -> list:
    """The middle and the radius of each finger's bead."""
    return [(finger_path(f)[-1], f[5]) for f in FINGERS]


def build_splash(mats: dict, blend_dir: str, size: int) -> tuple:
    """(the splash, its loose drops). The splash is one closed skin with a picture of its own, small bubbles and gold sparkles half sunk in it."""
    m = {"label": "Splash crown", "smooth": True}
    ob = skin_of("SplashSkin", splash_field, (-0.38, -0.33, 0.39), (0.38, 0.33, 0.79), CELL_SPLASH, settle=6)
    k.decimate(ob, TRIS_SPLASH)
    bvh = k.body_bvh(ob)

    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bpy.data.objects.remove(ob)
    parts = [k.part("Splash", bm, mats["M_Splash"], colours={v: (1.0, 1.0, 1.0) for v in bm.verts}, **m)]
    paint_splash(parts[0], mats, blend_dir, size)
    true_normals(parts[0].data, splash_field)

    def on_wall(deg: float, u: float) -> tuple:
        """Where a line from outside, at a height up the wall, first meets it: (point, normal)."""
        theta = math.radians(deg)
        (_, low), _, (_, high) = wall_at(np.array([theta]))
        start = round_the_axis(theta, 0.5, float(low[0]) + u * float(high[0] - low[0]))
        hit, nrm, _, _ = bvh.ray_cast(start, -round_the_axis(theta, 1.0, 0.0))
        return hit, nrm

    for i in range(16):  # bubbles, more of them towards the crest
        at, nrm = on_wall(360 * ((i * 0.618034) % 1.0), 0.1 + 0.75 * ((i * 0.754878) % 1.0) ** 0.8)
        r = 0.0024 + 0.0036 * ((i * 0.41) % 1.0) ** 2
        bm = k.ellipsoid(at - nrm * r * 0.3, Vector((r, r, r)), (8, 5))
        parts.append(k.part(f"SplashBubble{i}", bm, mats["M_Foam"], colours={v: FOAM for v in bm.verts}, **m))
    for j, (deg, u, size) in enumerate([(19, 0.42, 0.032), (-53, 0.52, 0.021), (147, 0.45, 0.024), (-117, 0.5, 0.018)]):
        at, nrm = on_wall(deg, u)
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        across = up.cross(nrm)
        star = bmesh.new()
        rim = []
        for i in range(8):  # its points lie along the wall, however it bends
            a, r = math.pi * i / 4, size * (0.27 if i % 2 else 1.0)
            spot = at + across * (0.8 * r * math.cos(a)) + up * (r * math.sin(a))
            hit, hn, _, _ = bvh.find_nearest(spot)
            rim.append(star.verts.new(hit + hn * 0.0012))
        front, back = star.verts.new(at + nrm * size * 0.2), star.verts.new(at - nrm * size * 0.55)
        for i in range(8):
            star.faces.new((front, rim[i - 1], rim[i]))
            star.faces.new((back, rim[i], rim[i - 1]))
        parts.append(k.part(f"SplashSparkle{j}", star, mats["M_Sparkle"], **m))

    drops = []
    for i, (at, r) in enumerate(beads()):
        bm = k.ellipsoid(at, Vector((1, 1, 1)) * (r - 0.004), (10, 7))
        colours = {v: tuple(Vector(SPLASH).lerp(Vector(FOAM), 0.8 * k.smoothstep(-0.2, 0.9, (v.co.z - at.z) / r))) for v in bm.verts}
        drops.append(k.part(f"Drop{i}", bm, mats["M_Foam"], colours=colours, smooth=True, label="Splash drops"))
    return parts, drops


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0, 0.12), (0, 0, 0.2), (0, 0, 0.32), (0, 0, 0.44), (0, 0, 0.52), (0.013, 0.012, 0.62)]
GROUND = 0.04
FLOOR = 0.02
SIDES = {"F": 0.0, "L": 90.0, "B": 180.0, "R": -90.0}  # the splash's four bones, degrees round


SUNK = 0.090  # how deep under the skin the squeezed eyes and the open mouth wait (m)
FACE_AT = Vector((0.0, -0.24, 0.29))  # the face rides the skin here


def bones(seats: dict) -> tuple:
    """(the bones, the legs' names). seats: build_face's, a bone each, standing up along the skin on the face's own bone."""
    extra = [("tip", SPINE[-1], (0.05, 0.046, 0.78), "head"), ("face", tuple(FACE_AT), tuple(FACE_AT + Vector((0, 0, 0.05))), "spine")]
    for name, (at, nrm) in seats.items():
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        extra.append((name, tuple(at), tuple(at + up * 0.03), "face"))
    for name, deg in SIDES.items():
        theta = np.array([math.radians(deg)])
        foot, _, lip = wall_at(theta)
        extra.append((f"splash.{name}", tuple(round_the_axis(theta[0], foot[0][0], foot[1][0])), tuple(round_the_axis(theta[0], lip[0][0], lip[1][0])), "head"))
    for i, (at, _) in enumerate(beads()):
        extra.append((f"drop.{i}", tuple(at), tuple(at + Vector((0, 0, 0.03))), "root"))
    specs, legs = k.biped_bones(SPINE, ARM, LEG, extra=extra)
    specs = [(n, a, b, "jelly") if n == "spine" else (n, a, b, p) for n, a, b, p in specs]
    at = next(i for i, spec in enumerate(specs) if spec[0] == "spine")
    specs.insert(at, ("jelly", (0, 0, 0.065), (0, 0, 0.165), "hips"))  # the whole drop squashes on it; the legs do not
    return specs, legs


def splash_weights(co) -> dict:
    """The splash rides the head at its foot and, higher up, the two of its four bones it stands between."""
    theta, u = (float(c[0]) for c in up_the_wall(np.array([tuple(co)])))
    loose = k.smoothstep(0.05, 1.1, u)
    out = {"head": 1.0 - loose}
    for name, deg in SIDES.items():
        d = abs((theta - math.radians(deg) + math.pi) % math.tau - math.pi)
        if d < math.pi / 2:
            out[f"splash.{name}"] = loose * math.cos(d) ** 2
    return {b: x for b, x in out.items() if x > 0.004}


def free_the_belly(body) -> None:
    """The heat weights let the legs and the flippers drag the round drop's own skin about, which folds it: that skin
    goes back to the drop, all but the seam."""
    groups = body.vertex_groups
    names = {g.index: g.name for g in groups}
    p = np.array([tuple(v.co) for v in body.data.vertices])
    on_drop = ease(0.020, 0.003, drop(p))
    for v, share in zip(body.data.vertices, on_drop):
        for g in list(v.groups):
            name = names[g.group]
            limb = name.split(".")[0]
            if limb in ("thigh", "shin", "foot", "upperarm", "forearm", "hand") and share > 0.0:
                much = share * (1.0 if limb in ("thigh", "shin", "foot") else 0.75) * g.weight
                left = g.weight - much
                groups[g.group].add([v.index], left, "REPLACE")
                groups["jelly" if limb in ("thigh", "shin", "foot") else "spine"].add([v.index], much, "ADD")


def ride_splash(parts: list) -> None:
    for ob in parts:
        if ob.name.startswith("Splash") and ob.name != "Splash":  # a bubble or a sparkle never bends
            middle = sum((v.co for v in ob.data.vertices), Vector()) / len(ob.data.vertices)
            k.ride(ob, splash_weights(middle))
            continue
        groups = {}
        for v in ob.data.vertices:
            for bone, x in splash_weights(v.co).items():
                if bone not in groups:
                    groups[bone] = ob.vertex_groups.new(name=bone)
                groups[bone].add([v.index], x, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
def splash_pose(open_: float, side: float = 0.0, front: float = 0.0) -> dict:
    """The splash's four bones: spread open by `open_` degrees, swung `side` to its own left and `front` forward."""
    return {"splash.L": (front, open_ + side, 0), "splash.R": (front, -open_ + side, 0), "splash.F": (open_ + front, side, 0), "splash.B": (-open_ + front, side, 0)}


IDLE_FRAMES = 120


def swell(t: float, a: float, b: float, c: float, d: float) -> float:
    """0, up to 1 from a to b, held, and back to 0 from c to d."""
    return k.smoothstep(a, b, t) * k.smoothstep(d, c, t)


def idle_pose(t: float) -> tuple:
    """Two slow breaths of a jelly, a good look to one side and to the other, then a happy wobble with its flippers out
    that shakes two drops loose; the point and the splash follow late."""
    wv = 2 * math.pi * t
    b = 2 * wv  # the breath
    look = 1.0 * swell(t, 0.08, 0.20, 0.32, 0.44) - 0.85 * swell(t, 0.42, 0.54, 0.64, 0.76)  # to one side, holds, to the other
    u = min(1.0, max(0.0, (t - 0.77) / 0.23))
    joy = math.sin(6 * math.pi * u) * (1 - u) * min(1.0, 6 * u)  # then a happy wobble
    late = math.sin(6 * math.pi * u - 1.1) * (1 - u) * min(1.0, 3 * u) if 0 < u < 1 else 0.0
    flap = 44 * math.sin(math.pi * u) * (0.6 + 0.4 * math.sin(6 * math.pi * u))
    rot = {
        "spine": (1.2 * math.sin(b + 0.5) - 2.0 * abs(look), 2.2 * math.sin(wv) + 2.5 * look, 10.0 * look),
        "chest": (-1.2 * math.sin(b + 1.0), -2.4 * math.sin(wv - 0.5) + 2.0 * look, 6.0 * look),
        "head": (1.6 * math.sin(b - 0.8), 2.6 * math.sin(wv - 0.9), 0),
        "tip": (4.0 * math.sin(b - 1.5) + 14 * late, 7.0 * math.sin(wv - 1.4) + 2.0 * math.sin(b - 1.0), 0),
        "upperarm.L": (3 * math.sin(b - 0.8), -5 + 6 * math.sin(b - 1.0) - flap, 0), "upperarm.R": (3 * math.sin(b - 0.9), 5 - 6 * math.sin(b - 1.1) + flap, 0),
        "forearm.L": (0, 5 * math.sin(b - 1.7), 0), "forearm.R": (0, -5 * math.sin(b - 1.8), 0),
    }
    rot.update(splash_pose(2.5 * math.sin(b - 1.2) - 22 * late, side=2.5 * math.sin(wv - 1.7), front=1.5 * math.sin(b - 2.2)))
    return rot, {"hips": (0.006 * math.sin(wv), 0, -0.003 * (1 - math.cos(b)) / 2)}, {"jelly": 1.0 + 0.03 * math.cos(b) - 0.19 * joy}


ATTACK_FRAMES = 40
ATTACK_KEYS = [  # sink and spread; spring up and forward; the water leaves; land in a squash; wobble home
    (0, {}, {}, {}),
    (8, {"spine": (-9, 0, 0), "chest": (-6, 0, 0), "upperarm.L": (38, 12, 10), "upperarm.R": (38, -12, -10), "forearm.L": (14, 0, 0), "forearm.R": (14, 0, 0),
         **splash_pose(17, front=-9)}, {"hips": (0, 0.012, -0.014)}, {"jelly": 0.74}),
    (12, {"spine": (4, 0, 0), "chest": (3, 0, 0), "upperarm.L": (-35, 8, 0), "upperarm.R": (-35, -8, 0), **splash_pose(-7, front=-12)},
     {"hips": (0, -0.004, -0.003)}, {"jelly": 1.2}),
    (16, {"spine": (13, 0, 0), "chest": (7, 0, 0), "upperarm.L": (-92, -8, -14), "upperarm.R": (-92, 8, 14), "forearm.L": (-16, 0, 0), "forearm.R": (-16, 0, 0),
          **splash_pose(3, front=13)}, {"hips": (0, -0.018, 0)}, {"jelly": 1.13}),
    (21, {"spine": (12, 0, 0), "chest": (6, 0, 0), "upperarm.L": (-84, -14, -12), "upperarm.R": (-84, 14, 12), **splash_pose(0, front=11)},
     {"hips": (0, -0.016, 0)}, {"jelly": 1.06}),
    (24, {"spine": (3, 0, 0), "chest": (2, 0, 0), "upperarm.L": (-14, -28, 0), "upperarm.R": (-14, 28, 0), **splash_pose(20, front=3)},
     {"hips": (0, -0.006, -0.014)}, {"jelly": 0.77}),
    (29, {"spine": (-3, 0, 0), "chest": (-2, 0, 0), "upperarm.L": (8, 4, 0), "upperarm.R": (8, -4, 0), **splash_pose(-8, front=-4)},
     {"hips": (0, 0, 0.002)}, {"jelly": 1.09}),
    (34, {"spine": (1, 0, 0), "upperarm.L": (-3, -3, 0), "upperarm.R": (-3, 3, 0), **splash_pose(5)}, {"hips": (0, 0, -0.003)}, {"jelly": 0.96}),
    (40, {}, {}, {}),
]
HIT_FRAMES = 31
HIT_KEYS = [  # knocked back and flat (not sooner: the game blends a move in over 9 frames), up in a stretch, two wobbles
    (0, {}, {}, {}),
    (5, {"spine": (-12, 0, 8), "chest": (-6, 0, 5), "upperarm.L": (-28, -34, 0), "upperarm.R": (-28, 34, 0), **splash_pose(19, front=12)},
     {"hips": (0, 0.014, -0.014)}, {"jelly": 0.74}),
    (11, {"spine": (-5, 0, -3), "chest": (-2, 0, -2), "upperarm.L": (-10, -20, 0), "upperarm.R": (-10, 20, 0), **splash_pose(5, front=-3)},
     {"hips": (0, 0.012, 0.002)}, {"jelly": 1.09}),
    (16, {"spine": (5, 0, 2), "chest": (3, 0, 0), "upperarm.L": (6, 5, 0), "upperarm.R": (6, -5, 0), **splash_pose(8, front=5)},
     {"hips": (0, 0.004, -0.006)}, {"jelly": 0.91}),
    (22, {"spine": (-2, 0, -1), "upperarm.L": (-2, -3, 0), "upperarm.R": (-2, 3, 0), **splash_pose(-4)}, {"hips": (0, 0.001, 0.001)}, {"jelly": 1.05}),
    (31, {}, {}, {}),
]
LOOSE = {"head": (2, 0.4, 0.6), "tip": (4, 0.5, 1.2)}  # what follows the spine: frames late, share of its lean, of its turn


HOP = (11, 21, 0.1)  # the attack leaves the ground at a frame, is back on it at another, and is this high between (m)


def keyed_move(keys: list, frames: int, hop: tuple | None = None):
    """The key poses as a smooth move, sampled on every frame, the loose parts following late. A `hop` is thrown on
    top of them: a real arc (a curve through poses would drag the feet off the ground), the feet tucked up in it."""
    def pose(t: float) -> tuple:
        rot, loc, scale = k.keyed(keys, t * frames)
        rot = k.follow(rot, keys, t * frames, "spine", LOOSE)
        if hop:
            u = min(1.0, max(0.0, (t * frames - hop[0]) / (hop[1] - hop[0])))
            up = 4.0 * u * (1.0 - u)
            x, y, z = loc["hips"]
            loc["hips"] = (x, y, z + hop[2] * up)
            tuck = min(1.0, 2.2 * up)  # at once: a foot still near the ground counts as standing (k.plant_feet)
            for side_ in "LR":
                rot[f"thigh.{side_}"], rot[f"shin.{side_}"], rot[f"foot.{side_}"] = (-26 * tuck, 0, 0), (44 * tuck, 0, 0), (-45 * tuck, 0, 0)
        return rot, loc, scale
    return k.sampled(pose, frames)


WALK_FRAMES = 22


def walk_pose(t: float) -> tuple:
    """A bouncy waddle: short steps, the whole drop rolling over the standing foot and squashing as each
    foot lands, flippers out for balance, the point and the splash swinging after it."""
    rot, loc, scale = k.biped_walk(t, swing=33, fold=66, bob=0.016, sink=0.0, arm_swing=20, sway=0.034)
    wv = 2 * math.pi * t
    rot["hips"] = (0, -12.0 * math.cos(wv), rot["hips"][2])  # over the standing foot: the other hip comes up with its foot
    rot["spine"] = (2, 2.0 * math.cos(wv - 0.2), rot["spine"][2])
    rot["chest"] = (rot["chest"][0], 3.0 * math.cos(wv - 0.4), rot["chest"][2])
    rot["head"] = (rot["head"][0], 4.0 * math.cos(wv - 0.6), rot["head"][2])
    rot["tip"] = (3 * math.cos(2 * wv - 1.6), 11.0 * math.cos(wv - 1.1), 0)
    flap = 9 * math.cos(2 * wv - 0.7)
    rot["upperarm.L"] = (rot["upperarm.L"][0], -16 + flap, 0)
    rot["upperarm.R"] = (rot["upperarm.R"][0], 16 - flap, 0)
    rot.update(splash_pose(4 - 6 * math.cos(2 * wv - 0.5), side=6 * math.cos(wv - 0.9)))
    scale["jelly"] = 1.0 + 0.05 * math.cos(2 * wv + 0.2)
    return rot, loc, scale


FALL = -4.6  # m/s2: a little slower than real, to be seen
HIDDEN = 0.7  # a drop's size while it rests inside its bead (and all through idle: a move may start at any moment)
# Each clip's throws: (drop, the frame it leaves, its speed in m/s to its own left, back and up).
THROWS = {
    "idle": [(2, 98, (0.02, 0.0, 0.66)), (0, 99, (-0.02, 0.0, 0.60))],
    "attack": [(0, 14, (0.22, -2.9, 0.62)), (2, 14, (-0.24, -2.95, 0.58)), (1, 15, (0.10, -3.1, 0.50)), (3, 15, (-0.22, -2.8, 0.52)), (4, 16, (-0.16, -2.75, 0.72)),
               (5, 16, (0.16, -2.8, 0.68))],  # all to one spot in front of it: a jet, not a spray
    "hit": [(0, 4, (-1.15, 0.65, 0.85)), (1, 5, (-1.0, -0.65, 0.9)), (2, 4, (1.2, 0.6, 0.8)), (3, 5, (1.25, -0.4, 0.6)), (4, 4, (0.6, 1.3, 0.9)), (5, 4, (-0.55, 1.35, 0.85))],
    "walk": [],
}
REFILL = 5  # the last frames of a throw: gone, back in its bead, growing


def fly_drops(rig) -> None:
    """Keys every drop on every frame. Resting, it sits inside its bead however the splash bends; thrown, it flies
    a real arc and is gone where it lands (idle's hop falls back into its bead), then fills up again inside it."""
    scene, bones_ = bpy.context.scene, rig.pose.bones
    rides = [(at, splash_weights(at)) for at, _ in beads()]
    for clip, throws in THROWS.items():
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        home = []
        for f in range(last + 1):
            scene.frame_set(f)
            turned = {b: bones_[b].matrix @ rig.data.bones[b].matrix_local.inverted() for b in {b for _, ride in rides for b in ride}}
            home.append([sum(((turned[b] @ at) * x for b, x in ride.items()), Vector()) / sum(ride.values()) for at, ride in rides])
        for i in range(len(rides)):
            place, streak = [(home[f][i], HIDDEN) for f in range(last + 1)], {}
            for _, start, speed in (th for th in throws if th[0] == i):
                here, gone = home[start][i], None
                for f in range(start, last + 1):
                    t = (f - start) / 30.0
                    at = here + Vector(speed) * t + Vector((0, 0, FALL / 2 * t * t))
                    if clip == "idle":
                        if t > 0 and at.z < home[f][i].z:  # back in
                            break
                        place[f] = (Vector((home[f][i].x, home[f][i].y, at.z)), HIDDEN)
                        continue
                    if gone is None and (at.z < 0.03 or f >= last - 2 * REFILL):
                        gone, spot = f, Vector((at.x, at.y, max(0.03, at.z)))
                    if gone is None:
                        place[f] = (at, min(1.05, HIDDEN + 0.2 * (f - start)))
                        streak[f] = Vector(speed) + Vector((0, 0, FALL * t))
                    elif f - gone < 3:
                        place[f] = (spot, (1.0, 0.4, 0.02)[f - gone])
                    else:  # a speck, too small to see, on its way home; then it fills up
                        place[f] = (home[f][i], max(0.02, HIDDEN * k.smoothstep(gone + 3, gone + 3 + REFILL, f)))
            pb = bones_[f"drop.{i}"]
            rest = pb.bone.matrix_local
            for f, (at, size) in enumerate(place):
                pb.location = rest.to_quaternion().inverted() @ (at - rest.translation)
                fast = streak.get(f, Vector((0, 0, 0)))
                long_ = 1.0 + 0.24 * min(3.2, fast.length)  # drawn out along its way (the bone's y), as thin as that takes
                pb.scale = (size * long_ ** -0.5, size * long_, size * long_ ** -0.5)
                turn = Vector((0, 0, 1)).rotation_difference(fast) if fast.length > 0 else Quaternion()
                pb.rotation_quaternion = rest.to_quaternion().inverted() @ turn @ rest.to_quaternion()
                for path in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(path, frame=f, group=pb.name)


# What its face does in a move: (from, to, eyes, how tall they are, how far their inner corners tip down in degrees, mouth, its size,
# its brows' tip: down at the nose is +, None for no brows).
# Eyes: "open" or "shut" (squeezed); mouth: "smile" or "shout" (open). Between them: open eyes and the smile.
LOOKS = {
    "attack": [(3, 6, "open", 0.85, 8, "smile", 1.0, None), (6, 12, "open", 0.80, 11, "smile", 1.0, 20), (12, 25, "open", 0.95, 9, "shout", 1.4, 20),
               (25, 28, "open", 1.0, 0, "shout", 0.8, None)],
    "hit": [(2, 5, "open", 0.55, 0, "smile", 0.8, None), (5, 19, "shut", 1.0, 0, "shout", 0.8, -20), (19, 21, "open", 0.45, 0, "shout", 0.55, -20), (21, 23, "open", 0.85, 0, "smile", 0.9, None)],
}
AWAY = 0.2  # the size of a part of the face while it is under the skin
BLEND_IN = 9  # frames: the game fades a move in from the one before it (TitanModel.BLEND)


def act_face(rig, body, seats: dict) -> None:
    """Keys the face on every frame: its bone follows the skin it lies on (which bends with several bones), the parts a look needs
    come up out of the skin and the ones it does not need go under it, small, within one frame."""
    kd = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    ride = k.weights_of(body, kd, FACE_AT)
    posed, data = rig.pose.bones, rig.data.bones
    face, rest = posed["face"], data["face"].matrix_local
    carried = data["face"].parent.matrix_local.inverted() @ rest
    for clip in THROWS:
        rig.animation_data.action = bpy.data.actions[clip]
        for f in range(int(rig.animation_data.action.frame_range[1]) + 1):
            bpy.context.scene.frame_set(f)
            skin = sum((posed[b].matrix @ data[b].matrix_local.inverted() * (x / sum(ride.values())) for b, x in ride.items()), Matrix() * 0.0)
            at, turn, size = ((posed["spine"].matrix @ carried).inverted() @ skin @ rest).decompose()
            face.location, face.rotation_quaternion, face.scale = at, turn, size
            look = next((x for x in LOOKS.get(clip, []) if x[0] <= f < x[1]), (0, 0, "open", 1.0, 0, "smile", 1.0, None))
            _, _, eyes, tall, angry, mouth, wide, frown = look
            share = min(1.0, max(0.5, f / BLEND_IN))  # how much of this move shows yet: what comes up goes further, to be out in time
            for bone, (_, nrm) in seats.items():
                pb = posed[bone]
                kind, side_ = (bone.split(".") + [""])[:2]
                on = kind == {"open": "eye", "shut": "shut"}[eyes] or kind == mouth or (kind == "brow" and frown is not None)
                hidden = kind in ("shut", "shout", "brow")  # those are built under the skin
                size_ = wide if kind == mouth else 1.0
                move = nrm * (SUNK / share if on and hidden else 0.0 if on or hidden else -0.03)
                pb.location = pb.bone.matrix_local.to_quaternion().inverted() @ move
                full = (1.0 - AWAY * (1.0 - share)) / share if hidden else 1.0
                pb.scale = (AWAY,) * 3 if not on else (1.0, tall, 1.0) if kind == "eye" else (size_ * full, size_ * full, full)
                tip = {"eye": angry, "brow": frown or 0}.get(kind, 0) * (1 if side_ == "L" else -1)
                local = pb.bone.matrix_local.to_quaternion()
                pb.rotation_quaternion = local.inverted() @ Quaternion(nrm, math.radians(tip)) @ local
            for pb in [face, *(posed[b] for b in seats)]:
                for path in ("location", "rotation_quaternion", "scale"):
                    pb.keyframe_insert(path, frame=f, group=pb.name)


def keep_volume(rig) -> None:
    """The jelly bone's one scale is how tall the drop stands: as it gets shorter it gets wider."""
    pb = rig.pose.bones["jelly"]
    for clip in THROWS:
        rig.animation_data.action = bpy.data.actions[clip]
        for f in range(int(rig.animation_data.action.frame_range[1]) + 1):
            bpy.context.scene.frame_set(f)
            tall = pb.scale.y
            pb.scale = (tall ** -0.5, tall, tall ** -0.5)
            pb.keyframe_insert("scale", frame=f, group=pb.name)


def clips(rig, body, legs: list, seats: dict) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES, HOP), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    keep_volume(rig)
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    fly_drops(rig)
    act_face(rig, body, seats)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials({**w.WATER_PALETTE, **PALETTE})
    body = build_body()
    splash, drops = build_splash(mats, a.blend_dir, a.texture_size // 2)
    for s in (1, -1):
        k.eye_rest(body, FACE, k.mirror(EYE_WAY, s), EYE_SIZE)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.24, ao=0.4, top=0.1, keep_paint=True, rich=0.6)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size)
    face, seats = build_face(body, mats)
    looks = [ob for obs in face.values() for ob in obs]
    print("triangles: skin", len(body.data.polygons), "face", sum(len(o.data.polygons) for o in looks), "splash", sum(len(o.data.polygons) for o in splash),
          "drops", sum(len(o.data.polygons) for o in drops))
    specs, legs = bones(seats)
    rig = k.build_rig("Driplet", specs)
    k.skin_body(body, rig)
    k.merge_groups(body, {"hips": "jelly", **{b: "spine" for b in ("face", *seats)}, **{f"splash.{n}": "head" for n in SIDES}, **{f"drop.{i}": "head" for i in range(len(drops))}})
    free_the_belly(body)
    ride_splash(splash)
    k.attach_parts(body, {**face, **{f"drop.{i}": [ob] for i, ob in enumerate(drops)}})
    clips(rig, body, legs, seats)
    k.finish(TITAN_ID, a, body, rig, looks + splash + drops)


main()
