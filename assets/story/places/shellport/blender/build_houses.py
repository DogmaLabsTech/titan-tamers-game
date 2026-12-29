"""Builds Shellport's four enterable buildings out of house_kit's painted parts:
the River Inn, the River Shop, the Clinic and the Mill Gym, as assets/story/places/shellport/buildings/<name>.glb with
<name>-light.png and <name>-night.png, their baked shade and lamplight.

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/shellport/blender/build_houses.py --out assets/story/places/shellport/buildings [--only inn,shop] [--quick]

Each keeps its building's contract (place.gd's "buildings"; tests/story/test_place_shellport.gd checks it): its origin at
the footprint's middle on the ground, the door facing +z (south), and a "Door" mesh along +x from its origin, the hinge (the
doorway's west side, set back in its wall), with a dark hall behind it. Nothing but a low step stands outside the footprint
below a head's height. The furnished rooms inside (rooms.py) show when a building is cut away over the tamer.
The town's own look: round blue-grey river stones, weathered silver timber, logs, tin roofs with standing seams, mossy cedar.
"""

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "scripts", "story", "blender"))
import bpy  # noqa: E402,F401  (first: it brings bmesh and mathutils)
import bmesh  # noqa: E402
from build_hearth_houses import lantern, pot, rocking_chair  # noqa: E402
from house_kit import DOOR, GLOW, House, WHITE, at, fresh, pane_uv, shade  # noqa: E402
from house_paint import BANDS, SIZE, TEXEL  # noqa: E402
from mathutils import Vector  # noqa: E402
import rooms  # noqa: E402

# Footprint (x, height, z); the doorway's middle x, its wall's z and width; the door's hinge (x, z), width and height.
CONTRACT = {
    "inn": {"footprint": (5.93, 6.2, 4.46), "door": (0.7, 1.0, 1.0), "hinge": (0.22, 0.78), "leaf": (0.956, 2.18)},
    "shop": {"footprint": (6.5, 4.9, 4.5), "door": (1.5, 1.687, 1.0), "hinge": (1.02, 1.567), "leaf": (0.956, 2.23)},
    "clinic": {"footprint": (5.4, 8.2, 5.99), "door": (0.0, 2.0, 1.1), "hinge": (-0.53, 1.88), "leaf": (1.056, 2.58)},
    "gym": {"footprint": (8.2, 8.3, 7.95), "door": (0.0, 3.575, 1.6), "hinge": (-0.78, 3.305), "leaf": (1.556, 2.53)},
}
BUDGET = (3000, 14000)

STONE = "bcd2ea"            # over the sheet's field stones: blue-grey river cobble
STONE_CAP = "aab6be"
LOG, LOG_DARK, LOG_END = "c98a4c", "ab7038", "e6bd84"
CHINK = "f1e6cd"
CEDAR = "a8764a"
CEDAR_DARK = "74502f"
SILVER = "c3bbab"           # weathered boards
SILVER_DARK = "8d8474"
BRIDGE_RED = "b4482f"       # the covered bridge's red: the town's one warm signal colour
CREAM = "f6eedb"
TEAL = "3c9aa6"
BLUE = "3f78ad"
FOAM = "eef8f6"
IRON = "33363b"
BRASS = "e0b04c"
FLOUR = "f7f2e6"
HEART = "e2524f"


# ===================================================================== parts of this town
def tin(h: House, run: tuple, line: list, code: str, along: str = "x", pan: float = 0.4, thick: float = 0.06, under: str = "b9a488", edge: str = CREAM,
        cuts: tuple = (), seam: float = 1.13) -> None:
    """One side of a standing-seam tin roof: long pans, a raised seam between each two. `line` and `along` as House.slope's
    profile and along; `cuts`: [(x, z, nx, nz)...] upright planes that cut it (a hip), what lies on the n side is dropped."""
    put = (lambda a, o, u: at(a, u, o)) if along == "x" else (lambda a, o, u: at(o, u, a))
    pick = (lambda p: (p.x, -p.y)) if along == "x" else (lambda p: (-p.y, p.x))
    lens = [0.0]
    for (o0, u0), (o1, u1) in zip(line, line[1:]):
        lens.append(lens[-1] + math.hypot(o1 - o0, u1 - u0))
    way = 1.0 if line[-1][0] > line[0][0] else -1.0

    def down(o: float) -> float:
        for (o0, _u0), (o1, _u1), d0, d1 in zip(line, line[1:], lens, lens[1:]):
            if (o - o1) * way <= 1e-6:
                return d0 + (d1 - d0) * (o - o0) / (o1 - o0)
        return lens[-1]
    top, tall = BANDS["metal"]

    def lay(low: float, wide: float, shift: float):
        def spot(_f, loop) -> tuple:
            a, o = pick(loop.vert.co)
            t = min(max((a - low) / wide, 0.0), 1.0)
            return (down(o) * TEXEL / SIZE + shift, 1.0 - (top + 1.0 + t * (tall - 2.0)) / SIZE)
        return spot

    def finish(bm, colour_: str, uv=None, **how) -> None:
        for x, z, nx, nz in cuts:
            bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=at(x, 0, z), plane_no=at(nx, 0, nz), clear_outer=True, dist=1e-5)
        if bm.faces:
            h.add(bm, colour_, "metal", uv=uv, **how)
        else:
            bm.free()

    def strip(bm, a0: float, a1: float, lift0: float, lift1: float, look: Vector) -> None:
        rows = [(bm.verts.new(put(a0, o, u + lift0)), bm.verts.new(put(a1, o, u + lift1))) for o, u in line]
        for p, q in zip(rows, rows[1:]):
            f = bm.faces.new((p[0], p[1], q[1], q[0]))
            f.normal_update()
            if f.normal.dot(look) < 0:
                f.normal_flip()
    n = max(round((run[1] - run[0]) / pan), 1)
    step = (run[1] - run[0]) / n
    sky = Vector((0, 0, 1))
    side = put(1, 0, 0) - put(0, 0, 0)
    for k in range(n):
        a = run[0] + k * step
        bm = bmesh.new()
        strip(bm, a, a + step, thick, thick, sky)
        finish(bm, shade(code, h.rng.uniform(0.94, 1.06)), lay(a, step, h.rng.random()), soft=40.0)
    for k in range(n + 1):                                              # the seams
        a = min(max(run[0] + k * step, run[0] + 0.02), run[1] - 0.02)
        bm = bmesh.new()
        strip(bm, a - 0.02, a - 0.012, thick - 0.002, thick + 0.045, -side)
        strip(bm, a - 0.012, a + 0.012, thick + 0.045, thick + 0.045, sky)
        strip(bm, a + 0.012, a + 0.02, thick + 0.045, thick - 0.002, side)
        finish(bm, shade(code, seam), lay(a - 0.1, 0.2, h.rng.random()), soft=20.0)
    bm = bmesh.new()                                                    # what one sees from below, and its edges
    strip(bm, run[0], run[1], 0.0, 0.0, -sky)
    finish(bm, under, lay(run[0], run[1] - run[0], 0.0), soft=40.0)
    (o, u), (oi, _ui) = line[-1], line[-2]
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(put(a, o, u + e)) for a, e in ((run[0], -0.05), (run[1], -0.05), (run[1], thick + 0.008), (run[0], thick + 0.008))])
    f.normal_update()
    if f.normal.dot(put(0, way, 0) - put(0, 0, 0)) < 0:
        f.normal_flip()
    finish(bm, edge, lay(run[0], run[1] - run[0], 0.0), soft=10.0)
    if not cuts:
        for a, look in ((run[0], -side), (run[1], side)):
            bm = bmesh.new()
            for (o0, u0), (o1, u1) in zip(line, line[1:]):
                f = bm.faces.new([bm.verts.new(put(a, *c)) for c in ((o0, u0), (o1, u1), (o1, u1 + thick), (o0, u0 + thick))])
                f.normal_update()
                if f.normal.dot(look) < 0:
                    f.normal_flip()
            finish(bm, edge, lay(run[0], 1.0, 0.0), soft=10.0)


def face(h: House, outline: list, place: float, facing: str, code: str, paint: str, origin: float = 0.0) -> None:
    """A flat wall of any outline [(along, up)...], seen from `facing` (its run is x for south and north, z for east and west)."""
    flat = facing in ("south", "north")
    out = {"south": at(0, 0, 1), "north": at(0, 0, -1), "east": at(1, 0, 0), "west": at(-1, 0, 0)}[facing]
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(at(a, u, place) if flat else at(place, u, a)) for a, u in outline])
    f.normal_update()
    if f.normal.dot(out) < 0:
        f.normal_flip()
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    h.add(bm, code, paint, origin=origin, soft=10.0)


def arched(m: float, wide: float, low: float, high: float) -> list:
    """The gaps in a wall behind a round-headed window (House.window, head="arch"): stepped in, so that the wall neither
    fills the head of the arch nor shows a hole outside its casing."""
    w = wide / 2
    return [(m - w, m + w, low, high + 0.65 * w, True), (m - 0.78 * w, m + 0.78 * w, high + 0.65 * w, high + 0.9 * w, True), (m - 0.45 * w, m + 0.45 * w, high + 0.9 * w, high + w, True)]


def under_roof(line: list, inset: float = 0.0) -> list:
    """`line` (a roof's, eave to eave) let down a hair, as the top of the wall below it."""
    return [(a, u - inset) for a, u in line]


def footing(h: House, x: tuple, z: tuple, high: float, gap: tuple = (), out: float = 0.05, code: str = STONE, cap: bool = True) -> None:
    """A foot of river stones round a building, open in front between gap[0] and gap[1], with a worn ledge on it."""
    runs = [(x[0] - out, x[1] + out)] if not gap else [(x[0] - out, gap[0]), (gap[1], x[1] + out)]
    for run in runs:
        h.wall(run, (0.0, high), (z[1] + out, 0), code, "stone")
    h.wall((x[0] - out, x[1] + out), (0.0, high), (z[0] - out, 0), code, "stone", facing="north")
    h.wall((x[1] + out, 0), (0.0, high), (z[0] - out, z[1] + out), code, "stone", facing="east")
    h.wall((x[0] - out, 0), (0.0, high), (z[0] - out, z[1] + out), code, "stone", facing="west")
    if not cap:
        return
    y = (high - 0.03, high + 0.03)
    for run in runs:
        h.span(run, y, (z[1] - 0.02, z[1] + out + 0.02), STONE_CAP, "plaster", bevel=0.014, drop="nb")
    h.span((x[0] - out, x[1] + out), y, (z[0] - out - 0.02, z[0] + 0.02), STONE_CAP, "plaster", bevel=0.014, drop="sb")
    for s, wall in ((1, x[1]), (-1, x[0])):
        h.span(tuple(sorted((wall - s * 0.02, wall + s * (out + 0.02)))), y, (z[0] - out, z[1] + out), STONE_CAP, "plaster", bevel=0.014, drop="b")


def cobbles(h: House, run: tuple, line: float, along: str = "x", way: float = 1.0, gap: float = 0.34, size: tuple = (0.07, 0.13)) -> None:
    """Loose river stones along a wall's foot."""
    a = run[0]
    while a < run[1]:
        r = h.rng.uniform(*size)
        o = line + way * h.rng.uniform(-0.02, 0.05)
        spot = (a, r * 0.25, o) if along == "x" else (o, r * 0.25, a)
        h.ball(spot, r, h.rng.choice(["9fb0bd", "b9c3c6", "c9bfa8", "8f9fac"]), "plaster", sides=7, squash=(1.3, 0.8, 1.0) if along == "x" else (1.0, 0.8, 1.3))
        a += gap * h.rng.uniform(0.5, 1.7)


def half_log(h: House, a: tuple, b: tuple, r: float, facing: str, code: str) -> None:
    """The outer half of a log lying in a wall from Godot point a to b."""
    pa, pb = at(*a), at(*b)
    out = {"south": at(0, 0, 1), "north": at(0, 0, -1), "east": at(1, 0, 0), "west": at(-1, 0, 0)}[facing]
    way = (pb - pa).normalized()
    angles = [math.radians(d) for d in (-78, -38, 0, 38, 78)]
    bm = bmesh.new()
    rings = [[bm.verts.new(p + out * (r * math.cos(t)) + Vector((0, 0, r * math.sin(t)))) for t in angles] for p in (pa, pb)]
    for k in range(len(angles) - 1):
        f = bm.faces.new((rings[0][k], rings[1][k], rings[1][k + 1], rings[0][k + 1]))
        f.normal_update()
        if f.normal.dot(out) < 0:
            f.normal_flip()
    top, tall = BANDS["grain"]
    shift = h.rng.random()

    def lay(_f, loop) -> tuple:
        p = loop.vert.co
        t = 0.5 - 0.5 * min(max((p.z - pa.z) / r, -1.0), 1.0)
        return ((p - pa).dot(way) * TEXEL / SIZE + shift, 1.0 - (top + 1 + t * (tall - 2)) / SIZE)
    h.add(bm, code, uv=lay, soft=80.0)


def log_end(h: House, foot: tuple, long: float, r: float, axis: str, code: str, sides: int = 6) -> None:
    """A log's end sticking out past a corner, from `foot` along `axis` (south or east; long < 0: the other way), its sawn face pale."""
    x, y, z = foot
    way = at(0, 0, 1) if axis == "south" else at(1, 0, 0)
    side = at(1, 0, 0) if axis == "south" else at(0, 0, 1)
    tip = 1.0 if long > 0 else -1.0
    bm = bmesh.new()
    middle = at(x, y, z)
    n = sides
    round_ = [(side * math.cos(2 * math.pi * k / n + 0.5) + Vector((0, 0, 1)) * math.sin(2 * math.pi * k / n + 0.5)) * r for k in range(n)]
    rings = [[bm.verts.new(middle + way * d + q) for q in round_] for d in (0.0, long)]
    for k in range(n):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - middle - way * long / 2) < 0:
            f.normal_flip()
    h.add(bm, code, "grain", along=way, soft=70.0)
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(middle + way * long + q) for q in round_])
    f.normal_update()
    if f.normal.dot(way) * tip < 0:
        f.normal_flip()
    h.add(bm, LOG_END, "plaster")


def limb(h: House, points: list, r: float, code: str, sides: int = 5) -> None:
    """A peeled branch along `points`."""
    for a, b in zip(points, points[1:]):
        h.rod(a, b, r, code, "grain", sides=sides)


def disc(h: House, x: float, y: float, z: float, r: float, thick: float, code: str, sides: int = 14, paint: str = "plaster") -> None:
    h.lathe((x, y, z), [(r, 0.0), (r, thick * 0.6), (r * 0.94, thick), (0.0, thick)], code, paint, sides=sides, axis="south", soft=30.0)


def heart(h: House, x: float, y: float, z: float, size: float, code: str = HEART, thick: float = 0.04) -> None:
    pts = []
    for k in range(18):
        t = 2 * math.pi * k / 18
        pts.append((x + size * 0.5 * math.sin(t) ** 3, y + size * 0.5 * (0.8125 * math.cos(t) - 0.3125 * math.cos(2 * t) - 0.125 * math.cos(3 * t) - 0.0625 * math.cos(4 * t))))
    h.plate(pts, z, z + thick, code, "plaster", bevel=size * 0.05)


TROUT = [(-1.0, 0.27), (-0.86, 0.13), (-0.66, 0.085), (-0.42, 0.16), (-0.12, 0.235), (0.16, 0.25), (0.46, 0.215), (0.72, 0.14), (0.9, 0.05), (0.94, -0.01), (0.84, -0.06),
         (0.62, -0.15), (0.36, -0.205), (0.05, -0.225), (-0.25, -0.18), (-0.48, -0.1), (-0.66, -0.055), (-0.86, -0.12), (-1.0, -0.25), (-0.93, 0.0)]


def trout(h: House, x: float, y: float, z: float, long: float, thick: float = 0.07, back: bool = False, plain: str = "") -> None:
    """A carved rainbow trout, nose east, `long` from nose to tail, standing from z to z + thick. `plain`: all one colour (a vane)."""
    s = long / 1.94

    def put(shape: list, z0: float, z1: float, code: str, bevel: float = 0.0) -> None:
        h.plate([(x + a * s, y + u * s) for a, u in shape], z0, z1, plain or code, "plaster", bevel=bevel, back=back)
    put([(-0.12, 0.2), (0.0, 0.42), (0.3, 0.36), (0.3, 0.2)], z + 0.005, z + thick * 0.55, "c9683c")           # fins
    put([(0.32, -0.17), (0.16, -0.38), (0.02, -0.34), (0.08, -0.18)], z + 0.005, z + thick * 0.55, "e0894a")
    put([(-0.36, -0.1), (-0.52, -0.3), (-0.62, -0.25), (-0.56, -0.06)], z + 0.005, z + thick * 0.55, "e0894a")
    put(TROUT, z, z + thick, "7f9a4e", bevel=0.022 * s)
    if plain:
        return
    put([(-0.62, 0.035), (-0.2, 0.09), (0.3, 0.1), (0.62, 0.07), (0.6, -0.015), (0.2, -0.045), (-0.3, -0.03), (-0.62, 0.0)], z + thick - 0.004, z + thick + 0.008, "ef8a78")
    put([(-0.46, -0.075), (-0.2, -0.05), (0.2, -0.065), (0.62, -0.035), (0.84, -0.045), (0.6, -0.135), (0.34, -0.185), (0.05, -0.2), (-0.24, -0.16)], z + thick - 0.004, z + thick + 0.006, "f4e6bd")
    for a, u, r in ((-0.5, 0.1, 0.018), (-0.34, 0.14, 0.022), (-0.18, 0.17, 0.02), (-0.04, 0.135, 0.024), (0.1, 0.19, 0.02), (0.24, 0.145, 0.024), (0.38, 0.18, 0.018), (0.5, 0.125, 0.02), (-0.8, 0.1, 0.018), (-0.84, -0.06, 0.018)):
        disc(h, x + a * s, y + u * s, z + thick - 0.006, r * s, 0.012, "44542f", sides=6)
    disc(h, x + 0.73 * s, y + 0.045 * s, z + thick - 0.004, 0.042 * s, 0.014, "fff4d2", sides=10)
    disc(h, x + 0.735 * s, y + 0.045 * s, z + thick + 0.008, 0.024 * s, 0.01, "1f2322", sides=8)
    h.rod((x + 0.6 * s, y + 0.13 * s, z + thick + 0.004), (x + 0.57 * s, y - 0.1 * s, z + thick + 0.004), 0.009, "55692f", "plain", sides=4)


def paddle(h: House, foot: tuple, top: tuple, code: str, blade: str) -> None:
    """A canoe paddle flat against what stands north of it, its blade at `top`."""
    a, b = Vector(foot), Vector(top)
    way = (b - a).normalized()
    side = Vector((way.y, -way.x, 0.0))
    h.rod(foot, tuple(b - way * 0.42), 0.02, code, "grain", sides=6)
    pts = [(-0.02, 0.46), (-0.075, 0.33), (-0.085, 0.14), (-0.05, 0.02), (0.0, 0.0), (0.05, 0.02), (0.085, 0.14), (0.075, 0.33), (0.02, 0.46)]
    h.plate([((b + side * o - way * d).x, (b + side * o - way * d).y) for o, d in pts], b.z - 0.014, b.z + 0.014, blade, "grain", bevel=0.006, back=True)
    c = a
    h.rod(tuple(c - side * 0.06), tuple(c + side * 0.06), 0.022, code, "grain", sides=5)


def canoe(h: House, centre: tuple, long: float, hull: str, rim: str, along: str = "z") -> None:
    """A canoe hung keel up, its middle at `centre`, lying along z (or x)."""
    cx, cy, cz = centre
    n, m = 9, 7
    bm = bmesh.new()
    grid = []
    for i in range(n):
        t = 2.0 * i / (n - 1) - 1.0
        w = 0.33 * (1 - abs(t) ** 2.4) + 0.012
        deep = 0.3 * (1 - 0.1 * t * t)
        rise = 0.12 * abs(t) ** 3
        ring = []
        for k in range(m):
            q = math.pi * k / (m - 1)
            a, u = w * math.cos(q), deep * math.sin(q) ** 0.8 - rise
            ring.append(bm.verts.new(at(cx + a, cy + u, cz + t * long / 2) if along == "z" else at(cx + t * long / 2, cy + u, cz + a)))
        grid.append(ring)
    for p, q in zip(grid, grid[1:]):
        for k in range(m - 1):
            bm.faces.new((p[k], p[k + 1], q[k + 1], q[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    middle = max(bm.faces, key=lambda f: f.calc_center_median().z)
    if middle.normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    ends = at(0, 0, 1) if along == "z" else at(1, 0, 0)
    inner = bm.copy()                                                    # its hollow, seen from below
    for v in inner.verts:
        v.co = v.co.lerp(at(v.co.x if along == "x" else cx, cy, cz if along == "x" else -v.co.y), 0.05)
    bmesh.ops.reverse_faces(inner, faces=inner.faces)
    h.add(bm, hull, "trim", along=ends, soft=60.0)
    h.add(inner, CEDAR, "grain", along=ends, soft=60.0)
    for sgn in (-1, 1):                                                  # the gunwales
        pts = []
        for i in range(n):
            t = 2.0 * i / (n - 1) - 1.0
            w = sgn * (0.33 * (1 - abs(t) ** 2.4) + 0.012)
            u = cy - 0.12 * abs(t) ** 3
            pts.append((cx + w, u, cz + t * long / 2) if along == "z" else (cx + t * long / 2, u, cz + w))
        for a, b in zip(pts, pts[1:]):
            h.rod(a, b, 0.022, rim, "grain", square=True)
    for t in (-0.45, 0.0, 0.45):
        w = 0.33 * (1 - abs(t) ** 2.4)
        a = (cx - w, cy, cz + t * long / 2) if along == "z" else (cx + t * long / 2, cy, cz - w)
        b = (cx + w, cy, cz + t * long / 2) if along == "z" else (cx + t * long / 2, cy, cz + w)
        h.rod(a, b, 0.02, rim, "grain", square=True, wide=0.04)


def sack(h: House, x: float, y: float, z: float, size: float) -> None:
    """A full flour sack, tied with a red cord, a blue stripe round its middle."""
    s = size
    for shape, code in (([(0.0, 0.0), (0.16, 0.0), (0.21, 0.06), (0.2, 0.27), (0.1, 0.37), (0.045, 0.405), (0.12, 0.5), (0.0, 0.46)], "ecdcb8"), ([(0.213, 0.12), (0.216, 0.2)], BLUE), ([(0.062, 0.385), (0.062, 0.42)], BRIDGE_RED)):
        h.lathe((x, y, z), [(r * s, u * s) for r, u in shape], code, "plaster", sides=8, soft=70)


def lamplit(h: House, x: tuple, y: tuple, z: float) -> None:
    """A plain pane facing south with only a hanging lamp behind it: a transom, a lamp room."""
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(at(a, u, z)) for a, u in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1]))])
    bm.normal_update()
    h.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv("hall", 0.1 + 0.8 * (l.vert.co.x - x[0]) / (x[1] - x[0]), 0.5 - 0.44 * (l.vert.co.z - y[0]) / (y[1] - y[0])))


def downpipe(h: House, x: float, z: float, top: float, code: str, out: tuple) -> None:
    """A rain pipe down a wall, its foot kicked out along `out` (x, z)."""
    h.rod((x, top, z), (x, 0.2, z), 0.035, code, "metal", sides=6)
    h.rod((x, 0.22, z), (x + out[0] * 0.12, 0.07, z + out[1] * 0.12), 0.035, code, "metal", sides=6)
    for u in (0.8, top * 0.55, top - 0.3):
        h.rod((x, u - 0.02, z), (x, u + 0.02, z), 0.048, shade(code, 0.8), "metal", sides=6)


def planked_door(h: House, name: str, code: str, frame: str, depth: float = 0.05, planks: int = 5) -> tuple:
    """Starts the door: upright planks in a frame, built round its hinge. Returns (width, height, the frame's face)."""
    w, tall = CONTRACT[name]["leaf"]
    h.span((0, w), (0, tall), (0, depth), code, "trim", along=at(0, 1, 0), drop="s")
    for k in range(planks):
        a, b = w * k / planks, w * (k + 1) / planks
        h.span((a + 0.003, b - 0.003), (0, tall), (depth - 0.012, depth), shade(code, h.rng.uniform(0.93, 1.06)), "grain", bevel=0.006, drop="n", along=at(0, 1, 0))
    for a, b in ((0.0, 0.1), (w - 0.1, w)):
        h.span((a, b), (0, tall), (depth, depth + 0.022), frame, "trim", bevel=0.007, drop="n")
    return w, tall, depth + 0.022


def door_spot(name: str) -> tuple:
    x, z = CONTRACT[name]["hinge"]
    return x, 0.0, z


def begin(name: str, title: str, seed: int, half: float, back: float, base: float, top: float, wall: str, furnish, stone: bool = False) -> House:
    """A house with its dark hall and the furnished room inside it."""
    h = House(title, seed=seed)
    x, front, width = CONTRACT[name]["door"]
    deep = CONTRACT[name]["leaf"][0] + 0.12 + (front - CONTRACT[name]["hinge"][1])
    tall = CONTRACT[name]["leaf"][1] + 0.05
    h.hall(x, width / 2, front, deep, tall, front - CONTRACT[name]["hinge"][1])
    r = rooms.Room(h, seed)
    furnish(r, rooms.room(r, CONTRACT[name]["door"], deep, half, back, CONTRACT[name]["hinge"][1] - 0.03, base, top, wall, stone))
    return h


# ===================================================================== the River Inn
def inn() -> House:
    """The River Inn, home: a log lodge, its long green tin roof sweeping down over a deep porch, two little log gables in it, a
    river-stone chimney; a patchwork quilt on the rail, a paddle for a sign, rocking chairs."""
    dx, front, dw = CONTRACT["inn"]["door"]
    hx, back, base, course, r = 2.56, -1.98, 0.34, 0.298, 0.142
    h = begin("inn", "Inn", 1218, 2.4, back + 0.16, base - 0.04, 2.9, "efe3c6", rooms.inn_furniture)
    roof = "4f9272"
    ridge = (-0.5, 5.42)
    south = [ridge, (0.95, 3.93), (1.62, 3.33), (2.25, 2.9), (2.62, 2.73)]
    north = [ridge, (-1.6, 4.28), (-2.12, 3.8), (-2.45, 3.6)]
    x0, x1 = dx - dw / 2, dx + dw / 2
    footing(h, (-hx, hx), (back, front), base, (x0 - 0.12, x1 + 0.12))
    # ---- walls: cream chinking, and logs lying on it
    wins = {"south": [(-1.42, 1.0, 1.08, 2.12, "lamp"), (2.08, 0.5, 1.12, 2.08, "plant")], "north": [(-1.3, 0.84, 1.08, 2.06, "cafe"), (1.15, 0.84, 1.08, 2.06, "books")],
            "east": [(-0.5, 0.86, 1.08, 2.06, "cat")], "west": [(0.55, 0.5, 1.12, 2.06, "books")]}
    top = {"south": 3.86, "north": 3.72, "east": 3.7, "west": 3.7}
    span = {"south": (-hx, hx), "north": (-hx, hx), "east": (back, front), "west": (back, front)}
    place = {"south": front - 0.05, "north": back + 0.05, "east": hx - 0.05, "west": -hx + 0.05}
    door_top = 2.42
    for facing, (a, b) in span.items():
        gaps = [(m - w / 2, m + w / 2, lo, hi) for m, w, lo, hi, _k in wins[facing]]
        if facing == "south":
            gaps.append((x0 - 0.04, x1 + 0.04, base, door_top))
        flat = facing in ("south", "north")
        if flat:
            h.wall((a, b), (base, top[facing]), (place[facing], 0), CHINK, "plaster", gaps, facing=facing)
        else:
            h.wall((place[facing], 0), (base, top[facing]), (a, b), CHINK, "plaster", gaps, facing=facing)
        y = base + r * 0.92 + (0.0 if flat else course / 2)
        k = 0 if flat else 1
        while y + r * 0.7 < (3.66 if facing == "south" else top[facing]):
            cuts = [a]
            for m, w, lo, hi, _k in sorted(wins[facing]) + ([(dx, dw + 0.08, 0.0, door_top - 0.06, "")] if facing == "south" else []):
                if lo - 0.2 < y < hi + 0.1:
                    cuts += [m - w / 2 - 0.05, m + w / 2 + 0.05]
            cuts = sorted(cuts) + [b]
            code = shade((LOG, LOG_DARK)[k % 2], h.rng.uniform(0.94, 1.05))
            for s, e in zip(cuts[::2], cuts[1::2]):
                if e - s > 0.05:
                    half_log(h, (s, y, place[facing]) if flat else (place[facing], y, s), (e, y, place[facing]) if flat else (place[facing], y, e), r, facing, code)
            for s, corner in ((-1, a), (1, b)):                          # the ends, crossing at the corners
                if facing == "south" and y > 3.3:
                    continue
                long = s * h.rng.uniform(0.25, 0.29) * (0.45 if not flat and y > 3.2 else 1.0)      # short under the roof
                foot = (corner, y, place[facing] - (0.03 if facing == "south" else -0.03)) if flat else (place[facing] - (0.03 if facing == "east" else -0.03), y, corner)
                if not (facing in ("south", "north") and s < 0 and -1.3 < foot[2] < 0.3):
                    log_end(h, foot, long, r, "east" if flat else "south", code, 9 if facing in ("east", "west") and s > 0 else 6)      # rounder by the porch
            y += course
            k += 1
    # ---- gable ends: upright silver boards over the logs, a small window in each
    outline = [(back, 3.62), (front, 3.62), (front, 3.86), (0.95, 3.93), ridge, (-1.6, 4.28), (back, 3.92)]
    for s, facing in ((1, "east"), (-1, "west")):
        x = s * (hx - 0.01)
        face(h, outline, x, facing, SILVER, "batten", 3.62)
        h.span(tuple(sorted((x - s * 0.02, x + s * 0.12))), (3.53, 3.68), (back - 0.12, front + 0.02), CEDAR_DARK, "grain", bevel=0.014)
    h.window(-0.5, hx + 0.07, 0.62, (4.02, 4.64), "lamp", facing="east", frame=CREAM, casing=0.08, head="cap")
    # ---- windows and plank shutters in the bridge's red
    lift = 0.1
    for facing, items in wins.items():
        out = place[facing] + (lift if facing in ("south", "east") else -lift)
        for m, w, lo, hi, kind in items:
            h.window(m, out, w, (lo, hi), kind, facing=facing, frame=CREAM, bars=(1, 1) if w > 0.6 else (0, 1), casing=0.09, deep=0.1, head="flat" if facing == "north" else "cap",
                     box="geranium" if facing == "east" else "", shutters="")
            if w > 0.6:
                sw = 0.3
                with h._placed(m, out, facing):
                    for s in (-1, 1):
                        c = s * (w / 2 + 0.12 + sw / 2)
                        for k in range(3):
                            h.span((c - sw / 2 + sw * k / 3 + 0.004, c - sw / 2 + sw * (k + 1) / 3 - 0.004), (lo - 0.03, hi + 0.05), (0.05, 0.085), shade(BRIDGE_RED, h.rng.uniform(0.94, 1.08)), "grain", bevel=0.006 if facing == "south" else 0.0, drop="n",
                                   along=at(0, 1, 0))
                        for u in (lo + 0.12, hi - 0.16):
                            h.span((c - sw / 2 + 0.02, c + sw / 2 - 0.02), (u, u + 0.07), (0.085, 0.102), shade(BRIDGE_RED, 0.86), "trim", drop="n")
    # ---- the roof
    run = (-hx - 0.36, hx + 0.36)
    tin(h, run, south, roof, under="b98a56", edge=shade(roof, 0.8))
    tin(h, run, north, roof, under="b98a56", edge=shade(roof, 0.8))
    h.rod((run[0] - 0.02, ridge[1] + 0.09, ridge[0]), (run[1] + 0.02, ridge[1] + 0.09, ridge[0]), 0.05, shade(roof, 0.82), "metal", square=True, wide=0.13)
    for s in (-1, 1):                                                    # bargeboards, bent as the roof is
        x = s * (run[1] - 0.02)
        for line in (south, north):
            for (z0, u0), (z1, u1) in zip(line, line[1:]):
                h.rod((x, u0 - 0.03, z0), (x, u1 - 0.03, z1), 0.095, CREAM, "trim", square=True, wide=0.032)
        h.plate([(ridge[0] - 0.13, ridge[1] - 0.04), (ridge[0], ridge[1] - 0.2), (ridge[0] + 0.13, ridge[1] - 0.04), (ridge[0], ridge[1] + 0.1)], x - 0.045 * s, x + 0.045 * s, CREAM, facing="east", back=True)
        for z, u in ((-0.5, 5.1), (0.8, 3.84), (-1.7, 3.93)):            # poles' ends under the overhang
            log_end(h, (s * (hx - 0.05), u, z), s * 0.33, 0.085, "east", LOG_DARK)
        limb(h, [(s * (hx + 0.24), 4.5, -1.2), (s * (hx + 0.24), 4.62, -0.5), (s * (hx + 0.24), 4.5, 0.2)], 0.04, LOG_DARK)
        h.rod((s * (hx + 0.24), 4.6, -0.5), (s * (hx + 0.24), 5.25, -0.5), 0.04, LOG_DARK, "grain", sides=6)
    # ---- two little gables in the roof
    for m, w, kind in ((-1.42, 1.16, "cat"), (1.3, 0.98, "lamp")):
        z, eave, peak = 0.98, 4.66, 5.12 if w > 1.1 else 5.04
        face(h, [(m - w / 2, 3.8), (m + w / 2, 3.8), (m + w / 2, eave), (m, peak), (m - w / 2, eave)], z, "south", SILVER, "batten", 3.8)
        for s, facing in ((-1, "west"), (1, "east")):
            face(h, [(z, 3.8), (z, eave), (0.1, eave), (0.1, 3.8)], m + s * w / 2, facing, SILVER, "batten", 3.8)
            h.span((m + s * w / 2 - 0.05, m + s * w / 2 + 0.05), (3.9, eave), (z - 0.05, z + 0.03), CREAM, bevel=0.012, drop="b")
        h.window(m, z + 0.08, w * 0.56, (4.12, 4.68), kind, frame=CREAM, casing=0.07, bars=(1, 1))
        over = w / 2 + 0.17
        slope = (peak - eave) / (w / 2)
        for s in (-1, 1):
            tin(h, (-0.42, z + 0.2), [(m, peak + 0.02), (m + s * over, peak + 0.02 - slope * over)], roof, along="z", pan=0.4, thick=0.05, under="b98a56", edge=shade(roof, 0.8))
            h.rod((m + s * (over + 0.01), peak + 0.0 - slope * over, z + 0.19), (m, peak + 0.01, z + 0.19), 0.055, CREAM, "trim", square=True, wide=0.026)
        h.plate([(m - 0.09, peak - 0.03), (m, peak - 0.13), (m + 0.09, peak - 0.03), (m, peak + 0.07)], z + 0.19, z + 0.225, CREAM)
        h.rod((m, peak + 0.075, -0.4), (m, peak + 0.075, z + 0.23), 0.032, shade(roof, 0.82), "metal", square=True, wide=0.07)
    # ---- the porch: boards, log posts with forked arms, a beam, a twig rail
    deck, edge, pz = 0.12, 2.2, 2.03
    n = 19
    for k in range(n):
        a = -hx - 0.3 + k * (2 * hx + 0.6) / n
        h.span((a + 0.005, a + (2 * hx + 0.6) / n - 0.005), (deck - 0.05, deck), (front, edge), shade("b98f64", h.rng.uniform(0.9, 1.08)), "grain", drop="nb", along=at(0, 0, 1))
    h.span((-hx - 0.3, hx + 0.3), (0.0, deck - 0.04), (edge - 0.09, edge - 0.03), STONE, "stone", drop="nt")
    for s in (-1, 1):
        h.span(tuple(sorted((s * (hx + 0.29), s * (hx + 0.23)))), (0.0, deck - 0.04), (front, edge - 0.04), STONE, "stone", drop="t")
    posts, beam = (-2.68, -0.3, 1.62, 2.68), 2.78
    for px in posts:
        h.lathe((px, 0.0, pz), [(0.15, 0.0), (0.16, 0.2), (0.12, 0.26)], STONE, "stone", sides=9, soft=30.0)
        h.lathe((px, 0.2, pz), [(0.112, 0.0), (0.1, 0.8), (0.108, 1.2), (0.094, 1.9), (0.1, beam - 0.2)], LOG, "grain", sides=8)
        for s in (-1, 1):
            if abs(px + s * 0.4) < 2.75:
                limb(h, [(px + s * 0.05, 2.05, pz), (px + s * 0.22, 2.4, pz), (px + s * 0.5, beam - 0.03, pz)], 0.05, LOG_DARK)
    h.lathe((-2.92, beam + 0.02, pz), [(0.115, 0.0), (0.12, 2.9), (0.115, 5.84)], LOG_DARK, "grain", sides=8, axis="east")
    for s in (-1, 1):
        log_end(h, (s * 2.86, beam + 0.02, pz), s * 0.1, 0.122, "east", LOG_DARK)
        h.lathe((s * 2.68, beam - 0.01, front), [(0.09, 0.0), (0.09, pz - front)], LOG_DARK, "grain", sides=7, axis="south")
    for k in range(9):                                                   # the porch roof's poles
        x = -2.6 + k * 0.65
        limb(h, [(x, 3.76, 1.0), (x, 3.24, 1.6), (x, 2.67, 2.52)], 0.045, LOG, 5)
    for a, b in ((posts[0], posts[1]), (posts[2], posts[3])):
        h.lathe((a, 0.92, pz), [(0.052, 0.0), (0.052, b - a)], LOG, "grain", sides=7, axis="east")
        h.lathe((a, 0.27, pz), [(0.042, 0.0), (0.042, b - a)], LOG_DARK, "grain", sides=6, axis="east")
        bays = max(round((b - a) / 0.6), 1)
        for k in range(bays):
            s, e = a + 0.08 + (b - a - 0.16) * k / bays, a + 0.08 + (b - a - 0.16) * (k + 1) / bays
            limb(h, [(s, 0.28, pz), (e, 0.9, pz)], 0.024, LOG, 5)
            limb(h, [(s, 0.9, pz + 0.02), (e, 0.28, pz + 0.02)], 0.024, LOG_DARK, 5)
    for s in (-1, 1):
        for u, g in ((0.92, 0.05), (0.27, 0.04)):
            h.lathe((s * 2.68, u, front), [(g, 0.0), (g, pz - front)], LOG, "grain", sides=6, axis="south")
        limb(h, [(s * 2.68, 0.28, front + 0.05), (s * 2.68, 0.9, pz - 0.1)], 0.024, LOG, 5)
        limb(h, [(s * 2.7, 0.9, front + 0.05), (s * 2.7, 0.28, pz - 0.1)], 0.024, LOG_DARK, 5)
    # ---- the doorway: split-log posts and a heavy lintel, two lanterns
    for s, a in ((-1, x0), (1, x1)):
        h.span(tuple(sorted((a, a + s * 0.15))), (deck, 2.32), (front - 0.24, front + 0.13), CEDAR_DARK, "grain", bevel=0.02, drop="nb")
    h.span((x0, x1), (2.2, 2.34), (front - 0.24, front + 0.02), CEDAR_DARK, "grain", drop="n")
    h.lathe((x0 - 0.3, 2.44, front + 0.03), [(0.14, 0.0), (0.145, 0.8), (0.14, dw + 0.6)], LOG_DARK, "grain", sides=8, axis="east")
    for s, a in ((-1, x0 - 0.3), (1, x1 + 0.34)):
        log_end(h, (a - s * 0.02, 2.44, front + 0.03), s * 0.03, 0.15, "east", LOG_DARK)
    for x in (x0 - 0.36, x1 + 0.32):
        lantern(h, x, 1.86, front + 0.1, 1.15)
    # ---- the chimney: river stones, wider at its foot, a slab on small stones over the flue
    cz, w0, w1 = -0.5, 0.5, 0.36
    west = -2.95
    h.span((west, -hx + 0.1), (0.0, 1.9), (cz - w0, cz + w0), STONE, "stone", drop="be", bevel=0.04)
    h.plate([(cz - w0, 1.9), (cz + w0, 1.9), (cz + w1, 2.45), (cz - w1, 2.45)], -hx + 0.1, west, STONE, "stone", facing="east")
    h.span((west + 0.02, -hx + 0.3), (2.42, 6.05), (cz - w1, cz + w1), STONE, "stone", drop="b", bevel=0.04)
    h.span((west - 0.04, -hx + 0.36), (5.92, 6.06), (cz - w1 - 0.06, cz + w1 + 0.06), STONE_CAP, "plaster", bevel=0.03)
    for a, b in ((west + 0.12, cz - 0.24), (west + 0.12, cz + 0.24), (-hx + 0.2, cz - 0.24), (-hx + 0.2, cz + 0.24)):
        h.span((a - 0.07, a + 0.07), (6.05, 6.2), (b - 0.07, b + 0.07), "a9b6c0", "plaster", bevel=0.02, drop="b")
    h.span((west + 0.0, -hx + 0.32), (6.2, 6.28), (cz - w1, cz + w1), "8f9ba4", "plaster", bevel=0.025)
    for k in range(17):                                                  # stones that stand out at its corners
        y = 0.16 + k * 0.345
        wide = w0 if y < 1.9 else w1
        s = 1 if k % 2 else -1
        if y > 5.8 or 1.8 < y < 2.5:
            continue
        h.ball((west + 0.05, y, cz + s * (wide - 0.05)), h.rng.uniform(0.12, 0.15), h.rng.choice(["9db0c0", "b7c4cc", "cabfa6"]), "plaster", sides=6, squash=(0.8, 0.75, 1.15))
    # ---- signs of life
    quilt = ["f08cb4", "fff4e6", "d9608f", "49a3ad", "ffc3d6", "f3cf55"]
    for i in range(9):
        for j in range(3):
            h.span((-2.42 + i * 0.2, -2.22 + i * 0.2), (0.77 - j * 0.19, 0.96 - j * 0.19), (pz + 0.075, pz + 0.092), quilt[(i * 2 + j * 3) % 6], "plaster", drop={0: "netb", 8: "nwtb"}.get(i, "newtb"))
        h.span((-2.42 + i * 0.2, -2.22 + i * 0.2), (0.955, 0.985), (pz - 0.075, pz + 0.09), quilt[(i * 2 + 4) % 6], "plaster", drop="b" if i in (0, 8) else "bew")
    rocking_chair(h, -1.95, front + 0.5, deck, 12, True)
    rocking_chair(h, -0.85, front + 0.5, deck, -14, False)
    for x, z, y, turn in ((2.2, front + 0.3, deck, 0),):                 # split wood in a neat stack by the wall
        for row, count in enumerate((4, 3, 2)):
            for k in range(count):
                c = x - 0.02 + (k - (count - 1) / 2) * 0.17
                log_end(h, (c, y + 0.085 + row * 0.15, z - 0.17), 0.36 + h.rng.uniform(-0.02, 0.03), 0.082, "south", CEDAR)
    h.span((dx - 0.42, dx + 0.42), (deck, deck + 0.018), (front + 0.18, front + 0.66), "3f7f86", "plaster", drop="b", bevel=0.008)
    h.words("Welcome", (dx, deck + 0.018, front + 0.42), 0.2, "fff4dc", 0.74, facing="up")
    pot(h, x1 + 0.3, front + 0.62, deck, 0.7, "d2774c", "daisy")
    for sx, lean in ((x0 - 0.2, -0.04), (x0 - 0.27, 0.03)):              # two fishing rods against the wall
        h.rod((sx, deck, front + 0.4), (sx + lean, 2.0, front + 0.17), 0.011, "5a3a22", "grain", sides=5)
        h.rod((sx, deck + 0.02, front + 0.4), (sx + lean * 0.15, deck + 0.3, front + 0.37), 0.02, "d9b27a", "plaster", sides=6)
        h.lathe((sx + 0.0, deck + 0.36, front + 0.37), [(0.035, 0.0), (0.035, 0.05)], IRON, "metal", sides=7, axis="south")
    # The paddle that is its sign, hung from the beam.
    sx, sy, sz, big = 0.66, 2.38, pz + 0.17, 1.12
    blade = [(-0.62, 0.0), (-0.56, 0.13), (-0.36, 0.2), (0.1, 0.215), (0.42, 0.17), (0.56, 0.06), (0.98, 0.045), (0.98, -0.045), (0.56, -0.06), (0.42, -0.17), (0.1, -0.215), (-0.36, -0.2), (-0.56, -0.13)]
    blade = [(sx - (0.18 + a) * big, sy + u * big) for a, u in blade]
    h.plate(blade, sz - 0.025, sz + 0.025, "e0ab66", "grain", bevel=0.014, back=True)
    h.words("River Inn", (sx - 0.09, sy + 0.055, sz + 0.027), 0.27, "4a2a18", 1.04)
    h.words("Rest here.", (sx - 0.09, sy - 0.13, sz + 0.027), 0.135, "8a3a26", 0.7)
    for x in (sx - 0.5, sx + 0.36):
        h.rod((x, sy + 0.16, sz), (x, beam + 0.02, sz - 0.05), 0.011, IRON, "metal", sides=4)
    # ---- the back: a pipe, a rack of oars
    downpipe(h, hx - 0.35, back - 0.17, 3.55, "8a9a94", (0, -1))
    # ---- what grows on it
    h.vine([(west - 0.01, 0.1, cz + 0.36), (west - 0.01, 0.9, cz + 0.3), (west - 0.01, 1.8, cz + 0.12), (west - 0.01, 2.9, cz + 0.06), (west - 0.01, 3.9, cz - 0.1)], ("ivy", "ivy", "bush2"), (0.56, 0.24), facing=-90, spread=0.17,
           out=0.012, gap=0.17, lift=0.006)
    h.vine([(west - 0.01, 0.1, cz - 0.36), (west - 0.01, 0.8, cz - 0.3), (west - 0.01, 1.4, cz - 0.33)], ("ivy",), (0.44, 0.2), facing=-90, spread=0.1, out=0.012, gap=0.18, lift=0.006)
    h.vine([(posts[3], 0.1, pz + 0.12), (posts[3], 1.1, pz + 0.12), (posts[3] - 0.02, 2.1, pz + 0.12), (posts[3] - 0.2, 2.66, pz + 0.14)], ("rose", "bush", "rose", "ivy"), (0.36, 0.22), spread=0.08, out=0.03, gap=0.1)
    side = hx + 0.12
    for s in (-1, 1):
        for lo, hi in (((back, front - 0.1),) if s > 0 else ((back, cz - w0 - 0.1), (cz + w0 + 0.1, front - 0.1))):
            h.tufts((lo, hi), s * side, along="z", way=s, kinds=("tuft", "fern", "hosta"), gap=0.24)
    for z, kind, size in ((back + 0.4, "hydrangea", 0.24), (0.55, "hydrangea", 0.26)):
        h.bush((hx + 0.14, -0.03, z), size, kind, cards=4, half="w")
    h.bush((-hx - 0.12, -0.03, 0.55), 0.22, "pink", cards=4, half="e")
    h.tufts((-hx, hx), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta", "fern"), gap=0.26, size=(0.14, 0.24))
    h.tufts((-hx - 0.2, x0 - 0.2), edge + 0.02, along="x", way=1, kinds=("tuft", "hosta", "tuft", "fern"), gap=0.2, size=(0.14, 0.24))
    h.tufts((x1 + 0.2, hx + 0.2), edge + 0.02, along="x", way=1, kinds=("tuft", "hosta"), gap=0.2, size=(0.14, 0.24))
    cobbles(h, (-hx - 0.2, x0 - 0.3), edge - 0.02, gap=0.45)
    cobbles(h, (x1 + 0.3, hx + 0.2), edge - 0.02)
    # ---- the door: planks, a small window, iron straps
    h.part = DOOR
    with h.moved(*door_spot("inn")):
        w, tall, f = planked_door(h, "inn", BRIDGE_RED, shade(BRIDGE_RED, 0.86))
        for a, b in ((0.0, 0.14), (0.92, 1.04), (tall - 0.12, tall)):
            h.span((0.1, w - 0.1), (a, b), (0.05, f), shade(BRIDGE_RED, 0.86), "trim", bevel=0.006, drop="new")
        with h.moved(w / 2, 0, 0):
            h.span((-0.29, 0.29), (1.18, 1.95), (0.05, f + 0.012), CREAM, "trim", bevel=0.008, drop="n")
            h._pane((-0.235, 0.235), (1.235, 1.895), f + 0.014, "cafe")
            h.span((-0.012, 0.012), (1.235, 1.895), (f + 0.014, f + 0.026), CREAM, drop="ntb")
            h.span((-0.235, 0.235), (1.55, 1.575), (f + 0.014, f + 0.026), CREAM, drop="new")
        for u in (0.3, 1.06):
            h.span((0.02, 0.52), (u, u + 0.055), (f, f + 0.012), IRON, "metal", bevel=0.004, drop="n")
            disc(h, 0.53, u + 0.027, f, 0.045, 0.012, IRON, sides=8, paint="metal")
        h.span((w - 0.085, w - 0.03), (0.92, 1.14), (f, f + 0.01), IRON, "metal", drop="n")
        h.lathe((w - 0.058, 1.03, f), [(0.012, 0), (0.012, 0.03), (0.032, 0.042), (0.03, 0.062), (0.0, 0.07)], BRASS, "metal", sides=8, axis="south")
    h.part = 0
    return h


# ===================================================================== the River Shop
def shop() -> House:
    """The River Shop: forest-green boards behind a tall false front with an arched top and a carved trout leaping across it, a
    silver tin roof, a porch, a bay window full of lures, an orange canoe hung under the east eave."""
    dx, front, dw = CONTRACT["shop"]["door"]
    hx, back, base = 2.95, -2.1, 0.3
    h = begin("shop", "Shop", 1217, 2.8, back + 0.14, base - 0.04, 2.95, "cfe0c4", rooms.shop_goods)
    green, green_dark, tin_code = "3f7f5a", "2f6246", "c2cdcf"
    x0, x1 = dx - dw / 2, dx + dw / 2
    line = [(0.0, 4.2), (1.9, 3.42), (2.95, 3.08), (3.32, 3.02)]
    footing(h, (-hx, hx), (back, front), base, (x0 - 0.12, x1 + 0.12))
    # ---- three plain sides of upright boards
    wins = {"east": [(-0.45, 0.9, 1.05, 1.95, "shop")], "west": [(-0.2, 0.9, 1.05, 2.0, "works")], "north": [(-1.55, 0.8, 1.15, 2.05, "books")]}

    def holes(items: list) -> list:
        return [(m - w / 2, m + w / 2, lo, hi) for m, w, lo, hi, _k in items]
    h.wall((hx, 0), (base, 3.1), (back, front), green, "batten", holes(wins["east"]), facing="east")
    h.wall((-hx, 0), (base, 3.1), (back, front), green, "batten", holes(wins["west"]), facing="west")
    h.wall((-hx, hx), (base, 3.1), (back, 0), green, "batten", holes(wins["north"]), facing="north")
    face(h, [(-hx, 3.1), (hx, 3.1), (1.9, 3.44), (0, 4.22), (-1.9, 3.44)], back, "north", green, "batten", base)
    for facing, items in wins.items():
        place = {"east": hx, "west": -hx, "north": back}[facing]
        for m, w, lo, hi, kind in items:
            h.window(m, place, w, (lo, hi), kind, facing=facing, frame=CREAM, head="cap", bars=(1, 1), box="daisy" if facing == "west" else "")
    for sx in (-1, 1):
        for z, sz in ((back, -1),):
            h.span(tuple(sorted((sx * hx + sx * 0.035, sx * hx - sx * 0.1))), (base + 0.02, 3.1), (z - 0.035, z + 0.1), CREAM, bevel=0.012, drop="tb")
    # ---- the false front
    wide = 3.12
    arch = [(1.8 * math.cos(math.pi * k / 14), 4.28 + 0.62 * math.sin(math.pi * k / 14)) for k in range(15)]
    h.wall((-wide, wide), (base, 3.0), (front, 0), green, "batten", [(x0 - 0.04, x1 + 0.04, base, 2.66)])
    face(h, [(-wide, 3.0), (wide, 3.0), (wide, 3.98), (2.0, 3.98), (2.0, 4.28), *arch, (-2.0, 4.28), (-2.0, 3.98), (-wide, 3.98)], front, "south", green, "siding", 3.0)
    back_z = front - 0.16
    face(h, [(-wide, 3.0), (wide, 3.0), (wide, 3.98), (2.0, 3.98), (2.0, 4.28), *arch, (-2.0, 4.28), (-2.0, 3.98), (-wide, 3.98)], back_z, "north", green_dark, "batten", 3.0)
    for sx in (-1, 1):                                                   # its sides, its stepped and arched top under a cornice
        h.span(tuple(sorted((sx * (wide - 0.17), sx * (wide + 0.05)))), (base + 0.02, 3.98), (back_z - 0.02, front + 0.055), CREAM, bevel=0.016, drop="b")
        h.span(tuple(sorted((sx * (wide - 0.22), sx * (wide + 0.09)))), (3.72, 3.8), (back_z - 0.05, front + 0.09), CREAM, bevel=0.016)
        h.span(tuple(sorted((sx * 1.98, sx * (wide + 0.12)))), (3.98, 4.09), (back_z - 0.03, front + 0.13), CREAM, bevel=0.02)
        h.span(tuple(sorted((sx * 1.9, sx * 2.06))), (3.98, 4.28), (back_z - 0.02, front + 0.05), CREAM, bevel=0.014, drop="b")
        h.span(tuple(sorted((sx * 1.74, sx * 2.14))), (4.27, 4.37), (back_z - 0.03, front + 0.12), CREAM, bevel=0.02)
        h.lathe((sx * 2.55, 4.09, front - 0.04), [(0.075, 0.0), (0.05, 0.05), (0.1, 0.15), (0.085, 0.24), (0.0, 0.33)], CREAM, sides=9)
    for (xa, ya), (xb, yb) in zip(arch, arch[1:]):
        h.rod((xa, ya + 0.045, (back_z + front) / 2 + 0.04), (xb, yb + 0.045, (back_z + front) / 2 + 0.04), 0.05, CREAM, "trim", square=True, wide=0.17)
    for k in range(13):                                                  # little blocks under the name board's shelf
        bx = -2.28 + k * 0.38
        h.span((bx - 0.045, bx + 0.045), (3.86, 3.93), (front, front + 0.06), CREAM, drop="nt")
    h.span((-2.45, 2.45), (3.92, 3.98), (front, front + 0.1), CREAM, bevel=0.014, drop="n")
    h.sign("River Shop", (0.0, 3.52, front + 0.005), 4.3, 0.62, "24523c", "ffe6a0", BRASS, deep=0.06, size=0.5)
    trout(h, 0.02, 4.42, front + 0.03, 2.5, 0.11)
    for a in (-0.7, 0.65):                                               # the irons it hangs on
        h.rod((a, 4.4, front), (a, 4.4, front + 0.05), 0.03, IRON, "metal")
    # ---- the roof behind
    run = (back - 0.32, back_z + 0.02)
    for s in (-1, 1):
        tin(h, run, [(s * o, u) for o, u in line], tin_code, along="z", under="b9a488", edge=CREAM)
        for (o0, u0), (o1, u1) in zip(line, line[1:]):
            h.rod((s * o0, u0 - 0.02, run[0] + 0.02), (s * o1, u1 - 0.02, run[0] + 0.02), 0.08, CREAM, "trim", square=True, wide=0.03)
        for k in range(6):                                               # rafter tails
            z = back + 0.15 + k * 0.62
            h.rod((s * 2.9, 3.03, z), (s * 3.26, 2.96, z), 0.04, CREAM, "trim", square=True, wide=0.032)
    h.plate([(-0.13, 4.17), (0.0, 4.02), (0.13, 4.17), (0.0, 4.28)], run[0] + 0.045, run[0] - 0.035, CREAM)
    h.rod((0, 4.29, run[0]), (0, 4.29, run[1]), 0.045, shade(tin_code, 0.85), "metal", square=True, wide=0.12)
    h.lathe((-1.75, 3.4, -1.1), [(0.1, 0.0), (0.1, 1.25)], "55606a", "metal", sides=9)      # the stove's pipe
    h.lathe((-1.75, 3.46, -1.1), [(0.2, 0.0), (0.12, 0.12)], "7c868c", "metal", sides=9)
    h.lathe((-1.75, 4.68, -1.1), [(0.19, 0.0), (0.2, 0.03), (0.03, 0.17), (0.0, 0.17)], "55606a", "metal", sides=9, soft=30)
    # ---- the porch
    deck, edge, pz = 0.12, 2.2, 2.05
    n = 20
    for k in range(n):
        a = -wide + k * 2 * wide / n
        h.span((a + 0.005, a + 2 * wide / n - 0.005), (deck - 0.05, deck), (front, edge), shade("a98f70", h.rng.uniform(0.9, 1.08)), "grain", drop="nb", along=at(0, 0, 1))
    h.span((-wide, wide), (0.0, deck - 0.04), (edge - 0.09, edge - 0.03), STONE, "stone", drop="nt")
    for s in (-1, 1):
        h.span(tuple(sorted((s * wide, s * (wide - 0.06)))), (0.0, deck - 0.04), (front, edge - 0.04), STONE, "stone", drop="t")
    beam, posts = 2.6, (-wide + 0.12, 0.66, 2.32, wide - 0.12)
    for px in posts:
        h.span((px - 0.1, px + 0.1), (deck, deck + 0.75), (pz - 0.1, pz + 0.1), CREAM, bevel=0.016, drop="b")
        h.span((px - 0.125, px + 0.125), (deck + 0.73, deck + 0.8), (pz - 0.125, pz + 0.125), CREAM, bevel=0.016)
        h.span((px - 0.07, px + 0.07), (deck + 0.8, beam), (pz - 0.07, pz + 0.07), CREAM, bevel=0.02, drop="tb")
        h.span((px - 0.1, px + 0.1), (beam - 0.12, beam), (pz - 0.1, pz + 0.1), CREAM, bevel=0.016, drop="t")
        for way in (-1, 1):
            if abs(px + way * 0.3) < wide and not (px > 2.0 and px + way * 0.3 > 2.4):
                h.plate([(px + way * 0.07, beam), (px + way * 0.42, beam), (px + way * 0.4, beam - 0.09), (px + way * 0.22, beam - 0.14), (px + way * 0.16, beam - 0.3), (px + way * 0.07, beam - 0.36)], pz - 0.024, pz + 0.024, BRIDGE_RED, back=True)
    h.span((-wide - 0.03, wide + 0.03), (beam, beam + 0.17), (pz - 0.08, pz + 0.08), CREAM, bevel=0.014, drop="t")
    for s in (-1, 1):
        h.span(tuple(sorted((s * (wide - 0.05), s * (wide - 0.19)))), (beam, beam + 0.17), (front, pz - 0.07), CREAM, drop="ns")
    tin(h, (-wide - 0.18, wide + 0.18), [(front, 3.0), (2.1, 2.87), (2.52, 2.8)], tin_code, under="cfe3dc", edge=CREAM, thick=0.05)
    h.span((-wide + 0.2, wide - 0.2), (3.0, 3.1), (front, front + 0.04), CREAM, bevel=0.012, drop="nb")
    for k in range(11):
        bx = -wide + 0.12 + k * (2 * wide - 0.24) / 10
        h.span((bx - 0.03, bx + 0.03), (beam + 0.1, beam + 0.18), (pz + 0.07, 2.46), CREAM, drop="nt")
    # ---- the bay window: panelled below, three big panes with small ones over them, lures hung in it
    bx0, bx1, bz = -2.62, 0.22, front + 0.24
    h.span((bx0, bx1), (deck, 0.82), (front, bz), green, "trim", drop="nbt")
    h.span((bx0 - 0.03, bx1 + 0.03), (deck, deck + 0.1), (front, bz + 0.02), CREAM, bevel=0.012, drop="nb")
    h.span((bx0 - 0.06, bx1 + 0.06), (0.8, 0.89), (front, bz + 0.07), CREAM, bevel=0.018, drop="n")
    h.span((bx0 - 0.02, bx1 + 0.02), (2.34, 2.5), (front, bz + 0.02), CREAM, bevel=0.014, drop="n")
    h.span((bx0 - 0.08, bx1 + 0.08), (2.5, 2.57), (front, bz + 0.09), CREAM, bevel=0.018, drop="n")
    cuts = [bx0 + (bx1 - bx0) * k / 3 for k in range(4)]
    with h._placed(0.0, bz, "south"):
        for k, (a, b) in enumerate(zip(cuts, cuts[1:])):
            h._pane((a + 0.04, b - 0.04), (0.89, 1.98), -0.05, "shop", flip=k == 1)
            lamplit(h, (a + 0.04, b - 0.04), (2.05, 2.34), -0.05)
            h.span((a + 0.13, b - 0.13), (0.3, 0.72), (0.0, 0.014), shade(green, 1.12), "trim", bevel=0.01, drop="n")
            h.span(((a + b) / 2 - 0.011, (a + b) / 2 + 0.011), (2.05, 2.34), (-0.05, -0.02), CREAM, drop="ntb")
        for k, c in enumerate(cuts):
            h.span((c - 0.055 + (0.055 if k == 0 else 0), c + 0.055 - (0.055 if k == 3 else 0)), (0.89, 2.34), (-0.24 if k in (0, 3) else -0.06, 0.02), CREAM, bevel=0.01, drop="tbn")
        h.span((bx0, bx1), (1.97, 2.06), (-0.05, 0.008), CREAM, drop="new")
        for k in range(9):                                               # flies and lures on a line
            c = bx0 + 0.22 + k * 0.3
            if min(abs(c - q) for q in cuts) < 0.08:
                continue
            code = ["e8742f", "f0c83c", "3d9aa6", "ee86b2", "c8452f", "fff4e6"][k % 6]
            u = 1.72 + 0.06 * math.sin(k * 2.1)
            h.rod((c, 1.97, -0.03), (c, u + 0.05, -0.03), 0.004, IRON, "plain", sides=3)
            h.plate([(c - 0.075, u + 0.05), (c - 0.02, u + 0.015), (c + 0.035, u + 0.045), (c + 0.07, u), (c + 0.035, u - 0.04), (c - 0.02, u - 0.015), (c - 0.075, u - 0.05)], -0.04, -0.02, code, "plaster")
    # ---- the doorway, a bell on a spring, two lanterns
    for a, b in ((x0 - 0.13, x0), (x1, x1 + 0.13)):
        h.span((a, b), (deck, 2.66), (front - 0.13, front + 0.055), CREAM, bevel=0.012, drop="nt")
        h.span((a - 0.012, b + 0.012), (deck, deck + 0.2), (front, front + 0.075), CREAM, bevel=0.012, drop="nb")
    h.span((x0 - 0.02, x1 + 0.02), (2.25, 2.33), (front - 0.13, front + 0.05), CREAM, bevel=0.01, drop="n")
    with h._placed(dx, front, "south"):
        lamplit(h, (-dw / 2, dw / 2), (2.33, 2.6), -0.04)
    h.span((x0 - 0.15, x1 + 0.15), (2.6, 2.7), (front - 0.05, front + 0.07), CREAM, bevel=0.012, drop="n")
    h.span((x0 - 0.2, x1 + 0.2), (2.7, 2.76), (front, front + 0.13), CREAM, bevel=0.016, drop="n")
    limb(h, [(x1 - 0.1, 2.3, front + 0.04), (x1 - 0.1, 2.34, front + 0.13), (x1 - 0.1, 2.27, front + 0.2)], 0.008, IRON, 4)
    h.lathe((x1 - 0.1, 2.14, front + 0.2), [(0.07, 0.0), (0.055, 0.03), (0.04, 0.09), (0.0, 0.13)], BRASS, "metal", sides=9)
    for x in (x0 - 0.27, x1 + 0.27):
        lantern(h, x, 1.88, front + 0.0, 1.15)
    # ---- signs of life
    ring = (2.64, 1.28, front)                                           # a life ring on the wall
    h.arch((ring[0], ring[1]), 0.13, 0.27, front + 0.01, front + 0.09, "f07a3c", "plaster", sides=14, start=0.0, end=2 * math.pi)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        c, s = math.cos(a), math.sin(a)
        h.rod((ring[0] + 0.12 * c, ring[1] + 0.12 * s, front + 0.06), (ring[0] + 0.28 * c, ring[1] + 0.28 * s, front + 0.06), 0.04, "fff6e6", "plaster", square=True, wide=0.05)
    h.span((2.42, 2.94), (deck, deck + 0.38), (front + 0.05, front + 0.4), "c8452f", "trim", bevel=0.03, drop="b")     # the bait box
    h.span((2.4, 2.96), (deck + 0.38, deck + 0.46), (front + 0.03, front + 0.42), "f6efe2", "trim", bevel=0.02)
    h.words("Bait", (2.68, deck + 0.2, front + 0.401), 0.2, "fff6e0", 0.4)
    h.lathe((0.62, deck, front + 0.17), [(0.13, 0.0), (0.155, 0.16), (0.155, 0.28), (0.13, 0.44), (0.105, 0.44)], CEDAR, "grain", sides=10, soft=40)
    for u in (0.1, 0.33):
        h.lathe((0.62, deck + u, front + 0.17), [(0.153, 0.0), (0.153, 0.035)], IRON, "metal", sides=10)
    for k, (lean, code) in enumerate(((-0.13, "f0c83c"), (0.02, "c8452f"), (0.12, "3d9aa6"))):
        paddle(h, (0.6 + 0.03 * k, deck + 0.1, front + 0.13 + 0.05 * k), (0.6 + 0.03 * k + lean, 1.5 + 0.08 * (k % 2), front + 0.13 + 0.05 * k), "d9a868", code)
    h.span((dx - 0.42, dx + 0.42), (deck, deck + 0.018), (front + 0.1, front + 0.5), "b4482f", "plaster", drop="b", bevel=0.008)
    h.words("Come in", (dx, deck + 0.018, front + 0.3), 0.2, "fff4dc", 0.7, facing="up")
    fx, fy = 2.66, 2.28                                                  # a giant's bobber hangs from the beam
    h.rod((fx, beam, pz), (fx, fy + 0.2, pz), 0.008, IRON, "metal", sides=4)
    h.lathe((fx, fy - 0.17, pz), [(0.0, 0.0), (0.09, 0.03), (0.15, 0.1), (0.165, 0.17)], "fff6ea", "plaster", sides=12)
    h.lathe((fx, fy, pz), [(0.166, 0.0), (0.15, 0.07), (0.09, 0.14), (0.03, 0.17), (0.03, 0.24), (0.0, 0.25)], "d8402f", "plaster", sides=12)
    # ---- the east side: the canoe on its irons; the west: crossed oars; the back: a boat door
    for z in (-1.35, 0.95):
        h.rod((hx, 2.6, z), (hx + 0.6, 2.2, z), 0.022, IRON, "metal", square=True)
        h.rod((hx, 2.2, z), (hx + 0.62, 2.2, z), 0.022, IRON, "metal", square=True)
    canoe(h, (hx + 0.33, 2.24, -0.2), 3.5, "ee7a34", "f6e3b4")
    for s in (-1, 1):
        h.rod((-hx - 0.04 - 0.02 * s, 1.0, 1.12 - 0.36 * s), (-hx - 0.04 - 0.02 * s, 2.2, 1.12 + 0.3 * s), 0.018, "d9a868", "grain", sides=5)
        h.plate([(1.12 + 0.24 * s, 2.14), (1.12 + 0.38 * s, 2.1), (1.12 + 0.52 * s, 2.52), (1.12 + 0.39 * s, 2.58)], -hx - 0.03 - 0.02 * s, -hx - 0.055 - 0.02 * s, "c8452f" if s > 0 else "f0c83c", "grain", facing="east", back=True)
    bz = back
    h.span((0.15, 1.95), (base + 0.02, 2.35), (bz - 0.05, bz), CREAM, bevel=0.012, drop="s")
    for k in range(8):
        a = 0.25 + k * 0.2
        h.span((a + 0.004, a + 0.196), (base + 0.06, 2.25), (bz - 0.075, bz - 0.04), shade(TEAL, h.rng.uniform(0.92, 1.06)), "grain", drop="s", along=at(0, 1, 0))
    for a, b in ((0.27, 1.03), (1.07, 1.83)):
        h.rod((a, base + 0.12, bz - 0.085), (b, 2.18, bz - 0.085), 0.03, CREAM, "trim", square=True, wide=0.018)
        h.rod((b, base + 0.12, bz - 0.087), (a, 2.18, bz - 0.087), 0.03, CREAM, "trim", square=True, wide=0.018)
    downpipe(h, -hx + 0.3, back - 0.045, 3.0, "c2cdcf", (0, -1))
    # ---- what grows on it
    h.vine([(-hx - 0.02, 0.2, -1.75), (-hx - 0.02, 1.1, -1.65), (-hx - 0.02, 2.1, -1.7), (-hx - 0.02, 2.8, -1.5)], ("ivy", "ivy", "bush2"), (0.5, 0.22), facing=-90, spread=0.16, out=0.012, gap=0.16, lift=0.02)
    side = hx + 0.13
    for s in (-1, 1):
        h.tufts((back, front - 0.1), s * side, along="z", way=s, kinds=("tuft", "fern", "hosta"), gap=0.24)
    for z, kind, size, s in ((back + 0.5, "hydrangea", 0.26, 1), (1.05, "bush", 0.24, 1), (0.75, "pink", 0.25, -1), (-1.0, "daisy", 0.22, -1)):
        h.bush((s * (hx + 0.16), -0.03, z), size, kind, cards=4, half="w" if s > 0 else "e")
    h.tufts((-hx, 0.1), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta", "fern"), gap=0.26, size=(0.14, 0.24))
    h.tufts((-wide, x0 - 0.2), edge + 0.02, along="x", way=1, kinds=("tuft", "hosta", "tuft", "fern"), gap=0.2, size=(0.14, 0.24))
    h.tufts((x1 + 0.2, wide), edge + 0.02, along="x", way=1, kinds=("tuft", "hosta"), gap=0.2, size=(0.14, 0.24))
    cobbles(h, (-wide, x0 - 0.3), edge - 0.02, gap=0.5)
    cobbles(h, (x1 + 0.3, wide), edge - 0.02)
    # ---- the door
    h.part = DOOR
    with h.moved(*door_spot("shop")):
        w, tall = CONTRACT["shop"]["leaf"]
        h.span((0, w), (0, tall), (0, 0.05), shade(TEAL, 0.92), "trim", along=at(0, 1, 0))
        f = 0.07
        for a, b in ((0.0, 0.12), (w - 0.12, w)):
            h.span((a, b), (0, tall), (0.05, f), TEAL, "trim", bevel=0.006, drop="n")
        for a, b in ((0.0, 0.2), (0.92, 1.06), (tall - 0.13, tall)):
            h.span((0.12, w - 0.12), (a, b), (0.05, f), TEAL, "trim", drop="new")
        h.span((0.17, w - 0.17), (0.26, 0.86), (0.05, 0.064), shade(TEAL, 1.12), "trim", bevel=0.012, drop="n")
        with h.moved(w / 2, 0, 0):
            h._pane((-w / 2 + 0.12, w / 2 - 0.12), (1.06, tall - 0.13), 0.054, "shop")
            h.span((-w / 2 + 0.12, w / 2 - 0.12), (1.72, 1.75), (0.054, 0.066), TEAL, drop="new")
            h.span((-0.2, 0.2), (1.36, 1.56), (0.056, 0.074), CREAM, "grain", bevel=0.006, drop="n")
            h.words("Open", (0.0, 1.455, 0.074), 0.17, "b4482f", 0.34)
        h.span((w - 0.095, w - 0.03), (0.88, 1.12), (f, f + 0.008), BRASS, "metal", drop="n")
        h.lathe((w - 0.062, 1.0, f), [(0.012, 0), (0.012, 0.03), (0.032, 0.042), (0.03, 0.045), (0.0, 0.05)], BRASS, "metal", sides=8, axis="south")
        h.span((0.02, w - 0.02), (0.02, 0.17), (f, f + 0.006), BRASS, "metal", drop="n")
    h.part = 0
    return h


# ===================================================================== the Clinic
def clinic() -> House:
    """The Clinic: a white clapboard pavilion on a river-stone foot, its sky-blue tin roof rising from all four sides to a louvred
    cupola with a trout for a weathervane; a pillared porch with a red heart in its gable, teal shutters, a ramp with chalk on it."""
    dx, front, dw = CONTRACT["clinic"]["door"]
    hx, back, base = 2.45, -2.9, 0.78
    cz = (front + back) / 2
    h = begin("clinic", "Clinic", 1219, 2.32, back + 0.14, 0.36, 3.2, CREAM, rooms.ward)
    sky, white = "7fb6da", "fbfaf4"
    x0, x1 = dx - dw / 2, dx + dw / 2
    door_top = 2.7
    footing(h, (-hx, hx), (back, front), base, (x0 - 0.08, x1 + 0.08), out=0.06)
    wins = {"south": [(-1.68, 0.7, 1.3, 2.16, "lamp"), (1.68, 0.7, 1.3, 2.16, "plant")], "east": [(-1.8, 0.8, 1.3, 2.36, "books"), (0.65, 0.8, 1.3, 2.36, "cafe")],
            "west": [(-1.8, 0.8, 1.3, 2.36, "plant"), (0.65, 0.8, 1.3, 2.36, "lamp")], "north": [(-1.35, 0.8, 1.3, 2.36, "cafe"), (1.35, 0.8, 1.3, 2.36, "cat")]}
    top = 3.62

    def holes(items: list) -> list:
        return [(m - w / 2, m + w / 2, lo, hi) for m, w, lo, hi, _k in items]
    h.wall((-hx, hx), (base, top), (front, 0), white, "siding", [gap for m, w, lo, hi, _k in wins["south"] for gap in arched(m, w, lo, hi)] + [(x0 - 0.03, x1 + 0.03, base, door_top)])
    h.wall((-hx, hx), (base, top), (back, 0), white, "siding", holes(wins["north"]), facing="north")
    h.wall((hx, 0), (base, top), (back, front), white, "siding", holes(wins["east"]), facing="east")
    h.wall((-hx, 0), (base, top), (back, front), white, "siding", holes(wins["west"]), facing="west")
    for sx in (-1, 1):
        for sz, z in ((1, front), (-1, back)):
            h.span(tuple(sorted((sx * (hx + 0.04), sx * (hx - 0.13)))), (base + 0.02, top), tuple(sorted((z + sz * 0.04, z - sz * 0.13))), "ffffff", bevel=0.014, drop="tb")
    for facing, items in wins.items():
        place = {"south": front, "north": back, "east": hx, "west": -hx}[facing]
        for m, w, lo, hi, kind in items:
            if facing == "south":
                h.window(m, place, w, (lo, hi), kind, frame="ffffff", head="arch", bars=(1, 1), shutters=TEAL, box="geranium", casing=0.08)
            else:
                h.window(m, place, w, (lo, hi), kind, facing=facing, frame="ffffff", head="cap", bars=(1, 2), shutters=TEAL if facing != "north" else "")
    # A frieze under the eaves, with little brackets.
    for facing in ("south", "north", "east", "west"):
        for k in range(8):
            a = -hx + 0.35 + k * (2 * hx - 0.7) / 7
            if facing == "south" and abs(a) < 1.6:
                continue
            with h._placed(a + (cz if facing in ("east", "west") else 0.0), {"south": front, "north": back, "east": hx, "west": -hx}[facing], facing):
                h.plate([(0.0, 3.24), (0.05, 3.24), (0.34, 3.46), (0.34, 3.52), (0.0, 3.52)], -0.035, 0.035, "ffffff", facing="east", back=True)
    # ---- the roof: four blue sides, swept out at the eaves
    line = [(0.4, 5.66), (1.55, 4.56), (2.45, 3.84), (2.88, 3.6), (3.1, 3.53)]
    far = line[-1][0]
    for along, sign, cut in (("x", 1, ((1, -1), (-1, -1))), ("x", -1, ((1, 1), (-1, 1))), ("z", 1, ((-1, 1), (-1, -1))), ("z", -1, ((1, 1), (1, -1)))):
        run = (-far, far) if along == "x" else (cz - far, cz + far)
        slope = [((cz if along == "x" else 0.0) + sign * o, u) for o, u in line]
        tin(h, run, slope, sky, along=along, pan=0.44, under="d8e8ec", edge="ffffff", cuts=tuple((0.0, cz, nx, nz) for nx, nz in cut))
    for sx in (-1, 1):
        for sz in (-1, 1):
            for (o0, u0), (o1, u1) in zip(line, line[1:]):
                h.rod((sx * o0, u0 + 0.085, cz + sz * o0), (sx * o1, u1 + 0.085, cz + sz * o1), 0.035, shade(sky, 0.84), "metal", square=True, wide=0.07)
    # ---- the cupola: boards, a lamp room lit at night, a bell of a roof, the trout that turns with the wind
    c, y = 0.56, 5.25
    h.span((-c, c), (y, y + 0.5), (cz - c, cz + c), white, "siding", drop="tb")
    h.span((-c - 0.07, c + 0.07), (y + 0.46, y + 0.56), (cz - c - 0.07, cz + c + 0.07), "ffffff", bevel=0.02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            h.span(tuple(sorted((sx * c, sx * (c - 0.12)))), (y + 0.56, y + 1.3), tuple(sorted((cz + sz * c, cz + sz * (c - 0.12)))), "ffffff", bevel=0.014, drop="tb")
    for facing, place in (("south", cz + c), ("north", cz - c), ("east", c), ("west", -c)):
        with h._placed(cz if facing in ("east", "west") else 0.0, place, facing):
            lamplit(h, (-c + 0.1, c - 0.1), (y + 0.56, y + 1.3), -0.05)
            h.span((-0.014, 0.014), (y + 0.56, y + 1.3), (-0.05, -0.02), "ffffff", drop="ntb")
            h.span((-c + 0.12, c - 0.12), (y + 0.9, y + 0.93), (-0.05, -0.02), "ffffff", drop="new")
            h.span((-c + 0.12, c - 0.12), (y + 1.2, y + 1.3), (-0.05, -0.01), "ffffff", drop="new")
    h.span((-c - 0.07, c + 0.07), (y + 1.3, y + 1.39), (cz - c - 0.07, cz + c + 0.07), "ffffff", bevel=0.02)
    h.span((-c - 0.15, c + 0.15), (y + 1.39, y + 1.46), (cz - c - 0.15, cz + c + 0.15), "ffffff", bevel=0.02)
    y += 1.45
    h.lathe((0.0, y, cz), [(0.98, 0.0), (0.82, 0.07), (0.6, 0.2), (0.42, 0.4), (0.26, 0.58), (0.1, 0.7), (0.05, 0.78)], sky, "metal", sides=4, soft=24.0)
    h.lathe((0.0, y + 0.74, cz), [(0.045, 0.0), (0.1, 0.07), (0.045, 0.15), (0.022, 0.17), (0.018, 0.62)], BRASS, "metal", sides=8)
    y += 0.95
    for ax, az in ((0.26, 0.0), (0.0, 0.26)):
        h.rod((-ax, y, cz - az), (ax, y, cz + az), 0.012, BRASS, "metal", sides=5)
    for ax, az in ((0.28, 0), (-0.28, 0), (0, 0.28), (0, -0.28)):
        h.ball((ax, y, cz + az), 0.035, BRASS, "metal", sides=6)
    trout(h, 0.0, y + 0.44, cz - 0.03, 1.2, 0.06, back=True, plain="efc05a")
    # ---- the porch
    deck, edge, pz = 0.12, 2.95, 2.78
    half = 1.4
    n = 14
    for k in range(n):
        a = -half + 2 * half * k / n
        h.span((a + 0.004, a + 2 * half / n - 0.004), (deck - 0.05, deck), (front, edge), shade("cfd3cc", h.rng.uniform(0.95, 1.04)), "grain", drop="nb", along=at(0, 0, 1))
    h.span((-half, half), (0.0, deck - 0.04), (edge - 0.09, edge - 0.03), STONE, "stone", drop="nt")
    h.span((-half, -half + 0.06), (0.0, deck - 0.04), (front, edge - 0.04), STONE, "stone", drop="t")
    beam, px = 2.72, 1.2
    for s in (-1, 1):
        h.span((s * px - 0.17, s * px + 0.17), (0.0, 0.86), (pz - 0.17, pz + 0.155), STONE, "stone", bevel=0.03, drop="b")
        h.span((s * px - 0.2, s * px + 0.2), (0.84, 0.92), (pz - 0.2, pz + 0.2), STONE_CAP, "plaster", bevel=0.02)
        h.lathe((s * px, 0.92, pz), [(0.13, 0.0), (0.13, 0.05), (0.095, 0.09), (0.105, 0.5), (0.085, 1.5), (0.11, 1.56), (0.085, 1.6), (0.13, 1.68), (0.13, 1.8)], "ffffff", sides=12, soft=60.0)
        h.span((s * px - 0.12, s * px + 0.12), (deck, beam), (front, front + 0.1), "ffffff", bevel=0.014, drop="nt")
        h.span(tuple(sorted((s * px - s * 0.07, s * px + s * 0.07))), (beam, beam + 0.3), (front, pz), "ffffff", drop="ns")
    h.span((-px - 0.17, px + 0.17), (beam, beam + 0.36), (pz - 0.1, pz + 0.1), "ffffff", bevel=0.016)
    h.span((-px - 0.25, px + 0.25), (beam + 0.36, beam + 0.43), (pz - 0.12, pz + 0.18), "ffffff", bevel=0.018)
    gable = [(0.0, 4.36), (0.9, 3.58), (1.35, 3.27), (1.72, 3.12)]
    face(h, [(-1.3, 3.14), (1.3, 3.14), (0.9, 3.58), (0.0, 4.36), (-0.9, 3.58)], pz + 0.06, "south", "cde6e6", "scale", 3.14)
    run = (1.1, pz + 0.42)
    for s in (-1, 1):
        tin(h, run, [(s * o, u) for o, u in gable], sky, along="z", under="d8e8ec", edge="ffffff", thick=0.05)
        for (o0, u0), (o1, u1) in zip(gable, gable[1:]):
            h.rod((s * o0, u0 - 0.015, run[1] - 0.01), (s * o1, u1 - 0.015, run[1] - 0.01), 0.075, "ffffff", "trim", square=True, wide=0.028)
    h.plate([(-0.12, 4.31), (0.0, 4.17), (0.12, 4.31), (0.0, 4.44)], run[1], run[1] + 0.035, "ffffff")
    h.rod((0, 4.44, run[0]), (0, 4.44, run[1] + 0.03), 0.04, shade(sky, 0.84), "metal", square=True, wide=0.09)
    h.lathe((0.0, 3.68, pz + 0.05), [(0.33, 0.0), (0.33, 0.05), (0.29, 0.07), (0.27, 0.05), (0.0, 0.05)], "ffffff", sides=20, axis="south", soft=30.0)
    heart(h, 0.0, 3.7, pz + 0.09, 0.42, thick=0.06)
    h.sign("Medical Center", (0.0, beam + 0.18, pz + 0.095), 2.2, 0.33, "fdfdf8", "2f6796", TEAL, deep=0.04, size=0.25)
    # ---- the doorway: teal pilasters, a fanlight, lanterns; the first-aid box
    for a, b in ((x0 - 0.1, x0), (x1, x1 + 0.1)):
        h.span((a, b), (deck, door_top), (front - 0.12, front + 0.05), "ffffff", bevel=0.012, drop="nt")
    h.span((x0 - 0.13, x1 + 0.13), (2.6, 2.72), (front - 0.12, front + 0.07), "ffffff", bevel=0.014, drop="n")
    for s in (-1, 1):
        lantern(h, s * 0.8, 2.1, front + 0.0, 1.1)
    h.span((-0.94, -0.7), (1.36, 1.64), (front, front + 0.1), "ffffff", bevel=0.02, drop="n")
    heart(h, -0.82, 1.51, front + 0.1, 0.17, thick=0.012)
    # ---- the porch's west rail, the ramp and its rail, chalk
    for (za, zb) in ((front + 0.1, pz - 0.17),):
        h.span((-px - 0.035, -px + 0.035), (0.78, 0.85), (za, zb), "ffffff", bevel=0.012, drop="ns")
        h.span((-px - 0.025, -px + 0.025), (0.22, 0.28), (za, zb), "ffffff", drop="ns")
        for k in range(4):
            z = za + (k + 0.5) * (zb - za) / 4
            h.span((-px - 0.018, -px + 0.018), (0.28, 0.78), (z - 0.018, z + 0.018), "ffffff", drop="tb")
    r0, r1 = half, 2.72
    h.slab([(r0, deck - 0.05, front + 0.08), (r1, -0.03, front + 0.08), (r1, -0.03, edge), (r0, deck - 0.05, edge)], 0.05, "c9cdc8", "grain")
    fall = deck / (r1 - r0)
    for t in (0.04, 0.52, 0.97):
        x = r0 + (r1 - r0) * t
        h.span((x - 0.03, x + 0.03), (0.0, deck - (x - r0) * fall + 0.82), (edge - 0.07, edge - 0.01), "ffffff", bevel=0.01, drop="b")
        h.ball((x, deck - (x - r0) * fall + 0.86, edge - 0.04), 0.045, "ffffff", sides=7)
    for u in (0.76, 0.42):
        h.rod((r0 + 0.05, deck + u, edge - 0.04), (r1 - 0.04, u, edge - 0.04), 0.03, "ffffff" if u > 0.5 else TEAL, "trim", square=True, wide=0.03)

    def chalk(points: list) -> None:
        bm = bmesh.new()
        for (xa, za), (xb, zb) in zip(points, points[1:]):
            side = Vector((zb - za, -(xb - xa))).normalized() * 0.016
            f = bm.faces.new([bm.verts.new(at(x, deck - (x - r0) * fall + 0.006, z)) for x, z in ((xa - side.x, za - side.y), (xb - side.x, zb - side.y), (xb + side.x, zb + side.y), (xa + side.x, za + side.y))])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        h.add(bm, "ffffff", "plain")
    loop = []
    for k in range(15):
        t = 2 * math.pi * k / 14
        loop.append((2.36 + 0.17 * math.sin(t) ** 3, 2.35 - 0.17 * (0.8125 * math.cos(t) - 0.3125 * math.cos(2 * t) - 0.125 * math.cos(3 * t))))
    chalk(loop)
    chalk([(1.62 + 0.13 * math.cos(2 * math.pi * k / 10), 2.36 + 0.13 * math.sin(2 * math.pi * k / 10)) for k in range(11)])     # a sun
    for k in range(8):
        a = 2 * math.pi * k / 8
        chalk([(1.62 + 0.17 * math.cos(a), 2.36 + 0.17 * math.sin(a)), (1.62 + 0.24 * math.cos(a), 2.36 + 0.24 * math.sin(a))])
    with h.moved(1.98, deck - (1.98 - r0) * fall + 0.004, 2.7), h.tilted(math.degrees(math.atan(fall)), (0, 0, 0), "z"):
        h.words("Get well!", (0.0, 0.0, 0.0), 0.24, "ffffff", 1.1, facing="up")
    h.span((dx - 0.44, dx + 0.44), (deck, deck + 0.018), (front + 0.12, front + 0.54), TEAL, "plaster", drop="b", bevel=0.008)
    h.words("Welcome", (dx, deck + 0.018, front + 0.33), 0.2, "ffffff", 0.74, facing="up")
    pot(h, -1.02, front + 0.62, deck, 0.72, "5b9fb4", "lavender")
    # ---- the back and the sides
    downpipe(h, hx - 0.35, back - 0.045, 3.4, "a9cfd4", (0, -1))
    downpipe(h, -hx - 0.045, back + 0.3, 3.4, "a9cfd4", (-1, 0))
    h.round_window(0.0, back, 2.15, 0.3, "hall", facing="north", frame="ffffff")
    # ---- what grows on it
    h.vine([(hx + 0.02, 0.1, -0.7), (hx + 0.02, 0.9, -0.62), (hx + 0.02, 1.9, -0.55), (hx + 0.02, 2.75, -0.5), (hx + 0.02, 3.1, -0.05)], ("rose", "bush", "rose", "ivy"), (0.46, 0.24), facing=90, spread=0.15, out=0.014, gap=0.14, lift=0.03)
    side = hx + 0.13
    for s in (-1, 1):
        h.tufts((back, front - 0.1), s * side, along="z", way=s, kinds=("tuft", "fern", "lavender"), gap=0.24)
    for z, kind, size, s in ((back + 0.5, "hydrangea", 0.26, 1), (1.4, "hydrangea", 0.24, 1), (1.4, "pink", 0.25, -1), (-0.6, "hydrangea", 0.26, -1)):
        h.bush((s * (hx + 0.16), -0.03, z), size, kind, cards=4, half="w" if s > 0 else "e")
    h.tufts((-hx, hx), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta", "fern"), gap=0.26, size=(0.14, 0.24))
    for x, kind, size in ((-2.25, "lavender", 0.3), (-1.85, "hydrangea", 0.25), (-2.5, "daisy", 0.2)):
        h.bush((x, -0.03, front + 0.3), size, kind, cards=5)
    h.tufts((-hx - 0.1, -half - 0.05), front + 0.55, along="x", way=1, kinds=("tuft", "lavender", "hosta"), gap=0.17, size=(0.18, 0.3))
    h.tufts((-half, x0), edge + 0.02, along="x", way=1, kinds=("tuft", "hosta"), gap=0.22, size=(0.12, 0.2))
    cobbles(h, (-hx - 0.1, -half - 0.1), front + 0.72, gap=0.26)
    # ---- the door
    h.part = DOOR
    with h.moved(*door_spot("clinic")):
        w, tall = CONTRACT["clinic"]["leaf"]
        h.span((0, w), (0, tall), (0, 0.05), shade(TEAL, 0.92), "trim", along=at(0, 1, 0))
        f = 0.07
        for a, b in ((0.0, 0.13), (w - 0.13, w)):
            h.span((a, b), (0, tall), (0.05, f), TEAL, "trim", bevel=0.006, drop="n")
        for a, b in ((0.0, 0.2), (0.98, 1.12), (tall - 0.14, tall)):
            h.span((0.13, w - 0.13), (a, b), (0.05, f), TEAL, "trim", drop="new")
        for a, b in ((0.17, w / 2 - 0.04), (w / 2 + 0.04, w - 0.17)):
            h.span((a, b), (0.26, 0.92), (0.05, 0.064), shade(TEAL, 1.12), "trim", bevel=0.012, drop="n")
        with h.moved(w / 2, 0, 0):
            h._pane((-w / 2 + 0.13, w / 2 - 0.13), (1.12, tall - 0.14), 0.054, "cafe")
            h.span((-0.013, 0.013), (1.12, tall - 0.14), (0.054, 0.068), TEAL, drop="ntb")
            for u in (1.55, 2.0):
                h.span((-w / 2 + 0.13, w / 2 - 0.13), (u, u + 0.026), (0.054, 0.066), TEAL, drop="new")
        h.span((w - 0.1, w - 0.03), (0.92, 1.18), (f, f + 0.008), BRASS, "metal", drop="n")
        h.lathe((w - 0.065, 1.05, f), [(0.012, 0), (0.012, 0.03), (0.032, 0.042), (0.03, 0.045), (0.0, 0.05)], BRASS, "metal", sides=8, axis="south")
        h.span((0.02, w - 0.02), (0.02, 0.17), (f, f + 0.006), BRASS, "metal", drop="n")
    h.part = 0
    return h


# ===================================================================== the Mill Gym
def gym() -> House:
    """The Mill Gym: a grist mill, its ground floor of river stone, a floor of weathered silver boards jutting out over it, a steep mossy
    cedar roof; the hoist hood (lucam) over the door with its rope and sack, a blue board with a wave on it, water-blue banners. Its wheel
    stands outside it (mill-wheel.glb)."""
    dx, front, dw = CONTRACT["gym"]["door"]
    hx, back = 3.85, -3.85
    stone_top, jut = 3.12, 0.1
    h = begin("gym", "Gym", 1216, 3.58, back + 0.28, 1.3, 4.6, "d9cfbd", rooms.millworks, stone=True)
    x0, x1 = dx - dw / 2, dx + dw / 2
    cedar = "a58d70"
    # ---- the ground floor: river stones, buttresses, deep little windows
    low = {"south": [(-2.5, 0.8, 1.35, 2.15, "works"), (2.5, 0.8, 1.35, 2.15, "works")], "north": [(-2.2, 0.8, 1.35, 2.15, "works"), (0.0, 0.8, 1.35, 2.15, "shop"), (2.2, 0.8, 1.35, 2.15, "works")],
           "east": [(-2.0, 0.8, 1.35, 2.15, "works"), (1.4, 0.8, 1.35, 2.15, "hall")], "west": [(-0.6, 0.8, 1.35, 2.15, "works")]}
    high = {"south": [(-2.2, 0.78, 3.72, 4.62, "cat"), (2.2, 0.78, 3.72, 4.62, "books")], "north": [(-1.7, 0.78, 3.72, 4.62, "lamp"), (1.7, 0.78, 3.72, 4.62, "works")],
            "east": [(-2.0, 0.78, 3.48, 4.08, "works"), (1.4, 0.78, 3.48, 4.08, "plant")], "west": [(-2.0, 0.78, 3.48, 4.08, "works"), (1.4, 0.78, 3.48, 4.08, "lamp")]}
    span = {"south": (-hx, hx), "north": (-hx, hx), "east": (back, front), "west": (back, front)}
    place = {"south": front, "north": back, "east": hx, "west": -hx}

    def holes(items: list, rise: float = 0.0) -> list:
        return [(m - w / 2 + (0.02 if rise else 0), m + w / 2 - (0.02 if rise else 0), lo, hi + rise) for m, w, lo, hi, _k in items]

    def wall(facing: str, y: tuple, off: float, code: str, paint: str, gaps: list, **how) -> None:
        a, b = span[facing]
        sign = 1 if facing in ("south", "east") else -1
        p = place[facing] + sign * off
        if facing in ("south", "north"):
            h.wall((a - off, b + off), y, (p, 0), code, paint, gaps, facing=facing, **how)
        else:
            h.wall((p, 0), y, (a - off, b + off), code, paint, gaps, facing=facing, **how)
    for facing in span:
        gaps = holes(low[facing], 0.4)
        if facing == "south":
            gaps.append((x0 - 0.1, x1 + 0.1, 0.0, 2.62))
        wall(facing, (0.0, stone_top), 0.0, STONE, "stone", gaps, origin=0.0)
        for m, w, lo, hi, kind in low[facing]:
            h.window(m, place[facing], w, (lo, hi), kind, facing=facing, frame=CREAM, sash="3d6f97", head="arch", bars=(1, 1), casing=0.07, deep=0.1)
            with h._placed(m, place[facing], facing):                    # a ring of cut stones over it
                if facing != "south":
                    h.arch((0.0, hi), w / 2 + 0.08, w / 2 + 0.24, 0.0, 0.05, "c3cbd0", "plaster", sides=7)
                    continue
                h.arch((0.0, hi), w / 2 + 0.08, w / 2 + 0.27, 0.0, 0.06, "c3cbd0", "plaster", sides=7, blocks=0.022)
    for sx in (-1, 1):
        for sz, z in ((1, front), (-1, back)):
            a, b = sorted((z + sz * 0.03, z - sz * 0.52))
            h.plate([(sx * (hx - 0.1), 0.0), (sx * (hx + 0.27), 0.0), (sx * (hx + 0.2), 1.75), (sx * (hx + 0.02), 2.3), (sx * (hx - 0.1), 2.3)], a, b, STONE, "stone", back=True)
            h.span(tuple(sorted((sx * (hx - 0.4), sx * (hx + 0.24)))), (0.0, 0.2), tuple(sorted((z + sz * 0.1, z - sz * 0.56))), STONE_CAP, "plaster", bevel=0.03, drop="b")
    for a, b in ((-hx + 0.4, x0 - 0.3), (x1 + 0.3, hx - 0.4)):
        h.span((a, b), (0.0, 0.17), (front - 0.02, front + 0.08), STONE_CAP, "plaster", bevel=0.025, drop="nb")
    # ---- the floor over it: beam ends, a sill beam, silver boards
    for facing in span:
        a, b = span[facing]
        with h._placed((a + b) / 2 if facing in ("east", "west") else 0.0, place[facing], facing):
            half = (b - a) / 2
            ends = 0.16 if facing in ("south", "north") else 0.04
            h.span((-half - ends, half + ends), (stone_top, stone_top + 0.17), (-0.05, jut + 0.06), CEDAR_DARK, "grain", bevel=0.02, drop="n" if ends > 0.1 else "new")
            for k in range(9):
                c = -half + 0.1 + k * (2 * half - 0.2) / 8
                h.span((c - 0.08, c + 0.08), (stone_top - 0.15, stone_top), (-0.02, jut + 0.09), CEDAR, "grain", drop="nt")
    line = [(0.0, 7.98), (2.9, 5.22), (3.92, 4.42), (4.3, 4.2), (4.52, 4.1)]
    y0 = stone_top + 0.17
    side_top = 4.42
    for facing in ("east", "west"):
        wall(facing, (y0, side_top), jut, SILVER, "batten", holes(high[facing]))
    for facing in ("south", "north"):
        wall(facing, (y0, 4.42), jut, SILVER, "batten", [(a, b, lo, min(hi, 4.42)) for a, b, lo, hi in holes(high[facing])], reveal=0.0)
        p = place[facing] + (jut if facing == "south" else -jut)
        o = hx + jut
        gap = 0.78 / 2
        m = abs(high[facing][0][0])
        for s in (-1, 1):                                                # the gable, round its two windows
            face(h, [(s * (m + gap), 4.42), (s * o, 4.42), (s * 2.9, 5.24), (s * (m + gap), 5.24 + (2.9 - m - gap) * 0.952)], p, facing, SILVER, "batten", y0)
            face(h, [(s * (m - gap), 4.62), (s * (m + gap), 4.62), (s * (m + gap), 5.24 + (2.9 - m - gap) * 0.952), (s * (m - gap), 5.24 + (2.9 - m + gap) * 0.952)], p, facing, SILVER, "batten", y0)
            face(h, [(0.0, 4.42), (s * (m - gap), 4.42), (s * (m - gap), 5.24 + (2.9 - m + gap) * 0.952), (0.0, 8.0)], p, facing, SILVER, "batten", y0)
    for facing in span:
        sign = 1 if facing in ("south", "east") else -1
        for m, w, lo, hi, kind in high[facing]:
            h.window(m, place[facing] + sign * jut, w, (lo, hi), kind, facing=facing, frame=CREAM, head="cap" if facing in ("south", "north") else "flat", bars=(1, 1),
                     casing=0.1 if facing in ("south", "north") else 0.07, box="geranium" if facing == "south" and m > 0 else "")
    for sx in (-1, 1):                                                   # corner posts
        for sz, z in ((1, front + jut), (-1, back - jut)):
            h.span(tuple(sorted((sx * (hx + jut + 0.035), sx * (hx + jut - 0.13)))), (y0, 4.44), tuple(sorted((z + sz * 0.035, z - sz * 0.13))), SILVER_DARK, "grain", bevel=0.016, drop="tb", along=at(0, 1, 0))
    for facing, w in (("south", 1.55), ("north", 0.0)):                  # a tie beam across each gable
        p = place[facing]
        s = 1 if facing == "south" else -1
        for a, b in ((-3.1, -1.0), (1.0, 3.1)) if facing == "south" else ((-3.1, 3.1),):
            h.span((a, b), (4.93, 5.07), tuple(sorted((p + s * (jut - 0.02), p + s * (jut + 0.06)))), SILVER_DARK, "grain", bevel=0.014)
    h.window(0.0, back - jut - 0.08, 0.8, (5.4, 6.3), "works", facing="north", frame=CREAM, head="peak", bars=(1, 1))
    # ---- the roof: steep split cedar, its foot kicked out, moss on it
    run = (back - 0.5, front + 0.5)
    for s in (-1, 1):
        h.slope(run, [(s * o, u) for o, u in line], cedar, "shingle", 0.14, along="z", under="b08c60", sag=0.09, edge=CEDAR_DARK)
        for k in range(9):
            z = back - 0.2 + k * (front - back + 0.4) / 8
            h.rod((s * 3.85, 4.38, z), (s * 4.42, 4.07, z), 0.055, CEDAR_DARK, "grain", square=True, wide=0.045)
        for z0, o0, count in ((-3.6, 4.1, 5), (-1.2, 3.7, 6), (0.9, 4.2, 4), (3.2, 3.6, 5), (-2.6, 1.3, 3)):     # moss, in patches
            for _ in range(count):
                z = min(max(z0 + h.rng.uniform(-0.55, 0.55), run[0] + 0.3), run[1] - 0.3)
                o = min(max(o0 + h.rng.uniform(-0.4, 0.3), 0.6), 4.3)
                u = next(ua + (ub - ua) * (o - oa) / (ob - oa) for (oa, ua), (ob, ub) in zip(line, line[1:]) if oa <= o <= ob)
                t = (z - run[0]) / (run[1] - run[0])
                size = h.rng.uniform(0.3, 0.55)
                h.leaf("moss", (s * (o + 0.01), u + 0.16 - 0.09 * 4 * t * (1 - t), z), size * 1.9, size, 90 * s, 46 if o < 2.9 else (52 if o < 3.92 else 61), h.rng.choice(["b9b48c", "a5ab80", "c4bc90"]), roll=h.rng.uniform(-12, 12))
    for z in (run[0] - 0.01, run[1] + 0.01):
        h.fascia(line, 0.15, z - 0.04, z + 0.04, CEDAR_DARK, low=0.1)
    h.plate([(-0.24, 7.93), (0.0, 7.62), (0.24, 7.93), (0.0, 8.18)], run[1] + 0.05, run[1] + 0.085, CEDAR, "grain", bevel=0.01)
    ridge = [(run[0] - 0.03, 8.17), (0.0, 8.08), (run[1] + 0.03, 8.17)]
    for (za, ua), (zb, ub) in zip(ridge, ridge[1:]):
        for s in (-1, 1):                                                # two boards over the ridge
            h.slab([(0.0, ua, za), (0.0, ub, zb), (s * 0.2, ub - 0.17, zb), (s * 0.2, ua - 0.17, za)], 0.035, shade(cedar, 0.8), "grain", along=at(0, 0, 1))
    # ---- the hoist hood: a little house on two braces, its doors open on hay and lamplight
    lz = 4.62
    ly0, ly1, lp, half = 5.12, 6.62, 7.32, 0.92
    face(h, [(-half, ly0), (-0.44, ly0), (-0.44, 6.3), (-half, 6.3)], lz, "south", SILVER, "batten", ly0)
    face(h, [(0.44, ly0), (half, ly0), (half, 6.3), (0.44, 6.3)], lz, "south", SILVER, "batten", ly0)
    face(h, [(-half, 6.3), (half, 6.3), (half, ly1), (0.0, lp), (-half, ly1)], lz, "south", SILVER, "batten", ly0)
    for s, facing in ((-1, "west"), (1, "east")):
        face(h, [(front, ly0), (lz, ly0), (lz, ly1), (front, ly1)], s * half, facing, SILVER, "batten", ly0)
        h.span(tuple(sorted((s * (half + 0.03), s * (half - 0.09)))), (ly0, ly1), (lz - 0.09, lz + 0.03), CEDAR_DARK, "grain", bevel=0.012, drop="tb", along=at(0, 1, 0))
        limb(h, [(s * 0.78, 4.2, front + jut), (s * 0.78, 4.5, front + 0.36), (s * 0.78, ly0, lz - 0.14)], 0.075, CEDAR_DARK, 6)
        # its doors, folded back
        h.span(tuple(sorted((s * 0.48, s * 0.88))), (ly0 + 0.1, 6.24), (lz + 0.01, lz + 0.05), BLUE, "batten", bevel=0.01, drop="n")
        h.rod((s * 0.5, ly0 + 0.16, lz + 0.055), (s * 0.86, 6.18, lz + 0.055), 0.03, CREAM, "trim", square=True, wide=0.012)
    h.span((-half - 0.08, half + 0.08), (ly0 - 0.12, ly0), (front, lz + 0.1), CEDAR_DARK, "grain", bevel=0.02)
    with h._placed(0.0, lz - 0.42, "south"):
        lamplit(h, (-0.46, 0.46), (ly0, 6.32), 0.0)
    for s in (-1, 1):
        face(h, [(lz - 0.42, ly0), (lz, ly0), (lz, 6.3), (lz - 0.42, 6.3)], s * 0.44, "west" if s > 0 else "east", CEDAR, "grain")
    h.span((-0.44, 0.44), (ly0, ly0 + 0.005), (lz - 0.42, lz), CEDAR, "grain", drop="nsewb")
    for x, r in ((-0.26, 0.17), (0.1, 0.2), (0.32, 0.13)):
        h.ball((x, ly0 + r * 0.6, lz - 0.2), r, "e8c868", "plaster", sides=8, squash=(1.2, 0.85, 0.8))
    lucam = [(0.0, lp + 0.06), (half + 0.05, ly1 - 0.02), (half + 0.32, ly1 - 0.16)]
    for s in (-1, 1):
        h.slope((3.2, lz + 0.32), [(s * o, u) for o, u in lucam], cedar, "shingle", 0.1, along="z", under="b08c60", edge=CEDAR_DARK)
    h.fascia(lucam, 0.11, lz + 0.29, lz + 0.35, CREAM, low=0.05)
    for s in (-1, 1):
        h.slab([(0.0, lp + 0.18, 3.2), (0.0, lp + 0.18, lz + 0.36), (s * 0.15, lp + 0.06, lz + 0.36), (s * 0.15, lp + 0.06, 3.2)], 0.03, shade(cedar, 0.8), "grain", along=at(0, 0, 1))
    h.rod((0.0, 6.62, front), (0.0, 6.62, lz + 0.5), 0.075, CEDAR_DARK, "grain", square=True)
    hook = lz + 0.4
    h.lathe((-0.05, 6.43, hook), [(0.0, 0.0), (0.12, 0.0), (0.12, 0.025), (0.085, 0.05), (0.12, 0.075), (0.12, 0.1), (0.0, 0.1)], IRON, "metal", sides=12, axis="east", soft=30)
    h.rod((0.0, 6.6, hook), (0.0, 6.4, hook), 0.02, IRON, "metal")
    for dz, foot in ((0.1, 5.0), (-0.1, 5.6)):
        h.rod((0.0, 6.43, hook + dz), (0.0, foot, hook + dz * (1.0 if foot > 5.2 else 0.0)), 0.014, "e3cf9c", "plaster", sides=5)
    sack(h, 0.0, 4.4, hook, 1.25)
    # The vane on the hood: an arrow with a split tail.
    vz, vy = lz + 0.1, 7.98
    h.rod((0.0, lp + 0.1, vz), (0.0, 8.3, vz), 0.02, IRON, "metal")
    h.ball((0.0, 8.32, vz), 0.06, BRASS, "metal", sides=8)
    h.rod((-0.55, vy, vz), (0.5, vy, vz), 0.022, BRASS, "metal")
    h.plate([(0.42, vy + 0.17), (0.78, vy), (0.42, vy - 0.17), (0.5, vy)], vz - 0.012, vz + 0.012, BRASS, "metal", back=True)
    for s in (-1, 1):
        h.plate([(-0.5, vy), (-0.24, vy), (-0.42, vy + s * 0.17), (-0.72, vy + s * 0.17)], vz - 0.01, vz + 0.01, BRIDGE_RED, "trim", back=True)
    # ---- the doorway: oak posts, a lintel, a stone arch over a carved wave
    for s, a in ((-1, x0), (1, x1)):
        h.span(tuple(sorted((a, a + s * 0.2))), (0.0, 2.56), (front - 0.28, front + 0.05), CEDAR_DARK, "grain", bevel=0.02, drop="nb", along=at(0, 1, 0))
    h.span((x0 - 0.2, x1 + 0.2), (2.55, 2.72), (front - 0.28, front + 0.1), CEDAR_DARK, "grain", bevel=0.02, drop="n")
    h.plate([(-0.86, 2.7), (0.86, 2.7), (0.62, 2.88), (0.32, 2.98), (0.0, 3.01), (-0.32, 2.98), (-0.62, 2.88)], front - 0.02, front + 0.03, BLUE, "trim")
    h.arch((0.0, 1.3), 1.71, 1.97, front - 0.02, front + 0.1, "c3cbd0", "plaster", sides=11, start=math.radians(56), end=math.radians(124), blocks=0.009)

    def waves(cx: float, cy: float, z: float, size: float, code: str) -> None:
        """A curling wave: a crest and two ripples, `size` across."""
        curl = [(-0.5, -0.2), (0.5, -0.2), (0.48, -0.02), (0.36, -0.08), (0.24, -0.06), (0.17, 0.04), (0.2, 0.16), (0.3, 0.2), (0.38, 0.15), (0.36, 0.08), (0.3, 0.09), (0.44, 0.02), (0.5, 0.16), (0.4, 0.3), (0.2, 0.34), (0.0, 0.26), (-0.18, 0.08), (-0.34, -0.06)]
        h.plate([(cx + a * size, cy + u * size) for a, u in curl], z, z + 0.022, code, "plaster")
    waves(0.0, 2.83, front + 0.03, 0.42, FOAM)
    for s in (-1, 1):
        lantern(h, s * 1.22, 2.14, front + 0.0, 1.35)
    # ---- the board and the banners
    bx, by, bz = 0.0, 3.82, front + jut
    h.span((bx - 1.42, bx + 1.42), (by - 0.36, by + 0.36), (bz, bz + 0.07), CREAM, bevel=0.018, drop="n")
    h.span((bx - 1.36, bx + 1.36), (by - 0.3, by + 0.3), (bz + 0.066, bz + 0.078), BLUE, "grain", drop="nsewtb".replace("s", ""))
    h.words("Mill Gym", (bx + 0.3, by - 0.01, bz + 0.078), 0.54, FOAM, 1.95)
    disc(h, bx - 1.0, by, bz + 0.076, 0.26, 0.03, CREAM, sides=16)
    disc(h, bx - 1.0, by, bz + 0.1, 0.22, 0.012, "2f6796", sides=16)
    waves(bx - 1.0, by - 0.02, bz + 0.11, 0.38, FOAM)
    for s in (-1, 1):
        x, z = s * 3.3, front + jut + 0.09
        h.rod((x - 0.34, 4.86, z), (x + 0.34, 4.86, z), 0.028, CEDAR_DARK, "grain")
        h.rod((x, 4.86, z), (x, 4.86, front + jut), 0.028, CEDAR_DARK, "grain")
        h.plate([(x - 0.27, 4.84), (x + 0.27, 4.84), (x + 0.27, 3.56), (x, 3.4), (x - 0.27, 3.56)], z - 0.012, z + 0.012, "2f9aa8", "plaster", back=True)
        h.span((x - 0.27, x + 0.27), (4.66, 4.72), (z + 0.012, z + 0.018), FOAM, "plaster", drop="n")
        waves(x, 4.2, z + 0.01, 0.42, FOAM)
        h.ball((x, 3.37, z), 0.04, BRASS, "metal", sides=6)
    # ---- the step, dusted with flour; sacks, a millstone by the wall
    h.span((x0 - 0.25, x1 + 0.25), (0.0, 0.1), (front + 0.0, 3.97), "c8ced0", "block", bevel=0.025, drop="bn")
    for x, z, r in ((0.42, 3.74, 0.13), (0.56, 3.8, 0.09), (0.3, 3.82, 0.07), (-0.5, 3.76, 0.08)):
        h.lathe((x, 0.101, z), [(r, 0.0), (r * 0.7, 0.006), (0.0, 0.008)], "ffffff", "plain", sides=9)
    for k, (x, y, lean) in enumerate(((1.47, 0.0, 5), (1.86, 0.0, -6), (1.66, 0.4, 3))):
        with h.moved(x, y, front + 0.21), h.tilted(lean, (0, 0, 0), "z"):
            sack(h, 0.0, 0.0, 0.0, 0.9)
    # ---- the east side's ledge and pipe, the west side's ladder
    h.span((hx, hx + 0.27), (2.86, 2.95), (-3.1, 2.9), CEDAR, "grain", bevel=0.016, drop="w")
    for z in (-2.9, -0.4, 2.6):
        h.rod((hx, 2.45, z), (hx + 0.24, 2.87, z), 0.045, CEDAR_DARK, "grain", square=True)
    for z in (-3.05, -2.6):
        h.rod((-hx - 0.2, 0.0, z), (-hx - 0.1, 3.05, z), 0.035, CEDAR, "grain", square=True)
    for k in range(9):
        h.rod((-hx - 0.19 + 0.01 * k, 0.3 + k * 0.31, -3.05), (-hx - 0.19 + 0.01 * k, 0.3 + k * 0.31, -2.6), 0.022, CEDAR, "grain", sides=5)
    downpipe(h, hx - 0.8, back - 0.07, 3.1, "7f8c8c", (0, -1))
    # ---- what grows on it
    h.vine([(hx + 0.02, 0.1, -0.35), (hx + 0.02, 0.9, -0.3), (hx + 0.02, 1.8, -0.2), (hx + 0.02, 2.6, -0.45)], ("ivy", "ivy", "bush2"), (0.62, 0.26), facing=90, spread=0.2, out=0.012, gap=0.16, lift=0.02)
    h.vine([(3.2, 0.1, front + 0.03), (3.25, 0.8, front + 0.03), (3.2, 1.7, front + 0.03), (3.32, 2.5, front + 0.03)], ("ivy", "ivy", "bush2"), (0.56, 0.24), spread=0.16, out=0.012, gap=0.15, lift=0.02)
    side = hx + 0.12
    for s in (-1, 1):
        h.tufts((back, front - 0.1), s * side, along="z", way=s, kinds=("tuft", "fern", "hosta"), gap=0.26)
    h.tufts((-hx + 0.3, hx - 0.3), back - 0.05, along="x", way=-1, kinds=("tuft", "hosta", "fern"), gap=0.28, size=(0.16, 0.28))
    h.tufts((x1 + 0.4, hx), front + 0.15, along="x", way=1, kinds=("tuft", "fern", "hosta"), gap=0.18, size=(0.18, 0.32))
    h.tufts((-hx, x0 - 0.4), front + 0.15, along="x", way=1, kinds=("tuft", "fern"), gap=0.24, size=(0.16, 0.28))
    for x, kind, size in ((2.45, "hydrangea", 0.3), (3.0, "pink", 0.26)):
        h.bush((x, -0.03, front + 0.17), size, kind, cards=4, half="n")
    for z, kind, size, s in ((-3.3, "hydrangea", 0.3, 1), (0.5, "bush", 0.3, 1), (2.4, "hydrangea", 0.27, 1), (1.6, "bush2", 0.3, -1)):
        h.bush((s * (hx + 0.12), -0.03, z), size, kind, cards=4, half="w" if s > 0 else "e")
    cobbles(h, (x1 + 0.4, hx), front + 0.3, gap=0.4)
    # ---- the door: broad planks, cream braces, iron straps, a small floury hand
    h.part = DOOR
    with h.moved(*door_spot("gym")):
        w, tall, f = planked_door(h, "gym", BLUE, shade(BLUE, 0.88), depth=0.06, planks=8)
        mid = w / 2
        h.span((mid - 0.05, mid - 0.006), (0, tall), (0.06, f), shade(BLUE, 0.88), "trim", drop="ntb")
        h.span((mid + 0.006, mid + 0.05), (0, tall), (0.06, f), shade(BLUE, 0.88), "trim", drop="ntb")
        for a, b in ((0.1, mid - 0.05), (mid + 0.05, w - 0.1)):
            for u0, u1 in ((0.0, 0.16), (1.16, 1.3), (tall - 0.14, tall)):
                h.span((a, b), (u0, u1), (0.06, f), CREAM, "trim", bevel=0.005, drop="new")
        h.rod((0.12, 0.2, 0.066), (mid - 0.08, 1.14, 0.066), 0.05, CREAM, "trim", square=True, wide=0.01)
        h.rod((w - 0.12, 0.2, 0.066), (mid + 0.08, 1.14, 0.066), 0.05, CREAM, "trim", square=True, wide=0.01)
        for a, b in ((0.0, 0.5), (w - 0.5, w)):
            for u in (0.05, 1.2, tall - 0.1):
                h.span((a + 0.01, b - 0.01), (u, u + 0.055), (f, f + 0.012), IRON, "metal", bevel=0.004, drop="n")
        for s in (-1, 1):
            with h.moved(mid + s * 0.39, 0.0, 0.0):                      # a small barred window in each half
                h._pane((-0.2, 0.2), (1.55, 2.1), 0.062, "works")
                h.span((-0.24, 0.24), (1.5, 1.55), (0.06, f + 0.01), CREAM, "trim", drop="n")
                h.span((-0.24, 0.24), (2.1, 2.15), (0.06, f + 0.01), CREAM, "trim", drop="n")
                for a in (-0.22, 0.22):
                    h.span((a - 0.022, a + 0.022), (1.55, 2.1), (0.06, f + 0.01), CREAM, "trim", drop="ntb")
                h.span((-0.012, 0.012), (1.55, 2.1), (0.062, 0.078), IRON, "metal", drop="ntb")
            h.lathe((mid + s * 0.12, 1.36, f), [(0.03, 0.0), (0.03, 0.014), (0.0, 0.014)], IRON, "metal", sides=8, axis="south")
            h.lathe((mid + s * 0.12, 1.27, f + 0.012), [(0.07, 0.0), (0.07, 0.014), (0.045, 0.014), (0.045, 0.0)], IRON, "metal", sides=10, axis="south", soft=30)
        px, py = mid + 0.34, 0.98                                        # the hand
        disc(h, px, py, f - 0.006, 0.055, 0.008, FLOUR, sides=8)
        for k in range(4):
            a = math.radians(66 + 17 * k)
            h.rod((px + 0.05 * math.cos(a), py + 0.05 * math.sin(a), f), (px + 0.125 * math.cos(a), py + 0.125 * math.sin(a), f), 0.013, FLOUR, "plaster", sides=4)
        h.rod((px - 0.03, py + 0.0, f), (px - 0.1, py + 0.045, f), 0.013, FLOUR, "plaster", sides=4)
    h.part = 0
    return h


BUILDERS = {"inn": inn, "shop": shop, "clinic": clinic, "gym": gym}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    wrong = []
    for name, build in BUILDERS.items():
        if a.only and name not in a.only.split(","):
            continue
        fresh()
        h = build()
        fx, _fy, fz = CONTRACT[name]["footprint"]
        for q in h.points:                                               # leaves root in the ground, not far under it
            q.z = max(q.z, -0.08)
        h.hold(fx / 2 + 0.05, fz / 2 + 0.05)
        lo, hi = h.bounds()
        print("HOUSE-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        stray = {tuple(round(v, 2) for v in (q.x, q.z, -q.y)) for q in h.points if 0.12 < q.z < 1.7 and (abs(q.x) > fx / 2 + 0.06 or abs(q.y) > fz / 2 + 0.06)}
        if stray:
            wrong.append("%s stands outside its footprint at %s" % (name, sorted(stray)[:6]))
        total = h.export(a.out, name, door_spot(name), samples=8 if a.quick else 64, size=512 if a.quick else 1024)
        if not BUDGET[0] <= total <= BUDGET[1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, BUDGET))
    if wrong:
        raise SystemExit("build_houses: " + "; ".join(wrong))


if __name__ == "__main__":
    main()
