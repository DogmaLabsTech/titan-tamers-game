"""Builds Hackeen (the silver one-eyed sky serpent with green arms and a green crest, from a drawing) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_hackeen.py -- \
      --out assets/titans/hackeen.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the smooth fields in field_kit.py; the recipe is docs/titan-bar.md.

From a drawing and the card: a plump silver serpent that floats. A wide, round head with one big green eye in the middle and a green smile; five
green spikes for a crest and a great forked green fin curling up on either side. Rounded shoulders, long thin green arms bent up at
the elbow, a green knob with a ring at each wrist and a silver hand of four thin fingers. A green diamond on its chest, and one on its back; from there
down it is one long tail that swings out to its left, humps, folds under itself and rises behind to a green fan of three leaves, with
green ovals, light in the middle, all along it, front and back. Its lowest curve is 0.14 m off the ground; front faces -Y.

Every part is a smooth field (section 1); the same fields paint it (section 2) and give the weights (section 4).
"""

import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import field_kit as f  # noqa: E402  (found next to this script)
import titan_kit as k  # noqa: E402

TITAN_ID = "hackeen"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.002, 0.330, 0.050), 0.2, 0.0, 0.0),
    "M_Pupil": ((0.002, 0.012, 0.006), 0.2, 0.0, 0.0),
    "M_Dark": ((0.004, 0.030, 0.014), 0.6, 0.0, 0.0),
    "M_Smile": ((0.004, 0.300, 0.050), 0.5, 0.0, 0.0),
    "M_Mouth": ((1.0, 1.0, 1.0), 0.45, 0.0, 0.0),  # painted by vertex
}
CELL = 0.0115  # metres between the points of the skin, before it is thinned out where it bends least
TRIS_BODY = 21500


# ---- 1. the shape, as fields -----------------------------------------------------------------
def step(a: float, b: float, x) -> np.ndarray:
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ball(p: np.ndarray, at, half) -> np.ndarray:
    """The distance to an egg shape, near enough close to its skin."""
    q = (p - np.array(at)) / np.array(half)
    r = np.linalg.norm(q, axis=1)
    return (r - 1.0) * r / np.maximum(np.linalg.norm(q / np.array(half), axis=1), 1e-6)


def both(p: np.ndarray) -> np.ndarray:
    """The points on its own left: its head and ear fins are the same on both sides."""
    return np.stack([np.abs(p[:, 0]), p[:, 1], p[:, 2]], axis=1)


class Strand:
    """A rope along a smooth path (its body, an arm, a finger, a fin): how far off its skin a point is, how far along it (0 to 1) and how far across it (-1 to 1, seen from the front)."""

    def __init__(self, path: list, radii: list, steps: int):
        share, t = np.linspace(0.0, 1.0, len(path)), np.linspace(0.0, 1.0, steps + 1)
        self.line = np.stack([f.Curve(list(zip(share, [q[i] for q in path]))).at(t)[0] for i in range(3)], axis=1)
        self.thick = np.maximum(f.Curve(list(zip(np.linspace(0.0, 1.0, len(radii)), radii))).at(t)[0], 0.0045)
        self.lo, self.hi = self.line.min(axis=0) - 0.13, self.line.max(axis=0) + 0.13

    def measure(self, p: np.ndarray) -> tuple:
        best, at, over = np.full(len(p), np.inf), np.zeros(len(p)), np.zeros(len(p))
        n = len(self.line) - 1
        for i, (a, b, ra, rb) in enumerate(zip(self.line, self.line[1:], self.thick, self.thick[1:])):
            ab = b - a
            u = np.clip((p - a) @ ab / (ab @ ab), 0.0, 1.0)
            off = p - a - u[:, None] * ab
            r = ra + (rb - ra) * u
            d = np.linalg.norm(off, axis=1) - r
            near = d < best
            side_ = np.cross((0.0, -1.0, 0.0), ab)
            best[near], at[near], over[near] = d[near], (i + u[near]) / n, (off @ (side_ / max(np.linalg.norm(side_), 1e-6)) / r)[near]
        return best, at, over

    def field(self, p: np.ndarray) -> np.ndarray:
        out = np.maximum(self.lo - p, p - self.hi).max(axis=1)
        d = np.maximum(out, 0.0) + 0.09
        near = out < 0.0
        if near.any():
            d[near] = np.minimum(self.measure(p[near])[0], 0.12)
        return d


class Leaf(f.Tuft):
    """One broad, pointed leaf of its crest or its tail fan."""

    def measure(self, p: np.ndarray) -> tuple:
        u = (p - self.root) @ self.along / self.length
        t = np.clip(u, 0.0, 1.0)
        wide = np.maximum(self.width * ((1.0 - t) * (1.0 + 1.6 * t)) ** self.sharp, 0.0065)
        return self.field(p), t, ((p - self.root) @ self.side - self.sway * self.length * t * t) / wide


def leaf(root, tip, width: float, thick: float, sway: float, sharp: float) -> Leaf:
    """A leaf from here to there, flat towards the front."""
    root, tip, out = Vector(root), Vector(tip), Vector((0.0, -1.0, 0.0))
    way = tip - root
    return Leaf(root, out, way, way.length, width, thick, lift=math.degrees(math.asin(max(-1.0, min(1.0, way.normalized().dot(out))))), sway=sway, sharp=sharp)


SKULL, SKULL_HALF = Vector((0.0, -0.010, 1.150)), Vector((0.200, 0.168, 0.158))
WAY = Strand([(0.000, 0.000, 0.970), (-0.030, 0.000, 0.830), (-0.050, 0.010, 0.680), (-0.005, 0.030, 0.515), (0.130, 0.035, 0.435), (0.310, 0.010, 0.470), (0.480, -0.025, 0.565), (0.645, -0.055, 0.595), (0.745, -0.085, 0.475),
              (0.710, -0.110, 0.335), (0.660, -0.060, 0.248), (0.755, 0.040, 0.258), (0.860, 0.085, 0.385), (0.898, 0.085, 0.550), (0.898, 0.080, 0.700)],
             [0.064, 0.086, 0.106, 0.124, 0.125, 0.112, 0.105, 0.102, 0.102, 0.106, 0.102, 0.088, 0.068, 0.050, 0.036], 56)  # its neck, body and tail, down to where the fan grows
SHOULDERS = [(Vector((0.075, 0.006, 0.862)), Vector((0.056, 0.058, 0.074))), (Vector((-0.128, 0.006, 0.852)), Vector((0.060, 0.060, 0.080)))]
ARMS = {"L": Strand([(0.075, 0.004, 0.845), (0.165, 0.000, 0.742), (0.262, -0.040, 0.650), (0.325, -0.095, 0.752), (0.392, -0.150, 0.865)], [0.034, 0.036, 0.042, 0.036, 0.031], 18),
        "R": Strand([(-0.128, 0.004, 0.830), (-0.225, 0.000, 0.690), (-0.340, -0.030, 0.525), (-0.400, -0.075, 0.600), (-0.462, -0.120, 0.690)], [0.034, 0.036, 0.042, 0.036, 0.031], 18)}  # shoulder to wrist; its left one held higher
WRISTS = {side_: Vector(way.line[-1]) + Vector((0.004 * s, -0.004, 0.008)) for side_, way, s in (("L", ARMS["L"], 1), ("R", ARMS["R"], -1))}
PALM = (0.020, -0.010, 0.065)  # from the middle of its left wrist to the middle of its palm (m)
KNOB = 0.052  # half how wide the green knob at its wrist is (m)


def fingers(side_: str) -> list:
    """The four fingers of a hand, fanned out over its palm."""
    s, w = (1 if side_ == "L" else -1), WRISTS[side_]
    palm = w + k.mirror(PALM, s)
    return [Strand([tuple(palm + Vector((0.5 * out * long_ * s, 0.0, -0.010))), tuple(palm + Vector((out * long_ * s * 0.8, -0.012, long_ * 0.62))), tuple(palm + Vector((out * long_ * s * 1.15, -0.004, long_)))], [0.0165, 0.0135, 0.0115], 5)
            for out, long_ in ((-0.42, 0.115), (0.02, 0.150), (0.46, 0.140), (0.98, 0.100))]


HANDS = {side_: fingers(side_) for side_ in "LR"}
CREST = [leaf((x, 0.020, 1.265), (tx, ty, tz), w, w * 0.72, sway=s, sharp=0.9) for x, tx, ty, tz, w, s in (
    (-0.105, -0.150, 0.030, 1.425, 0.050, -0.10), (-0.018, -0.010, 0.020, 1.500, 0.066, 0.16), (0.052, 0.075, 0.050, 1.435, 0.046, 0.06), (0.112, 0.225, 0.020, 1.510, 0.064, 0.22), (0.010, 0.010, 0.130, 1.410, 0.056, 0.06))]
FINS = [Strand([(0.130, 0.020, 1.110), (0.250, 0.040, 1.115), (0.345, 0.075, 1.190), (0.378, 0.110, 1.310), (0.315, 0.135, 1.470)], [0.050, 0.068, 0.072, 0.050, 0.005], 18),
        Strand([(0.220, 0.030, 1.085), (0.340, 0.065, 1.120), (0.440, 0.110, 1.220), (0.468, 0.150, 1.375)], [0.050, 0.058, 0.046, 0.005], 14)]  # the forked fin at its left ear
FAN = [leaf((0.898, 0.080, 0.655), (0.890, 0.080, 1.215), 0.080, 0.062, sway=0.02, sharp=0.95), leaf((0.888, 0.074, 0.690), (0.745, 0.165, 1.085), 0.066, 0.058, sway=-0.12, sharp=0.95), leaf((0.908, 0.088, 0.690), (1.005, -0.010, 1.095), 0.060, 0.058, sway=0.08, sharp=0.95)]
STALK = Strand([(0.899, 0.082, 0.570), (0.898, 0.080, 0.680), (0.894, 0.080, 0.800)], [0.053, 0.043, 0.030], 6)  # what the three leaves of its tail grow from


def nearest_of(p: np.ndarray, leaves: list, soft: float = 0.006) -> np.ndarray:
    got = leaves[0].field(p)
    for one in leaves[1:]:
        got = f.melt(got, one.field(p), soft)
    return got


def part_fields(p: np.ndarray) -> dict:
    """Every part's own field, by name."""
    q = both(p)
    head = f.melt(ball(q, SKULL, SKULL_HALF), ball(q, (0.0, -0.050, 1.095), (0.150, 0.128, 0.100)), 0.06)
    out = {"body": WAY.field(p), "head": head, "crest": nearest_of(p, CREST), "fins": nearest_of(q, FINS, 0.020), "fan": nearest_of(p, [*FAN, STALK], 0.020)}
    for side_, (at, half) in zip("LR", SHOULDERS):
        out["body"] = f.melt(out["body"], ball(p, at, half), 0.030)
        w = WRISTS[side_]
        out[f"arm.{side_}"] = ARMS[side_].field(p)
        out[f"knob.{side_}"] = ball(p, w, (KNOB, KNOB * 0.80, KNOB))
        out[f"hand.{side_}"] = f.melt(ball(p, w + k.mirror(PALM, 1 if side_ == "L" else -1), (0.037, 0.023, 0.034)), nearest_of(p, HANDS[side_], 0.008), 0.014)
    return out


SOFT = {"head": 0.030, "fins": 0.012, "fan": 0.010, "crest": 0.008, "arm.L": 0.012, "arm.R": 0.012, "hand.L": 0.008, "hand.R": 0.008}


def body_field(p: np.ndarray) -> np.ndarray:
    parts = part_fields(p)
    d = parts.pop("body")
    for name, part in parts.items():
        d = f.melt(d, part, SOFT.get(name, 0.007))
    return d


def build_body() -> bpy.types.Object:
    body = f.skin_of("Hackeen", body_field, (-0.72, -0.30, 0.06), (1.10, 0.36, 1.58), CELL, settle=6, close=True)
    k.decimate(body, TRIS_BODY)
    p = np.empty(len(body.data.vertices) * 3)
    body.data.vertices.foreach_get("co", p)
    body.data.vertices.foreach_set("co", f.towards(body_field, p.reshape(-1, 3), 2).ravel())
    body.data.update()
    return body


# ---- 2. paint --------------------------------------------------------------------------------
SLATE, STONE, SILVER, SHINE = (np.array(x) for x in ((0.060, 0.058, 0.066), (0.180, 0.172, 0.172), (0.335, 0.322, 0.312), (0.700, 0.685, 0.660)))
PINE, LEAF, GRASS, MINT = (np.array(x) for x in ((0.000, 0.075, 0.022), (0.002, 0.260, 0.038), (0.020, 0.520, 0.075), (0.230, 0.800, 0.105)))
INK = np.array((0.010, 0.020, 0.022))
LINE = 0.0062  # how wide the dark lines between its parts are (m)
MARKS: list = []  # the marks along it: (where, its way across, its way along, half how wide, half how long (m), which way it faces, a diamond or not), filled by `mark_out`


def mark_out() -> None:
    """Lays its marks on its skin, front and back alike: a diamond on its chest, ovals along the rest, each turned the way its body runs there."""
    MARKS.clear()
    for share, over, wide, long_, diamond in ((0.080, 0.00, 0.042, 0.076, True), (0.160, -0.46, 0.031, 0.066, False), (0.190, 0.48, 0.031, 0.064, False), (0.265, 0.00, 0.040, 0.064, False), (0.355, 0.05, 0.040, 0.068, False),
                                              (0.490, 0.05, 0.046, 0.082, False), (0.580, 0.00, 0.042, 0.070, False), (0.668, 0.00, 0.040, 0.062, False), (0.880, 0.00, 0.026, 0.058, False)):
        i = share * (len(WAY.line) - 1)
        a, b = WAY.line[int(i)], WAY.line[int(i) + 1]
        at, along = a + (b - a) * (i % 1.0), (b - a) / np.linalg.norm(b - a)
        radius = float(np.interp(i, np.arange(len(WAY.line)), WAY.thick))
        for face in (-1.0, 1.0) if abs(along[1]) < 0.30 else (-1.0,):  # where it runs away from us there is no back to mark
            way = np.array((0.0, face, 0.0)) - along * along[1] * face
            across = np.cross(along, way)
            way = way / np.linalg.norm(way) + across / np.linalg.norm(across) * over * (1.0 if face < 0 else -1.0)
            hit, out = f.onto(WAY.field, tuple(at), tuple(way), far=radius * 2.0)
            up = along - out * (along @ out)
            up /= np.linalg.norm(up)
            MARKS.append((hit, np.cross(up, out), up, wide, long_, out, diamond))


def blend(a: np.ndarray, b: np.ndarray, share: np.ndarray) -> np.ndarray:
    return a + (b - a) * share[:, None]


def tones(v: np.ndarray, colours: tuple, at: tuple, soft: float) -> np.ndarray:
    """The card's flat tones, one over the other as `v` goes from 0 (shade) to 1 (light), each drifting a little into the next."""
    c = np.broadcast_to(colours[0], (len(v), 3))
    for colour, a in zip(colours[1:], at):
        c = blend(c, colour, 0.40 * step(a - 0.20, a + 0.20, v) + 0.60 * step(a - soft, a + soft, v))
    return c


def leaves_at(p: np.ndarray, leaves: list) -> tuple:
    """(how far along its own leaf each point is, how far across it, how deep in the crease between two)."""
    got = [one.measure(p) for one in leaves]
    d = np.stack([g[0] for g in got], axis=1)
    first = np.argmin(d, axis=1)[:, None]
    along, across = (np.take_along_axis(np.stack([g[i] for g in got], axis=1), first, axis=1)[:, 0] for i in (1, 2))
    two = np.sort(d, axis=1)
    crease = step(0.0085, 0.0020, two[:, 1] - two[:, 0])
    return along, across, crease


def silver(v: np.ndarray) -> np.ndarray:
    return tones(v, (SLATE, STONE, SILVER, SHINE), at=(0.14, 0.44, 0.90), soft=0.10)


def green(v: np.ndarray) -> np.ndarray:
    return tones(v, (PINE, LEAF, GRASS, MINT), at=(0.18, 0.52, 0.96), soft=0.08)


LEAVES = {"crest": (CREST, False), "fins": (FINS, True), "fan": (FAN, False)}  # the leaves each part is made of, and whether its other side mirrors them


def paint(p: np.ndarray, n: np.ndarray) -> tuple:
    """(colour, how deep in a dark line, its own light) at points of the skin, from the parts' own fields."""
    q = both(p)
    parts = part_fields(p)
    names = list(parts)
    d = np.stack([parts[name] for name in names], axis=1)
    order = np.argsort(d, axis=1)[:, :2]
    first, second = (np.take_along_axis(d, order[:, [i]], axis=1)[:, 0] for i in (0, 1))
    owner, up = order[:, 0], n[:, 2]
    on = {name: owner == i for i, name in enumerate(names)}
    colour, light = np.zeros((len(p), 3)), np.zeros(len(p))
    sheen = step(0.80, 0.985, n @ np.array((-0.36, -0.56, 0.746)))  # the soft shine of its hide, from above on its right
    grey = 0.40 + 0.30 * up + 0.08 * step(0.2, -0.9, n[:, 1]) + 0.24 * sheen
    for name in ("body", "head", "hand.L", "hand.R"):
        colour[on[name]] = silver(grey + (0.06 if name == "head" else 0.0))[on[name]]
    for name, (leaves, twin) in LEAVES.items():
        m = np.nonzero(on[name])[0]
        if not len(m):
            continue
        t, v, crease = leaves_at((q if twin else p)[m], leaves)
        shine = step(0.46, 0.04, np.abs(v + 0.16)) * step(0.10, 0.35, t) * step(0.95, 0.60, t)  # a light rib, off its middle
        c = green(0.24 + 0.24 * up[m] + 0.16 * step(0.2, -0.9, n[m, 1]) + 0.52 * shine + 0.10 * t)
        colour[m] = blend(blend(c, PINE, 0.80 * crease), PINE, 0.55 * step(0.78, 1.0, np.abs(v)))
        light[m] = 0.03 + 0.08 * shine
    for side_ in "LR":
        m = np.nonzero(on[f"arm.{side_}"])[0]
        if len(m):
            _, t, v = ARMS[side_].measure(p[m])
            colour[m] = green(0.30 + 0.26 * up[m] + 0.40 * step(0.52, 0.02, np.abs(v + 0.14)) * step(0.02, 0.14, t) * (1.0 - 0.6 * step(0.12, 0.0, np.abs(t - 0.52))))
        m = np.nonzero(on[f"knob.{side_}"])[0]
        if len(m):
            r = p[m] - np.array(WRISTS[side_])
            out = np.hypot(r[:, 0], r[:, 2]) / KNOB
            colour[m] = blend(green(0.44 + 0.34 * up[m]), PINE * 0.5, step(0.14, 0.07, np.abs(out - 0.40)))
    m = np.nonzero(on["body"])[0]
    for at, across, along, wide, long_, out, diamond in MARKS:
        near = m[(np.abs(p[m] - at) < long_ * 1.5).all(axis=1)]
        if len(near):
            r = p[near] - at
            a, b = np.abs(r @ across) / wide, np.abs(r @ along) / long_
            shape = (a + b) * 0.86 if diamond else np.hypot(a, b)
            mine = (n[near] @ out > 0.15) & (np.abs(r @ out) < long_ * 0.5)
            colour[near] = blend(colour[near], green(0.40 + 0.20 * up[near]), step(1.03, 0.95, shape) * mine)
            core = step(0.60, 0.52, shape) * mine
            colour[near] = blend(colour[near], MINT * (0.82 + 0.18 * step(0.5, 0.1, shape))[:, None], core)
            light[near] = np.maximum(light[near], 0.10 * core)
    line = step(LINE, LINE * 0.45, second - first)
    ia, ib = names.index("body"), names.index("head")
    line = np.where(((order[:, 0] == ia) & (order[:, 1] == ib)) | ((order[:, 0] == ib) & (order[:, 1] == ia)), 0.0, line)
    colour = blend(colour, INK, 0.85 * line)
    return np.clip(colour, 0.0, 1.0), line, np.clip(np.array((0.20, 1.0, 0.25)) * (light * (1.0 - line))[:, None], 0.0, 1.0)


# ---- 3. hard parts ---------------------------------------------------------------------------
EYE_AT, EYE_SIZE = Vector((0.0, 0.0, 1.194)), (0.084, 0.084)


def build_eye(bvh, mats: dict) -> tuple:
    """(its one eye's parts, the line it is when shut, where the eye's bone sits)."""
    way = Vector((0.22, -1.0, 0.02)).normalized()  # a little to its left, as on the card
    eye = k.cartoon_eye(bvh, EYE_AT, way, mats, 1, size=EYE_SIZE, lid_width=0.008, bulge=0.34)
    at, nrm = k.surface(bvh, EYE_AT, way)
    for ob in eye:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.to_mesh(ob.data)
        bm.free()
        f.light_flat(ob, nrm)
        k._set_part_attr(ob.data, [k.part_id("Eye", "hard")] * len(ob.data.vertices))  # it has only one, on neither side
    line = []
    for t in np.linspace(-1.0, 1.0, 13):  # the eye squeezed shut, like an arrow pointing in: folded away but for a hurt (`act_face`)
        hit, hn = bvh.ray_cast(Vector((at.x + EYE_SIZE[0] * (0.62 - 1.35 * abs(t) ** 1.15), -0.5, EYE_AT.z + EYE_SIZE[1] * 0.60 * t)), Vector((0.0, 1.0, 0.0)))[:2]
        if hit is None:
            raise RuntimeError("build_eye: no skin under its shut eye")
        line.append(hit + hn * 0.002)
    lash = k.part("ShutEye", k.tube(line, [0.0140 * (0.60 + 0.40 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 13)], 6), mats["M_Dark"], smooth=True, label="Shut eye")
    return eye, lash, (at, nrm)


MOUTH_Z = 1.055  # how high the middle of its smile is (m)
MAW, TONGUE = (0.002, 0.040, 0.018), (0.420, 0.050, 0.070)
MOUTHS = {  # its three mouths, each a line across its face: (how far out, how high (m)); all but one are folded away
    "mouth": [(-0.098, 1.088), (-0.060, 1.066), (0.0, 1.055), (0.060, 1.066), (0.098, 1.088)], "shout": [(0.066 * math.cos(a), 1.066 + (0.020 if a < math.pi else 0.052) * math.sin(a)) for a in np.linspace(0.0, 2 * math.pi, 16, endpoint=False)],
    "ouch": [(-0.070, 1.060), (-0.035, 1.076), (0.0, 1.060), (0.035, 1.076), (0.070, 1.060)]}


def build_mouths(bvh, mats: dict) -> tuple:
    """(its mouths by name: a smile, an open one, a wavy one; the middle of them on its skin, the way out there)."""
    def on_skin(x: float, z: float, lift: float) -> Vector:
        hit, hn = bvh.ray_cast(Vector((x, -0.5, z)), Vector((0.0, 1.0, 0.0)))[:2]
        if hit is None:
            raise RuntimeError("build_mouths: no skin under its mouth")
        return hit + hn * lift

    made = {}
    for name, line in MOUTHS.items():
        if name == "shout":  # an open mouth: a dark shape with its tongue low in it
            bm, colours = bmesh.new(), {}
            for (low, share, lift), colour in (((MOUTH_Z, 1.0, 0.0024), MAW), ((MOUTH_Z - 0.015, 0.44, 0.0042), TONGUE)):
                rings = [[bm.verts.new(on_skin(x * share * out, (z - MOUTH_Z) * share * out + low, lift)) for x, z in line] for out in (1.0, 0.66, 0.33)]
                hub = bm.verts.new(on_skin(0.0, low, lift))
                colours.update(dict.fromkeys([*rings[0], *rings[1], *rings[2], hub], colour))
                for a, b in zip(rings[2], rings[2][1:] + rings[2][:1]):
                    bm.faces.new((hub, a, b))
                for wide, narrow in zip(rings, rings[1:]):
                    for i in range(len(line)):
                        j = (i + 1) % len(line)
                        bm.faces.new((wide[i], wide[j], narrow[j], narrow[i]))
            made[name] = k.part("Shout", bm, mats["M_Mouth"], smooth=True, label="Mouth", colours=colours)
        else:
            fine = [f.Curve(list(zip(np.linspace(0, 1, len(line)), [c[i] for c in line]))).at(np.linspace(0, 1, 13))[0] for i in (0, 1)]
            bm = k.tube([on_skin(x, z, 0.0010) for x, z in zip(*fine)], [0.0088 * (0.5 + 0.5 * (1 - abs(t)) ** 0.5) for t in np.linspace(-1, 1, 13)], 6)
            made[name] = k.part(name.capitalize(), bm, mats["M_Smile"], smooth=True, label="Mouth")
    for face in made["shout"].data.polygons:  # flat patches: the kit cannot tell which side of them is out
        if face.normal.y > 0.0:
            face.flip()
    return made, (on_skin(0.0, MOUTH_Z, 0.0), Vector((0.0, -1.0, 0.0)))


# ---- 4. skeleton -----------------------------------------------------------------------------
CUTS = [0.170, 0.300, 0.420, 0.540, 0.655, 0.780, 0.900]  # where its body bends, as shares of its way from the neck down
CHAIN = ("chest", "spine", "tail.1", "tail.2", "tail.3", "tail.4", "tail.5", "tail.6")  # its bones, from its shoulders to its fan
ARM_BONES = ("upperarm", "forearm", "hand")


def spot(way: Strand, t: float) -> tuple:
    return tuple(float(np.interp(t, np.linspace(0, 1, len(way.line)), way.line[:, i])) for i in range(3))


def bones(seat: tuple, mouth_at: tuple) -> list:
    at = [spot(WAY, t) for t in (0.0, *CUTS, 1.0)]
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None), ("body", spot(WAY, CUTS[0]), spot(WAY, 0.10), "root"), ("neck", spot(WAY, 0.06), (0, 0.0, 1.030), "body"), ("head", (0, 0.0, 1.030), (0, 0.0, 1.300), "neck"), ("crest", (0, 0.020, 1.270), (0, 0.040, 1.450), "head")]
    before = "body"
    for name, a, b in zip(CHAIN, at, at[1:]):
        specs.append((name, a, b, before))
        before = "body" if name == "chest" else name
    specs.append(("fan", spot(WAY, 0.985), (0.892, 0.080, 1.150), CHAIN[-1]))
    for s, side_ in ((1, "L"), (-1, "R")):
        way, w = ARMS[side_], WRISTS[side_]
        joints = [spot(way, 0.0), spot(way, 0.5), spot(way, 1.0), tuple(w + Vector((0.030 * s, -0.010, 0.180)))]
        before = "chest"
        for name, a, b in zip(ARM_BONES, joints, joints[1:]):
            specs.append((f"{name}.{side_}", a, b, before))
            before = f"{name}.{side_}"
        specs.append((f"fin.{side_}", tuple(k.mirror((0.170, 0.025, 1.110), s)), tuple(k.mirror((0.400, 0.105, 1.300), s)), "head"))
    specs += [(name, tuple(mouth_at[0]), tuple(mouth_at[0] + mouth_at[1] * 0.04), "head") for name in MOUTHS]
    at, nrm = seat
    up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
    return specs + [("eye", tuple(at), tuple(at + up * 0.04), "head"), ("lash", tuple(at), tuple(at + nrm * 0.04), "head")]


def hats(t: np.ndarray, cuts: list, names: list, soft: float) -> dict:
    """Weights along a chain: each bone its own stretch, melting into the next `soft` to either side of a joint."""
    out, before = {}, np.ones(len(t))
    for name, a in zip(names, cuts + [None]):
        go = np.zeros(len(t)) if a is None else step(a - soft, a + soft, t)
        out[name] = before * (1.0 - go)
        before = before * go
    return out


def part_weights(p: np.ndarray) -> dict:
    """For every part, which bones carry it, and how much at each point."""
    q, one = both(p), np.ones(len(p))
    z = p[:, 2]
    t = WAY.measure(p)[1]
    run = hats(t, CUTS, list(CHAIN), 0.045)
    neck = step(0.075, 0.020, t) * step(0.86, 0.94, z)
    run = {**{n: w * (1.0 - neck) for n, w in run.items()}, "neck": neck}
    skull = step(1.000, 1.060, z)
    crest, fin = step(1.270, 1.360, z), step(0.160, 0.270, q[:, 0])
    out = {"body": run, "head": {"head": skull, "neck": 1.0 - skull}, "crest": {"head": 1.0 - crest, "crest": crest}, "fins": {"head": 1.0 - fin, "fin": fin}, "fan": {"fan": one}}
    for side_ in "LR":
        a = ARMS[side_].measure(p)[1]
        arm = hats(a, [0.50, 0.96], [f"{name}.{side_}" for name in ARM_BONES], 0.09)
        root = step(0.02, 0.16, a)
        out[f"arm.{side_}"] = {**{n: w * root for n, w in arm.items()}, "chest": 1.0 - root}
        out[f"knob.{side_}"] = out[f"hand.{side_}"] = {f"hand.{side_}": one}
    return out


SIDED = ("fin",)
BLEND = {"body": 0.020, "head": 0.022, "fins": 0.014, "crest": 0.012, "fan": 0.012}  # how far into its neighbours a part's weights reach (m)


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
def arms(left: list, right: list) -> dict:
    """Its two arms, each a list from its shoulder down of (raised forward, held out) in degrees."""
    got = {}
    for side_, s, turns in (("L", 1, left), ("R", -1, right)):
        got.update({f"{name}.{side_}": (-up, -out * s, 0) for name, (up, out) in zip(ARM_BONES, turns)})
    return got


GIVE = (0.7, 1.0, 0.8, 0.45, 0.35, 0.8, 1.2)  # how much each joint of its tail bends, from its spine to the end of its tail: least where it folds under itself


def tail(pitch: float, roll: float, yaw: float) -> dict:
    """Its whole tail bent one way, every joint by its share, in degrees."""
    return {name: (pitch * g, roll * g, yaw * g) for name, g in zip(CHAIN[1:], GIVE)}


def wave(b: float, swing: float, bob: float) -> dict:
    """A wave that runs down its tail: from side to side (`swing`) and up and down (`bob`), in degrees."""
    return {name: (0.4 * bob * math.sin(b - 0.75 * i) * g, bob * math.cos(b - 0.75 * i) * g, swing * math.sin(b - 0.75 * i) * g) for i, (name, g) in enumerate(zip(CHAIN[1:], GIVE))}


def fins(up: float, crest: float) -> dict:
    return {"fin.L": (0, -up, 0), "fin.R": (0, up, 0), "crest": (crest, 0, 0)}


IDLE_FRAMES = 120


def idle_pose(t: float) -> tuple:
    """It hovers, its tail rippling, its hands paddling, and looks about with its one eye."""
    w = 2 * math.pi * t
    b = 2 * w
    rot = {
        "body": (1.5 * math.sin(b - 0.4), 2.0 * math.sin(w), 2.0 * math.sin(w - 0.4)), "chest": (1.0 * math.sin(b), 0, 0), "neck": (2.0 * math.sin(b - 0.7), 3.0 * math.sin(w - 0.4), 4.0 * math.sin(w - 0.6)), "head": (-2.0 * math.sin(b - 1.0), 6.0 * math.sin(w - 0.3), 10.0 * math.sin(w - 0.9)),
        **arms([(5.0 * math.sin(b - 0.6), 4.0 * math.sin(b)), (7.0 * math.sin(b - 1.2), 5.0 * math.sin(b - 0.6)), (9.0 * math.sin(b - 1.8), 10.0 * math.sin(b - 1.2))],
               [(5.0 * math.sin(b - 0.9), 4.0 * math.sin(b - 0.4)), (7.0 * math.sin(b - 1.5), 5.0 * math.sin(b - 1.0)), (9.0 * math.sin(b - 2.1), 10.0 * math.sin(b - 1.6))]),
        **wave(b, 5.0, 5.0), "fan": (5.0 * math.sin(b - 5.5), 6.0 * math.sin(w - 1.0), 8.0 * math.sin(b - 5.8)), **fins(6.0 * math.sin(b - 1.2), 4.0 * math.sin(b - 1.6)),
    }
    return rot, {"body": (0.012 * math.sin(w), 0, 0.030 * math.sin(b))}, {}


ATTACK_KEYS = [  # draws back with both arms at its sides, its eye narrowed; darts forward and thrusts both hands out, its tail whipping forward beside it; floats back
    (0, {}, {}, {}),
    (9, {"body": (-8, 0, 0), "chest": (-4, 0, 0), "neck": (4, 0, 0), "head": (6, 0, 0), **arms([(-34, 8), (8, 0), (8, 0)], [(-34, 8), (8, 0), (8, 0)]), **tail(6, 4, 4), "fan": (8, 0, 6), **fins(-12, 10)}, {"body": (0, 0.090, 0.050)}, {}),
    (17, {"body": (-14, 0, 0), "chest": (-7, 0, 0), "neck": (7, 0, 0), "head": (10, 0, 0), **arms([(-58, 14), (12, 0), (14, 0)], [(-58, 14), (12, 0), (14, 0)]), **tail(8, 6, 6), "fan": (12, 0, 10), **fins(-20, 16)}, {"body": (0, 0.130, 0.070)}, {}),
    (22, {"body": (20, 0, 0), "chest": (10, 0, 0), "neck": (-9, 0, 0), "head": (-16, 0, 0), **arms([(76, 20), (-94, 0), (36, 0)], [(76, 30), (-94, 0), (36, 0)]), **tail(4, -5, -7), "fan": (-14, 0, -14), **fins(16, -22)}, {"body": (0, -0.200, 0.050)}, {"hand.L": 1.15, "hand.R": 1.15}),
    (28, {"body": (24, 0, 0), "chest": (12, 0, 0), "neck": (-11, 0, 0), "head": (-19, 0, 0), **arms([(86, 18), (-104, 0), (40, 0)], [(86, 28), (-104, 0), (40, 0)]), **tail(5, -6, -4), "fan": (-8, 0, -6), **fins(12, -14)}, {"body": (0, -0.230, 0.030)}, {"hand.L": 1.15, "hand.R": 1.15}),
    (38, {"body": (3, 0, 0), "neck": (-2, 0, 0), "head": (-2, 0, 0), **arms([(12, 4), (-8, 2), (-10, 0)], [(12, 4), (-8, 2), (-10, 0)]), **tail(-2, 2, 4), "fan": (6, 0, 8), **fins(-4, 6)}, {"body": (0, -0.040, 0.010)}, {}),
    (50, {}, {}, {}),
]
HIT_KEYS = [  # knocked back, its arms thrown up and its tail fan flung back; shakes it off
    (0, {}, {}, {}),
    (5, {"body": (-14, 0, 8), "chest": (-6, 0, 4), "neck": (-4, 5, -4), "head": (-4, 10, -10), **arms([(16, 34), (-20, 0), (6, 0)], [(16, 28), (-20, 0), (6, 0)]), **tail(-4, 3, 7), "fan": (-10, 0, 6), **fins(-18, 18)}, {"body": (0, 0.070, 0.030)}, {}),
    (12, {"body": (5, 0, 2), "neck": (6, 2, 2), "head": (8, 5, 3), **arms([(-10, 2), (-10, 0), (-10, 0)], [(-10, 2), (-10, 0), (-10, 0)]), **tail(4, 3, 4), "fan": (8, 0, 8), **fins(8, -10)}, {"body": (0, 0.050, -0.008)}, {}),
    (19, {"body": (-1, 0, -2), "neck": (0, -3, -4), "head": (0, -6, -8), **tail(-1, -1, -2), **fins(-4, 4)}, {"body": (0, 0.018, 0.004)}, {}),
    (28, {}, {}, {}),
]


def keyed_move(keys: list) -> list:
    frames = keys[-1][0]
    return k.sampled(lambda t: k.keyed(keys, t * frames), frames)


WALK_FRAMES = 40


def walk_pose(t: float) -> tuple:
    """It swims through the air, leaning into it, its tail swinging from side to side behind it."""
    w = 2 * math.pi * t
    rot = {
        "body": (14 + 2 * math.sin(2 * w), 4 * math.sin(w), 7 * math.sin(w)), "chest": (3, 0, -4 * math.sin(w - 0.4)), "neck": (-6, 0, -3 * math.sin(w - 0.2)), "head": (-9 - 2 * math.sin(2 * w - 0.8), 3 * math.sin(w - 0.6), -3 * math.sin(w - 0.4)),
        **arms(*[[(s * 14 * math.sin(w) - 6, 6), (s * 9 * math.sin(w - 0.7) - 4, 0), (s * 10 * math.sin(w - 1.4), 0)] for s in (1, -1)]),
        **{name: (3 + 3 * g * math.sin(2 * w - 0.6 * i), open_ + 7 * g * math.sin(w - 0.8 * i), trail + 9 * g * math.sin(w - 0.8 * i)) for i, (name, g, open_, trail) in enumerate(zip(CHAIN[1:], GIVE, (2, 0, -18, -24, 12, 14, 0), (-3, -2, 0, 2, 0, 0, 0)))}, "fan": (4, 0, 14 * math.sin(w - 5.6)), **fins(-8 + 6 * math.sin(2 * w - 1.0), -8 + 5 * math.sin(2 * w - 1.4)),
    }
    return rot, {"body": (0.012 * math.sin(w), 0, 0.020 + 0.018 * math.sin(2 * w))}, {}


SHUT, LASHED = 0.04, 0.22  # how low its eye goes when it squeezes shut; lower than this it is folded away and a drawn line takes its place
EYES = {"attack": [(0, 1.0), (9, 0.75), (17, 0.60), (22, 1.04), (28, 1.02), (38, 1.0), (50, 1.0)], "hit": [(0, 1.0), (4, SHUT), (13, SHUT), (18, 0.8), (22, 1.0), (28, 1.0)]}
MOUTH_NOW = {"attack": [(0, "mouth"), (20, "shout"), (36, "mouth")], "hit": [(0, "mouth"), (3, "shout"), (10, "ouch"), (20, "mouth")]}  # from which frame it makes which mouth


def between(keys: list, fr: float) -> float:
    j = next(i for i in range(1, len(keys)) if keys[i][0] >= fr)
    (a, x), (b, y) = keys[j - 1], keys[j]
    return x + (y - x) * k.smoothstep(a, b, fr)


def fold(pb, shown: bool) -> None:
    """Shows a drawn line on its face, or folds it away: small, just under its skin, so that halfway from one move to the next it still shows."""
    pb.scale = (1.0,) * 3 if shown else (0.04,) * 3
    pb.location = (0.0, 0.0 if shown else -0.003, 0.0)


def act_face(rig) -> None:
    """Its eye narrows before it strikes and squeezes shut when it is hurt; its mouth smiles, shouts and winces."""
    for clip in ("attack", "hit", "idle", "walk"):
        rig.animation_data.action = bpy.data.actions[clip]
        last = int(rig.animation_data.action.frame_range[1])
        eye, lash = (rig.pose.bones[name] for name in ("eye", "lash"))
        for fr in range(last + 1):
            bpy.context.scene.frame_set(fr)
            tall = between(EYES.get(clip, [(0, 1.0), (last, 1.0)]), fr)
            shut = tall < LASHED
            eye.scale = (1.0, tall, 1.0)
            fold(lash, shut)
            under = lash.bone.matrix_local.to_3x3() @ Vector((0.0, -0.028, 0.0)) if shut else Vector()
            eye.location = eye.bone.matrix_local.to_3x3().inverted() @ under  # the eye itself goes under the skin meanwhile
            now = [name for start, name in MOUTH_NOW.get(clip, [(0, "mouth")]) if start <= fr][-1]
            for name in MOUTHS:
                fold(rig.pose.bones[name], name == now)
            for one in (eye, lash, *(rig.pose.bones[name] for name in MOUTHS)):
                one.keyframe_insert("scale", frame=fr, group=one.name)
                one.keyframe_insert("location", frame=fr, group=one.name)


def clips(rig) -> None:
    k.build_clips(rig, idle_pose, keyed_move(ATTACK_KEYS), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": keyed_move(HIT_KEYS), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    act_face(rig)
    rig.animation_data.action = bpy.data.actions["idle"]
    bpy.context.scene.frame_set(0)


# ---- 6. together -----------------------------------------------------------------------------
LABELS = {  # what each part is called in the part map: (name, group)
    "body": ("Body", ""), "head": ("Head", ""), "crest": ("Crest", ""), "fins": ("ear fin", "Ear fins"), "fan": ("Tail fan", ""), "arm.L": ("Left arm", "Arms"), "arm.R": ("Right arm", "Arms"), "knob.L": ("Left wrist", "Arms"), "knob.R": ("Right wrist", "Arms"),
    "hand.L": ("Left hand", "Arms"), "hand.R": ("Right hand", "Arms"),
}


def owners(p: np.ndarray) -> tuple:
    """(the names of its parts, which of them each point of the skin belongs to)."""
    parts = part_fields(p)
    return list(parts), np.argmin(np.stack(list(parts.values()), axis=1), axis=1)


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
    """(where the skin is, its colours, its dark lines, its own light) for every pixel of its net."""
    p, n = f.where(body, size)
    on = np.nonzero(np.linalg.norm(n, axis=1) > 0.5)[0]
    colour, line, light = np.zeros((len(p), 3)), np.zeros(len(p)), np.zeros((len(p), 3))
    for some in np.array_split(on, max(1, len(on) // 200000)):
        colour[some], line[some], light[some] = paint(p[some], n[some])
    covered = np.zeros(len(p), bool)
    covered[on] = True
    return covered, *(f.picture(name, what, size) for name, what in (("Paint", colour), ("Lines", line), ("Light", light)))


def shade_with(colours, lines, light):
    def shade(sh: k.Shader) -> None:
        uv = sh.node("ShaderNodeTexCoord").outputs["UV"]

        def read(img):
            tex = sh.node("ShaderNodeTexImage", image=img, interpolation="Linear")
            sh.link(uv, tex.inputs["Vector"])
            return tex.outputs["Color"]

        sh.colour = read(colours)
        sh.add_height(sh.node_out_bw(read(lines)), -0.0018)  # the lines are sunk into its skin
        if hasattr(sh, "glow"):  # only the third bake paints light of its own (k.bake_glow)
            sh.glow = read(light)
    return shade


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = build_body()
    label(body)
    mark_out()
    f.lay_charts(body, net_pieces(body))
    k.uv_unwrap = lambda ob: None  # its net is laid; the bake would lay another
    covered, *pictures = paint_pictures(body, a.texture_size)
    k.paint_fields(body, lambda co, n: (0.0, 0.0, 0.0), lambda co, n: (0.0, 0.0, 0.0))
    shade = shade_with(*pictures)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.55, ao=0.26, top=0.05, rich=0.3, keep_paint=True)
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size, strength=1.0)
    for what in ("colour", "normal", "glow"):
        f.fill_round(f"{TITAN_ID}-{what}", covered)
    bvh = k.body_bvh(body)
    eye, lash, seat = build_eye(bvh, mats)
    mouths, mouth_at = build_mouths(bvh, mats)
    parts = [*eye, lash, *mouths.values()]
    print("triangles: skin", len(body.data.polygons), "parts", sum(len(p.vertices) - 2 for o in parts for p in o.data.polygons))
    rig = k.build_rig("Hackeen", bones(seat, mouth_at))
    k.skin_body(body, rig)
    set_weights(body)
    k.attach_parts(body, {"eye": eye, "lash": [lash], **{name: [ob] for name, ob in mouths.items()}})
    clips(rig)
    k.finish(TITAN_ID, a, body, rig, parts)


main()
