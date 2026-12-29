"""Builds Diamond Head (the little runner with a diamond for a head, from a drawing) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_diamondhead.py -- \
      --out assets/titans/diamondhead.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From a drawing and the card: its head IS a big blue diamond, standing on its corner and as wide as its body, cut in flat facets with bright
edges; a green crystal stands on its top in a wreath of dark fur, and a green knob on each side. On the front facet two small dark
eyes and an open smile. Under it a round, fuzzy green ball of a body, dark fur on its shoulders and two dark bumps down each side;
two stout arms held out, its right one brown and its left one red, with dark mitts; two short red legs on dark feet with three
toes. 1.25 m to the tip of the crystal; front faces -Y.

The body is one skin of smooth fields (section 1); the same fields paint it (section 2) and give the weights (section 4). The
diamond, the crystal and the knobs are cut stones, painted facet by facet (section 3).
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "diamondhead"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.003, 0.012, 0.075), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.002, 0.004, 0.022), 0.3, 0.0, 0.0),
    "M_Dark": ((0.002, 0.006, 0.030), 0.6, 0.0, 0.0),
    "M_Gem": ((1.0, 1.0, 1.0), 0.15, 0.0, 0.0),  # every cut stone, painted by vertex
    "M_Mouth": ((1.0, 1.0, 1.0), 0.6, 0.0, 0.0),  # its smile, painted by vertex
    "M_Crown": ((1.0, 1.0, 1.0), 0.8, 0.0, 0.0),  # the fur round its crystal, painted by vertex
}
CELL = 0.0090  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY, TRIS_CROWN = 16800, 3600


# ---- 1. the shape, as fields -----------------------------------------------------------------
def step(a: float, b: float, x) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return np.where(r < 0.02, -min(half), (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6))


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: but for the colour of its arms it is the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


def hats(t: np.ndarray, cuts: list, names: list, soft: float) -> dict:
    """Weights along a chain: each bone its own stretch, melting into the next `soft` to either side of a joint."""
    out, before = {}, np.ones(len(t))
    for name, a in zip(names, cuts + [None]):
        go = np.zeros(len(t)) if a is None else step(a - soft, a + soft, t)
        out[name] = before * (1.0 - go)
        before = before * go
    return out


SPINE = [(0, 0.010, 0.200), (0, 0.010, 0.320), (0, 0.010, 0.440), (0, 0.010, 0.520), (0, 0.010, 0.560), (0, 0.010, 0.980)]
ARM = [(0.205, 0.000, 0.500), (0.292, -0.008, 0.482), (0.366, -0.016, 0.456), (0.424, -0.022, 0.434)]  # shoulder, elbow, wrist, tip (+X)
LEG = [(0.112, 0.010, 0.215), (0.122, -0.014, 0.130), (0.126, 0.012, 0.070), (0.132, -0.080, 0.028)]  # hip, knee, ankle, toe (+X)
BELLY_AT, BELLY_HALF = (0.0, 0.010, 0.385), (0.258, 0.236, 0.232)
NECK = [(0.0, 0.010, 0.520), (0.0, 0.010, 0.585)], [0.115, 0.090]
ARM_R = [0.058, 0.053, 0.056, 0.058]
TOES = [(0.078, -0.052, 0.036), (0.134, -0.075, 0.040), (0.190, -0.050, 0.036)]  # its three toes: (across, forward, half how wide)
NUBS = [[(0.224, -0.040, 0.366), (0.254, -0.045, 0.377), (0.284, -0.049, 0.392)], [(0.214, -0.040, 0.262), (0.243, -0.045, 0.271), (0.272, -0.049, 0.284)]]  # the bumps down its side: each a stub that ends in a blunt point


def bare(p: np.ndarray) -> np.ndarray:
    """Its body without fur and bumps, what the fur grows on."""
    return f.melt(f.melt(ball(p, BELLY_AT, BELLY_HALF), f.tube(p, *NECK, 3), 0.040), f.tube(both(p), ARM, ARM_R, 12), 0.030)


def shoulder_fur() -> list:
    """The dark fur on its left shoulder: a heap of pointed tufts, one ring over the other, that fans out over its arm, its chest and its back."""
    out = []
    for n, down, long_, wide, lift, turn in ((15, 60, 0.112, 0.031, 6, 0.0), (12, 40, 0.112, 0.031, 13, 14.0), (7, 16, 0.106, 0.030, 24, 8.0)):
        for i in range(n):
            a = 2 * math.pi * i / n + math.radians(turn)
            way = np.array((math.cos(a), math.sin(a), 0.0))
            if way[0] < (-0.25 if down > 50 else -0.62):
                continue  # none grows into its neck or lies alone on its chest
            lean = math.radians(down * (0.80 if way[0] > 0.6 else 1.0))
            at, nrm = f.onto(bare, (0.150, 0.004, 0.455), way * math.sin(lean) + np.array((0.22, 0, 1.0)) * math.cos(lean))
            out.append(f.Tuft(at + nrm * 0.004, nrm, way + np.array((0.20, 0, -0.35)), long_ * (0.80 if way[0] > 0.5 else 0.85 if abs(way[1]) > 0.6 else 1.0) * (1.0 + 0.17 * math.sin(2.9 * i + turn)), wide, 0.019, lift, 0.03, 0.14 * math.sin(2.3 * i + 0.6 + turn), 1.0))
    return out


def wreath() -> list:
    """The dark fur round the foot of its crystal: three rings of tufts, the lowest lying on the diamond, the highest standing."""
    out = []
    for n, z, reach, long_, wide, up, turn in ((11, 1.012, 0.056, 0.078, 0.031, -0.46, 0.0), (10, 1.021, 0.050, 0.080, 0.031, 0.25, 18.0), (8, 1.026, 0.040, 0.080, 0.030, 1.30, 4.0)):
        for i in range(n):
            a = math.radians(360.0 * i / n + turn)
            out_ = np.array((math.sin(a), -math.cos(a) * 0.80, 0.0))
            out.append(f.Tuft(np.array((0.0, 0.0, z)) + out_ * reach, (0, 0, 1.0), (*out_[:2], 0.0), long_ * (1.0 + 0.12 * math.sin(2.7 * i + z * 90)), wide, 0.020, math.degrees(math.atan2(up, 1.0)), 0.0, 0.12 * math.sin(1.9 * i + z * 50), 1.0))
    return out


def mat(p: np.ndarray) -> np.ndarray:
    """The thick mat of fur on both shoulders that the tufts stand on: 1.3 cm more than the bare body, as far as its fur reaches."""
    return -f.melt(-(bare(p) - 0.013), -ball(both(p), (0.165, 0.004, 0.520), (0.100, 0.138, 0.085)), 0.008)


FUR, WREATH = shoulder_fur(), wreath()


def nearest_of(p: np.ndarray, tufts: list, soft: float) -> np.ndarray:
    got = tufts[0].field(p)
    for one in tufts[1:]:
        got = f.melt(got, one.field(p), soft)
    return got


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    foot = ball(q, (0.130, 0.000, 0.042), (0.078, 0.088, 0.054))
    for x, y, r in TOES:
        foot = f.melt(foot, ball(q, (x, y, 0.036), (r, 0.056, 0.041)), 0.013)
    return {
        "belly": ball(p, BELLY_AT, BELLY_HALF), "neck": f.tube(p, *NECK, 3), "arm": f.tube(q, ARM, ARM_R, 12),
        "leg": f.tube(q, LEG[:3], [0.056, 0.050, 0.064], 8), "foot": foot, "nub": np.minimum.reduce([f.tube(q, path, [0.040, 0.037, 0.018], 5) for path in NUBS]), "fur": f.melt(nearest_of(q, FUR, 0.006), mat(p), 0.010),
    }


SOFT = {"neck": 0.040, "arm": 0.030, "leg": 0.030, "foot": 0.016, "nub": 0.012, "fur": 0.014}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("belly")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT[name])
    return -f.melt(-d, p[:, 2], 0.008)  # flat soles, their rim rounded


def crown_field(p: np.ndarray) -> np.ndarray:
    return f.melt(nearest_of(p, WREATH, 0.007), ball(p, (0.0, 0.0, 1.004), (0.082, 0.068, 0.030)), 0.014)


def skin(name: str, field, lo: tuple, hi: tuple, cell: float, tris: int) -> bpy.types.Object:
    ob = f.skin_of(name, field, lo, hi, cell, settle=6, close=True)
    k.decimate(ob, tris)
    p = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", p)
    ob.data.vertices.foreach_set("co", f.towards(field, p.reshape(-1, 3), 2).ravel())
    ob.data.update()
    return ob


def build_body() -> bpy.types.Object:
    return skin("DiamondHead", body_field, (-0.60, -0.34, -0.03), (0.60, 0.34, 0.72), CELL, TRIS_BODY)


# ---- 2. paint --------------------------------------------------------------------------------
HOLLOW, TEAL, MINT, FROTH = (np.array(x) for x in ((0.002, 0.060, 0.058), (0.008, 0.190, 0.140), (0.030, 0.400, 0.260), (0.140, 0.680, 0.440)))
UMBER, BROWN, TAN = (np.array(x) for x in ((0.024, 0.008, 0.005), (0.085, 0.032, 0.014), (0.200, 0.088, 0.042)))
BLOOD, RED, CORAL = (np.array(x) for x in ((0.120, 0.004, 0.005), (0.420, 0.017, 0.014), (0.640, 0.056, 0.036)))
NIGHT, SLATE, STEEL = (np.array(x) for x in ((0.003, 0.012, 0.018), (0.012, 0.031, 0.044), (0.042, 0.088, 0.112)))
INK, COAL, ASH = (np.array(x) for x in ((0.004, 0.005, 0.009), (0.022, 0.024, 0.034), (0.085, 0.092, 0.120)))
LINE = 0.0062  # how wide the dark lines between its parts are (m)


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def zigzag(x: np.ndarray, count: int, uneven: float = 0.35) -> np.ndarray:
    """Teeth from 0 up to about 1, one to each whole step of `x`, no two alike; after `count` of them the row is back at its first, so it closes round a limb."""
    n = np.floor(x)
    return (1.0 - 2.0 * np.abs(x - n - 0.5)) * (1.0 + uneven * np.sin(np.mod(n, count) * 2.4 + 1.0))


def fuzz(p: np.ndarray) -> np.ndarray:
    """How far out on the fuzz of its belly a point lies, -1 to 1: soft pointed rows of short fur, each lightest at its tips and no two rows alike."""
    a = np.arctan2(p[:, 0], -(p[:, 1] - BELLY_AT[1])) / (2 * math.pi)  # once round is 1
    out = np.zeros(len(p))
    for count, tall, much, turn in ((25, 0.082, 0.62, 0.0), (46, 0.047, 0.38, 0.4)):
        row = p[:, 2] / tall + 0.22 * np.sin(a * 6 * math.pi + turn) + 0.12 * np.sin(a * 14 * math.pi + 2.0 * turn)
        n = np.floor(row)
        v = row - 0.62 * zigzag(a * count + 0.37 * n + 0.25 * np.sin(n * 2.1) + turn, count, 0.5)
        v = v - np.floor(v)
        out += much * (1.0 - 2.0 * v) * step(0.0, 0.14, v)
    return out * step(0.060, 0.150, np.hypot(p[:, 0], p[:, 1] - BELLY_AT[1]))


def tufts_at(p: np.ndarray, tufts: list) -> tuple:
    """(how far along its own tuft each point is, how deep in the crease between two, which tuft)."""
    each = np.abs(np.stack([one.field(p) for one in tufts], axis=1))
    first = np.argmin(each, axis=1)
    two = np.sort(each, axis=1)
    share = np.stack([one.share(p) for one in tufts], axis=1)[np.arange(len(p)), first]
    return np.clip(share, 0.0, 1.0), step(0.0085, 0.0025, two[:, 1] - two[:, 0]), first


def furry(p: np.ndarray, tufts: list, lit: np.ndarray) -> np.ndarray:
    """The dark fur on its shoulders and round its crystal."""
    t, crease, which = tufts_at(p, tufts)
    c = tones(lit - 0.16 + 0.34 * t + 0.06 * np.sin(which * 2.3), (NIGHT, SLATE, STEEL), at=(0.24, 0.80), soft=0.14)
    return blend(c, NIGHT, 0.8 * crease * (1.0 - 0.5 * t))


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line) at points of the skin, from the parts' own fields."""
    q = both(p)
    parts = part_fields(p)
    names = list(parts)
    d = np.abs(np.stack([parts[name] for name in names], axis=1))
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner, up = order[:, 0], n[:, 2]
    on = {name: np.nonzero(owner == i)[0] for i, name in enumerate(names)}
    colour = np.zeros((len(p), 3))
    sheen = step(0.70, 0.99, n @ np.array((0.36, -0.56, 0.746)))
    lit = 0.40 + 0.30 * up + 0.06 * step(0.2, -0.9, n[:, 1]) + 0.16 * sheen

    m = np.concatenate([on["belly"], on["neck"]])
    colour[m] = tones(lit[m] + 0.02 + 0.13 * fuzz(p[m]) - 0.24 * step(0.44, 0.17, p[m, 2]), (HOLLOW, TEAL, MINT, FROTH), at=(0.14, 0.44, 0.86), soft=0.20)
    m = on["nub"]
    colour[m] = tones(lit[m] + 0.10, (NIGHT, SLATE, STEEL), at=(0.22, 0.80), soft=0.12)
    m = on["fur"]
    colour[m] = furry(q[m], FUR, lit[m])

    m = on["arm"]
    way = np.array(ARM[3]) - np.array(ARM[0])
    long_ = np.linalg.norm(way)
    along = (q[m] - np.array(ARM[0])) @ way / long_
    turn = np.arctan2(q[m, 1] - ARM[2][1], q[m, 2] - (ARM[0][2] + way[2] * along / long_)) / (2 * math.pi)
    grain = 0.10 * np.sin(turn * 50.0 + 3.0 * np.sin(along * 30.0)) + 0.14 * sheen[m]
    left = tones(lit[m] + 0.02 + grain, (BLOOD, RED, CORAL), at=(0.20, 0.82), soft=0.14)
    right = tones(lit[m] + 0.02 + grain, (UMBER, BROWN, TAN), at=(0.22, 0.72), soft=0.14)
    c = np.where((p[m, 0] > 0)[:, None], left, right)
    mitt = 0.206 - 0.028 * zigzag(turn * 7.0, 7)
    c = blend(c, tones(lit[m], (INK, COAL, ASH), at=(0.20, 0.72), soft=0.12), step(mitt - 0.002, mitt + 0.002, along))
    colour[m] = blend(c, INK, 0.7 * step(0.0045, 0.0015, np.abs(along - mitt)))

    m = np.concatenate([on["leg"], on["foot"]])  # its red fur ends in points over its dark feet
    red = tones(lit[m] + 0.08 + 0.08 * np.sin(np.arctan2(q[m, 0] - LEG[1][0], -q[m, 1]) * 9.0 + 14.0 * p[m, 2]), (BLOOD, RED, CORAL), at=(0.24, 0.80), soft=0.14)
    dark = tones(lit[m], (INK, COAL, ASH), at=(0.18, 0.74), soft=0.12)
    crease = np.min([np.abs(q[m, 0] - x) for x in CREASES], axis=0)
    dark = blend(dark, INK, 0.8 * step(0.0055, 0.0020, crease) * step(-0.020, -0.050, q[m, 1]))
    hem = 0.104 - 0.030 * zigzag(np.arctan2(q[m, 0] - LEG[2][0], -(q[m, 1] - LEG[2][1])) / (2 * math.pi) * 9.0, 9)
    colour[m] = blend(blend(dark, red, step(hem - 0.0015, hem + 0.0015, p[m, 2])), INK, 0.7 * step(0.0045, 0.0015, np.abs(p[m, 2] - hem)))

    line = step(LINE, LINE * 0.45, second - first)
    pair = {tuple(sorted((names.index(a), names.index(b)))) for a, b in (("belly", "neck"), ("leg", "foot"))}  # no line between these
    line = np.where([tuple(sorted(o)) in pair for o in order], 0.0, line)
    return np.clip(blend(colour, INK, 0.8 * line), 0.0, 1.0), line


CREASES = [(a[0] + b[0]) / 2 for a, b in zip(TOES, TOES[1:])]


# ---- 3. hard parts ---------------------------------------------------------------------------
GEM = ((0.003, 0.035, 0.330), (0.010, 0.150, 0.760), (0.030, 0.360, 0.950), (0.330, 0.740, 1.000))  # a stone's colours: its deep facets, its own, its light ones, its edges
GREEN = ((0.001, 0.060, 0.062), (0.002, 0.200, 0.170), (0.008, 0.400, 0.310), (0.130, 0.740, 0.580))
SUN = Vector((-0.30, -0.50, 0.81)).normalized()  # where the light drawn on its stones comes from
FACE_Y = -0.150  # the front facet, that its face is on
FRONT = [(0.0, FACE_Y, 0.958), (0.212, FACE_Y, 0.798), (0.0, FACE_Y, 0.584), (-0.212, FACE_Y, 0.798)]
DIAMOND = [*FRONT, (0.0, -0.028, 0.540), (0.0, 0.028, 0.540), *((s * x, y, z) for s in (1, -1) for x, y, z in (
    (0.293, 0.0, 0.806), (0.084, -0.070, 1.002), (0.084, 0.070, 1.002), (0.172, -0.045, 0.668), (0.172, 0.045, 0.668), (0.200, -0.066, 0.908), (0.165, 0.144, 0.842), (0.120, 0.134, 0.690))), (0.0, 0.190, 0.780), (0.0, 0.122, 0.945)]


def cut(corners: list, tones_: tuple, rim: float, glints: int = 0) -> tuple:
    """A cut stone round some corners: (bmesh, its colours). Flat facets, each of its own tone by the way it looks and deeper towards its
    foot, a bright rim where two meet (broadest and brightest round its front facet), and on the `glints` largest that look up a spark of
    light in the corner nearest the sun."""
    deep, own, light, edge = (Vector(c) for c in tones_)
    bm = bmesh.new()
    for c in corners:
        bm.verts.new(c)
    got = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    bmesh.ops.delete(bm, geom=[v for v in {*got["geom_interior"], *got["geom_unused"]} if isinstance(v, bmesh.types.BMVert)], context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(4), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    middle = sum((v.co for v in bm.verts), Vector()) / len(bm.verts)
    faces, corners_, front = bm.faces[:], bm.verts[:], [face for face in bm.faces if face.normal.y < -0.98]
    ahead = {v for face in front for v in face.verts}
    colours = {v: tuple(edge if v in ahead else own.lerp(edge, 0.10 + 0.45 * k.smoothstep(-0.55, 0.60, (v.co - middle).normalized().dot(SUN)))) for v in bm.verts}
    for number, face in enumerate(faces):  # its bright edges, no two quite as wide
        thin = (1.0 if face in front else 0.62) * (0.65 + 0.35 * abs(math.sin(1.9 * number + 0.4))) * min(1.0, 0.40 * face.calc_area() / face.calc_perimeter() / rim)  # a small facet gets a small one
        bmesh.ops.inset_individual(bm, faces=[face], thickness=rim * thin, use_even_offset=True)
        for v in face.verts:
            colours[v] = colours[min(corners_, key=lambda c: (c.co - v.co).length)]
        bmesh.ops.inset_individual(bm, faces=[face], thickness=rim * thin * 0.35, use_even_offset=True)
        lit = 0.78 if face in front else 0.40 + 0.52 * face.normal.dot(SUN) + 0.19 * math.sin(2.7 * number + 1.0)  # its face is light, no two of the others quite alike
        tone = deep.lerp(own, k.smoothstep(0.0, 0.42, lit)).lerp(light, k.smoothstep(0.40, 0.85, lit)).lerp(edge, 0.22 * k.smoothstep(0.82, 1.10, lit))
        low, high = min(v.co.z for v in face.verts), max(v.co.z for v in face.verts)
        for v in face.verts:
            colours[v] = tuple(tone * ((0.74 if face in front else 0.72) + (0.36 if face in front else 0.50) * (v.co.z - low) / max(high - low, 1e-6)))
    for face in sorted((face for face in faces if face not in front and 0.10 < face.normal.z < 0.90), key=lambda face: -face.calc_area())[:glints]:
        near = max(face.verts, key=lambda v: v.co.dot(SUN)).co.lerp(face.calc_center_median(), 0.22)
        spark = [bm.verts.new(near.lerp(v.co, 0.36) + face.normal * 0.0007) for v in face.verts]
        bm.faces.new(spark)
        colours.update({v: tuple(edge.lerp(Vector((1.0, 1.0, 1.0)), 0.45)) for v in spark})
    return bm, colours


def spire(foot, rows: list, tip, turn: float = 0.0) -> list:
    """The corners of a long crystal: rings of six (how high above its foot, how wide), then its tip."""
    foot = Vector(foot)
    return [foot + Vector((math.cos(a) * r, math.sin(a) * r * 0.90, z)) for z, r in rows for a in (math.radians(60 * i + turn) for i in range(6))] + [Vector(tip)]


def pebble(at, size: tuple) -> list:
    """The corners of a small cut stone."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    out = [Vector(at) + Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) for v in bm.verts]
    bm.free()
    return out


def build_stones(mats: dict) -> tuple:
    """(its diamond, its crystal and knobs, the diamond's skin to lay its face on)."""
    bm, colours = cut(DIAMOND, GEM, 0.0026, glints=4)
    bvh = BVHTree.FromBMesh(bm)
    head = [k.part("Diamond", bm, mats["M_Gem"], label="Diamond", group="Head", colours=colours)]
    bm, colours = cut(spire((0.0, 0.0, 0.985), [(0.0, 0.044), (0.120, 0.078)], (0.0, 0.0, 1.248), 30.0), GREEN, 0.0032, glints=2)
    head.append(k.part("Crystal", bm, mats["M_Gem"], label="Crystal", group="Head", colours=colours))
    for s in (1, -1):
        bm, colours = cut(pebble((0.308 * s, 0.0, 0.808), (0.059, 0.060, 0.061)), GREEN, 0.0030)
        head.append(k.part(f"Knob{s}", bm, mats["M_Gem"], label=f"{k.side(s)} knob", group="Head", colours=colours))
    return head, bvh


def build_crown(mats: dict) -> bpy.types.Object:
    """The wreath of dark fur round its crystal, a skin of its own."""
    ob = skin("Crown", crown_field, (-0.26, -0.24, 0.86), (0.26, 0.24, 1.18), 0.0058, TRIS_CROWN)
    p, n = (np.array([tuple(getattr(v, what)) for v in ob.data.vertices]) for what in ("co", "normal"))
    c = furry(p, WREATH, 0.44 + 0.30 * n[:, 2])
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bpy.data.objects.remove(ob)
    return k.part("Crown", bm, mats["M_Crown"], smooth=True, label="Fur wreath", group="Head", colours={v: tuple(np.clip(c[i], 0, 1)) for i, v in enumerate(bm.verts)})


EYE_AT, EYE_SIZE = (0.112, 0.768), (0.030, 0.035)  # its left eye on the front facet: (across, up), half sizes
MOUTH_AT = (0.0, 0.728)
MAW, MAW_TOP, LIP, TONGUE = (0.200, 0.010, 0.022), (0.075, 0.004, 0.012), (0.004, 0.012, 0.060), (0.900, 0.150, 0.110)


def plate(rim: list, y: float, colour, thick: float = 0.012) -> tuple:
    """A flat shape on its face: (bmesh, its colours), `rim` its outline seen from in front (across, up), `colour` one for each height or one for all."""
    bm = bmesh.new()
    rows = [[bm.verts.new((x, y_, z)) for x, z in rim] for y_ in (y, y + thick)]
    bm.faces.new(rows[0])
    bm.faces.new(rows[1][::-1])
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        bm.faces.new((rows[0][i], rows[1][i], rows[1][j], rows[0][j]))
    return bm, {v: colour(v.co.z) if callable(colour) else colour for v in bm.verts}


def smile(grow: float) -> list:
    """The outline of its open mouth: a wide, nearly straight top, round corners, a round point below."""
    out = []
    for i in range(36):
        a = 2 * math.pi * i / 36
        c, s = math.cos(a), math.sin(a)
        x = 0.050 * math.copysign(abs(c) ** 0.75, c) * (1.0 if s > 0 else 1.0 - 0.42 * abs(s) ** 1.3)
        z = 0.012 * abs(s) ** 0.6 * (1.0 - 0.5 * (1.0 - c * c)) if s > 0 else -0.064 * abs(s) ** 1.05
        out.append((MOUTH_AT[0] + x + grow * c, MOUTH_AT[1] + z + grow * s))
    return out


OW_AT, OW_SIZE = (0.0, 0.700), (0.023, 0.028)  # the small round mouth it has when it is hurt: where, half sizes


def ow(grow: float) -> list:
    """The outline of its mouth when it is hurt: a small egg, a little uneven."""
    return [(OW_AT[0] + (OW_SIZE[0] + grow) * math.cos(a) * (1.0 - 0.18 * math.sin(a)), OW_AT[1] + (OW_SIZE[1] + grow) * math.sin(a)) for a in (2 * math.pi * i / 28 for i in range(28))]


def build_face(bvh, mats: dict) -> tuple:
    """(each eye's parts, its line when shut, its two mouths' parts (the smile, and the small one it has when it is hurt), where each eye's bone sits)."""
    eyes, lashes, seats, front = {}, {}, {}, Vector((0, -1, 0))
    for s, side_ in ((1, "L"), (-1, "R")):
        at = Vector((EYE_AT[0] * s, FACE_Y, EYE_AT[1]))
        eyes[side_] = k.cartoon_eye(bvh, at + Vector((0, 0.05, 0)), front, mats, s, size=EYE_SIZE, lid_width=0.0045, bulge=0.30)
        for ob in eyes[side_]:
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            bm.normal_update()
            bmesh.ops.delete(bm, geom=[face for face in bm.faces if face.normal.dot(front) < 0.2], context="FACES")  # slivers on edge at its rim: drawn, they count as upside down
            bm.to_mesh(ob.data)
            bm.free()
            f.light_flat(ob, front)
        line = [at + Vector((x * s, -0.003, z)) for x, z in ((0.028, 0.022), (-0.018, 0.0), (0.028, -0.022))]  # squeezed shut: an arrow that points at its mouth
        line = [line[0].lerp(line[1], t) for t in (0, 0.25, 0.5, 0.75)] + [line[1].lerp(line[2], t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
        lashes[side_] = k.part(f"Lash{s}", k.tube(line, [0.0062 * (0.55 + 0.45 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 9)], 6), mats["M_Dark"], smooth=True, label="Shut eye")
        seats[side_] = (at, front)
    def lips(name: str, rim, tongue: list, dark: float) -> list:
        """An open mouth of three flat layers: its lip, the dark inside, its tongue. `rim(grow)` is its outline, `dark` where the inside turns darker."""
        got = []
        for what, edge, out_, colour in (("Lip", rim(0.0058), 0.0015, LIP), ("Maw", rim(0.0), 0.0034, lambda z: MAW if z < dark else MAW_TOP), ("Tongue", tongue, 0.0053, TONGUE)):
            bm, colours = plate(edge, FACE_Y - out_, colour)
            got.append(k.part(f"{name}{what}", bm, mats["M_Mouth"], label="Mouth", group="Mouth", colours=colours))
        return got

    x0, z0 = MOUTH_AT
    mouths = {"mouth": lips("Smile", smile, [(x * 0.62, z0 - 0.047 + (z - z0 + 0.030) * 0.36) for x, z in smile(0.0)], z0 - 0.01),
              "ow": lips("Ow", ow, [(x0 + (x - x0) * 0.62, OW_AT[1] - 0.016 + (z - OW_AT[1]) * 0.34) for x, z in ow(0.0)], OW_AT[1] + 0.004)}
    return eyes, lashes, mouths, seats


# ---- 4. skeleton -----------------------------------------------------------------------------
GROUND, FLOOR = 0.045, LEG[3][2]


def bones(seats: dict) -> tuple:
    extra = [("mouth", (0.0, FACE_Y, MOUTH_AT[1] - 0.022), (0.0, FACE_Y, MOUTH_AT[1] + 0.02), "head"), ("ow", (0.0, FACE_Y, OW_AT[1]), (0.0, FACE_Y, OW_AT[1] + 0.04), "head"), ("belly", (0.0, 0.0, 0.330), (0.0, 0.0, 0.450), "spine")]
    for side_, (at, nrm) in seats.items():
        extra += [(f"eye.{side_}", tuple(at), tuple(at + Vector((0, 0, 0.04))), "head"), (f"lash.{side_}", tuple(at), tuple(at + nrm * 0.04), "head")]
    return k.biped_bones(SPINE, ARM, LEG, None, extra)


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point."""
    q, one = both(p), np.ones(len(p))
    z = p[:, 2]
    trunk = hats(z, [0.27, 0.42, 0.55], ["hips", "spine", "chest", "neck"], 0.07)
    bulge = 0.6 * step(0.50, 0.40, z) * step(0.18, 0.30, z)
    trunk = {**{n: w * (1 - bulge) for n, w in trunk.items()}, "belly": bulge}
    shoulder, elbow, wrist = step(0.200, 0.270, q[:, 0]), step(0.265, 0.320, q[:, 0]), step(0.345, 0.390, q[:, 0])
    t = tufts_at(q, FUR)[0]
    over = step(0.230, 0.330, q[:, 0]) * 0.65 * t
    knee, ankle, hip = step(0.150, 0.110, z), step(0.090, 0.055, z), step(0.180, 0.240, z)
    return {
        "belly": trunk, "neck": trunk, "nub": {"spine": step(0.30, 0.38, z), "belly": 1.0 - step(0.30, 0.38, z)}, "fur": {"chest": 1.0 - over, "upperarm": over},
        "arm": {"chest": 1.0 - shoulder, "upperarm": shoulder * (1 - elbow), "forearm": shoulder * elbow * (1 - wrist), "hand": shoulder * elbow * wrist},
        "leg": {"hips": hip, "thigh": (1 - hip) * (1 - knee), "shin": (1 - hip) * knee * (1 - ankle), "foot": (1 - hip) * knee * ankle}, "foot": {"foot": one},
    }


SIDED = ("upperarm", "forearm", "hand", "thigh", "shin", "foot")
BLEND = {"belly": 0.024, "neck": 0.024, "arm": 0.018, "leg": 0.018}  # how far into its neighbours a part's weights reach (m)


def set_weights(body) -> None:
    """Weights from the parts' own fields, in place of the heat weights."""
    for g in list(body.vertex_groups):
        body.vertex_groups.remove(g)
    p = np.array([tuple(v.co) for v in body.data.vertices])
    parts, rides = part_fields(p), part_weights(p)
    nearest = np.minimum.reduce(list(parts.values()))
    total: dict = {}
    for name, d in parts.items():
        near = np.exp(-(d - nearest) / (BLEND.get(name, 0.006) * 0.45))
        for bone, w in rides[name].items():
            for bone_, on in ([(f"{bone}.L", p[:, 0] > 0), (f"{bone}.R", p[:, 0] <= 0)] if bone in SIDED else [(bone, 1.0)]):
                total[bone_] = total.get(bone_, 0.0) + near * w * on
    groups = {n: body.vertex_groups.new(name=n) for n in total}
    for i in range(len(p)):
        best = sorted(((n, float(w[i])) for n, w in total.items()), key=lambda x: -x[1])[:4]
        whole = sum(w for _, w in best)
        best = [(n, w) for n, w in best if w > 0.015 * whole]
        whole = sum(w for _, w in best)
        for n, w in best:
            groups[n].add([i], w / whole, "REPLACE")


# ---- 5. clips --------------------------------------------------------------------------------
def arms(up: float = 0.0, fore: float = 0.0, bend: float = 0.0) -> dict:
    """Both arms alike: raised, swung forward, bent at the elbow (degrees)."""
    got = {}
    for side_, s in (("L", 1), ("R", -1)):
        got.update({f"upperarm.{side_}": (0, -up * s, -fore * s), f"forearm.{side_}": (0, -bend * s, 0), f"hand.{side_}": (0, -0.6 * bend * s, 0)})
    return got


IDLE_FRAMES = 80


def idle_pose(t: float) -> tuple:
    """It cannot stand still: two little bounces, its heavy head rocking after them, its arms bobbing."""
    w = 2 * math.pi * t
    b = 2 * w
    rot = {
        "hips": (0, 2.0 * math.sin(w), 0), "spine": (1.0 * math.sin(b), 1.5 * math.sin(w - 0.3), 0), "chest": (-1.5 * math.sin(b - 0.3), 1.0 * math.sin(w - 0.5), 0),
        "neck": (1.0 * math.sin(b - 0.6), 2.0 * math.sin(w - 0.7), 0), "head": (-2.0 * math.sin(b - 0.9), 4.5 * math.sin(w - 0.9), 5.0 * math.sin(w + 0.5)),
    }
    for side_, s in (("L", 1), ("R", -1)):
        rot[f"upperarm.{side_}"] = (0, -s * (4 + 7 * math.sin(b - 0.8)), 3 * math.sin(w - 0.6))
        rot[f"forearm.{side_}"] = (0, -s * (3 + 6 * math.sin(b - 1.3)), 0)
        rot[f"hand.{side_}"] = (0, -s * (3 + 7 * math.sin(b - 1.8)), 0)
    return rot, {"hips": (0.006 * math.sin(w), 0, -0.010 * (1 - math.cos(b)))}, {"belly": 1.0 - 0.022 * math.cos(b)}


ATTACK_FRAMES = 44
ATTACK_KEYS = [  # Rush: winds up, its head thrown back and its arms behind it; charges in and butts with its diamond; bounces off and stands up
    (0, {}, {}, {}),
    (8, {"hips": (-4, 0, 0), "spine": (-7, 0, 0), "chest": (-7, 0, 0), "neck": (-5, 0, 0), "head": (-9, 0, 0), **arms(up=8, fore=-24, bend=10)}, {"hips": (0, 0.028, -0.030)}, {"belly": 1.05}),
    (14, {"hips": (-6, 0, 0), "spine": (-10, 0, 0), "chest": (-10, 0, 0), "neck": (-7, 0, 0), "head": (-14, 0, 0), **arms(up=14, fore=-38, bend=18)}, {"hips": (0, 0.034, -0.044)}, {"belly": 1.08}),
    (18, {"hips": (8, 0, 0), "spine": (14, 0, 0), "chest": (10, 0, 0), "neck": (9, 0, 0), "head": (9, 0, 0), **arms(up=-4, fore=-46, bend=0)}, {"hips": (0, -0.092, -0.038)}, {"belly": 0.95}),
    (21, {"hips": (10, 0, 0), "spine": (17, 0, 0), "chest": (12, 0, 0), "neck": (11, 0, 0), "head": (13, 0, 0), **arms(up=-8, fore=-54, bend=-6)}, {"hips": (0, -0.116, -0.050)}, {"belly": 0.93}),
    (26, {"hips": (4, 0, 0), "spine": (4, 0, 0), "chest": (3, 0, 0), "neck": (-4, 0, 0), "head": (-10, 5, 0), **arms(up=26, fore=6, bend=16)}, {"hips": (0, -0.060, 0.0)}, {"belly": 1.04}),
    (32, {"spine": (-3, 0, 0), "chest": (-3, 0, 0), "head": (4, -4, 0), **arms(up=-4, fore=2, bend=-4)}, {"hips": (0, -0.012, -0.022)}, {"belly": 1.05}),
    (38, {"head": (-1, 2, 0), **arms(up=2)}, {"hips": (0, 0, -0.004)}, {"belly": 0.99}),
    (ATTACK_FRAMES, {}, {}, {}),
]
HIT_FRAMES = 28
HIT_KEYS = [  # knocked back, its head ringing like a bell; shakes it off
    (0, {}, {}, {}),
    (3, {"hips": (-9, 5, 5), "spine": (-15, 7, 5), "chest": (-14, 6, 5), "neck": (-5, 3, 4), "head": (-8, 8, 2), **arms(up=20, fore=14, bend=14)}, {"hips": (0, 0.034, -0.034)}, {"belly": 0.88}),
    (8, {"hips": (0, 0, 2), "spine": (4, 0, 2), "chest": (5, 0, 2), "neck": (4, 0, 2), "head": (7, -13, 3), **arms(up=-8, fore=8, bend=4)}, {"hips": (0, 0.032, -0.036)}, {"belly": 1.06}),
    (13, {"spine": (1, 0, 0), "chest": (1, 0, 0), "head": (2, 10, -3), **arms(up=8, bend=6)}, {"hips": (0, 0.022, -0.018)}, {"belly": 0.98}),
    (18, {"head": (0, -6, 0), **arms(up=-2)}, {"hips": (0, 0.012, -0.010)}, {"belly": 1.02}),
    (23, {"head": (0, 2, 0)}, {"hips": (0, 0.002, -0.002)}, {"belly": 1.0}),
    (HIT_FRAMES, {}, {}, {}),
]
SHUT, LASHED = 0.04, 0.22  # how low an eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"attack": [(0, 1.0), (6, 1.0), (17, 1.0), (19, SHUT), (24, SHUT), (27, 1.0), (ATTACK_FRAMES, 1.0)], "hit": [(0, 1.0), (2, SHUT), (12, SHUT), (17, 0.8), (21, 1.0), (HIT_FRAMES, 1.0)]}
MOUTH = {  # how wide open its mouth is (a share of how it is drawn); below 0 its small round mouth shows in its place: hurt
    "idle": [(0, 1.0), (40, 1.0), (47, 1.12), (54, 1.0), (IDLE_FRAMES, 1.0)], "attack": [(0, 1.0), (13, 0.62), (14, 0.62), (18, 1.25), (26, 1.30), (34, 1.0), (ATTACK_FRAMES, 1.0)],
    "hit": [(0, 1.0), (1, 0.25), (2, -0.60), (4, -1.15), (9, -0.95), (15, -0.50), (16, 0.30), (21, 1.0), (HIT_FRAMES, 1.0)],
}


def keyed_move(keys: list, frames: int) -> list:
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 24


def walk_pose(t: float) -> tuple:
    """Quick little steps, bouncing, its arms pumping and its big head tipping from side to side."""
    w = 2 * math.pi * t
    rot, loc, _ = k.biped_walk(t, swing=32, fold=62, bob=0.022, sink=0.020, arm_swing=0, sway=0.026)
    c, s = math.cos(w), math.sin(w)
    rot["hips"] = (rot["hips"][0], -5.0 * c, 7 * s)
    rot["spine"] = (4.0, 2.0 * c, -5 * s)
    rot["neck"] = (0, 2.0 * c, 0)
    rot["head"] = (-3.0 + 2.5 * math.cos(2 * w - 1.0), 6.0 * math.cos(w - 0.5), 4 * s)
    for side_, sign in (("L", 1), ("R", -1)):
        rot[f"upperarm.{side_}"] = (0, sign * (10 - 8 * math.cos(2 * w - 0.8)), 30 * s)
        rot[f"forearm.{side_}"] = (0, -8 * sign * math.cos(2 * w - 1.3), 14 * math.sin(w - 0.5))
        rot[f"hand.{side_}"] = (0, -8 * sign * math.cos(2 * w - 1.8), 0)
    return rot, loc, {"belly": 1.0 + 0.025 * math.cos(2 * w)}


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def act_face(rig) -> None:
    """Its eyes squeeze shut in the moment it butts and when it is hurt; its mouth opens and shuts with its moves."""
    for clip in ("attack", "hit", "idle", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
            for side_ in "LR":
                pb, lash = (rig.pose.bones[f"{what}.{side_}"] for what in ("eye", "lash"))
                shut = tall < LASHED
                pb.scale = (1.0, tall, 1.0)
                lash.scale = (1.0,) * 3 if shut else (0.04,) * 3
                lash.location = (0.0, 0.0, 0.0) if shut else (0.0, -0.030, 0.0)
                under = Vector((0.0, 0.040, 0.0)) if shut else Vector()
                pb.location = pb.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes into the diamond meanwhile
                for one in (pb, lash):
                    one.keyframe_insert("scale", frame=fr, group=one.name)
                    one.keyframe_insert("location", frame=fr, group=one.name)
            wide = between(MOUTH.get(clip, [(0, 1.0), (last, 1.0)]), fr)
            for name, shown, size in (("mouth", wide > 0, (0.80 + 0.20 * wide, wide, 1.0)), ("ow", wide <= 0, (1.0 - 0.15 * wide, -wide, 1.0))):
                pb = rig.pose.bones[name]
                pb.scale = tuple(max(0.05, x) for x in size) if shown else (0.04,) * 3
                pb.location = Vector() if shown else pb.bone.matrix_local.to_3x3().inverted() @ Vector((0.0, 0.040, 0.0))  # the other one waits inside the diamond
                pb.keyframe_insert("scale", frame=fr, group=name)
                pb.keyframe_insert("location", frame=fr, group=name)


def clips(rig, body, legs: list) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], legs, GROUND, FLOOR, release=4))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], legs, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], legs))
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "belly": ("Body", ""), "neck": ("Body", ""), "arm": ("arm", "Arms"), "leg": ("leg", "Legs"), "foot": ("foot", "Legs"), "nub": ("bumps", "Body"), "fur": ("shoulder fur", "Fur"),
}


def owners(p: np.ndarray) -> tuple:
    """(the names of its parts, which of them each point of the skin belongs to)."""
    parts = part_fields(p)
    return list(parts), np.argmin(np.abs(np.stack(list(parts.values()), axis=1)), axis=1)


def label(body) -> None:
    p = np.array([tuple(v.co) for v in body.data.vertices])
    names, owner = owners(p)
    ids = np.zeros(len(p), dtype=np.int32)
    for i, name in enumerate(names):
        title, group = LABELS[name]
        for s in (1, -1):
            mine = (owner == i) & ((p[:, 0] > 0) == (s > 0))
            if mine.any():
                ids[mine] = k.part_id(title if title[0].isupper() else f"{k.side(s)} {title}", "soft", group)
    k._set_part_attr(body.data, ids)


def net_pieces(body) -> np.ndarray:
    """Which piece of the skin's net each face is on: its part, so the net is cut along the dark lines."""
    return owners(np.array([tuple(face.center) for face in body.data.polygons]))[1]


def paint_pictures(body, size: int) -> tuple:
    """(where the skin is, its colours, its dark lines) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line = np.zeros((len(p), 3)), np.zeros(len(p))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some] = paint(p[some], n[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, f.picture("Paint", colour, size), f.picture("Lines", line, size)


def shade_with(colours, lines):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0025)  # the lines are sunk between its parts
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    k.bake_body(body, TITAN_ID, shade_with(*pictures), a.blend_dir, a.texture_size, roughness=0.70, ao=0.24, top=0.05, rich=0.3)
    for what in ("colour", "normal"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    stones, bvh = build_stones(mats)
    eyes, lashes, mouths, seats = build_face(bvh, mats)
    head = [*stones, build_crown(mats)]
    parts = [*head, *(ob for obs in mouths.values() for ob in obs), *(ob for obs in eyes.values() for ob in obs), *lashes.values()]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    specs, legs = bones(seats)
    rig = k.build_rig("DiamondHead", specs)
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"head": head, **mouths, **{f"eye.{s}": obs for s, obs in eyes.items()}, **{f"lash.{s}": [ob] for s, ob in lashes.items()}})
    clips(rig, body, legs)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
