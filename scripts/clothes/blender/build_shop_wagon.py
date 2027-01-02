"""The travelling clothes shop in the town, as assets/clothes/shop-wagon.glb with its baked light: a small round-roofed caravan on
four spoked wheels, a striped awning over its shop window, and a big soft felt hat on its roof that is seen from far off.

Run from the repo root (headless Blender, or bpy as a package):
  python3 scripts/clothes/blender/build_shop_wagon.py --out assets/clothes [--quick]

It is painted as the town's houses are (scripts/story/blender/house_kit.py): the materials "Palette", "Glow"
and "Leaves", <name>-light.png the soft shade, <name>-night.png the lamplight. Its front faces +z. "Door" is a mesh of its own (both
leaves, shut), along +x from its hinge, its origin on the hinge at the floor, a dark space behind it.
"""
import argparse
import math
import os
import sys

import bpy  # noqa: F401  (first: as a package it brings bmesh)
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "story", "blender"))
from house_kit import BANDS, DOOR, GLOW, HALL, SIZE, TEXEL, House, at, fresh, pane_uv, shade  # noqa: E402
from build_hearth_houses import IRON, WOOD, WOOD_DARK, lantern  # noqa: E402

TEAL, TEAL_DARK, TEAL_PALE = "34aaa3", "23787a", "74cbbd"
CREAM, GOLD, CORAL, PLUM = "fde6b8", "eeae3a", "f0704f", "963a78"
ROOF = "f0c262"
STRAW = "f0cf7c"
BUDGET = (6000, 11500)                                        # (three heavy wild titans and the town must stay within test_hearth.gd's limit)

# The body: half as long as it is, its back and front, the floor, where the walls end and the roof's round begins.
HALF, BACK, FRONT = 1.28, -0.9, 0.7
FLOOR, SPRING, RISE = 0.45, 1.95, 0.68
ROUND = (HALF ** 2 + RISE ** 2) / (2 * RISE)                 # the round of the walls' heads (the roof's inside)
MIDDLE = SPRING + RISE - ROUND                               # its middle's height
THICK = 0.075                                                # the roof
EAVE = 1.32                                                  # the roof's inside edge
ROOF_BACK, ROOF_FRONT = -0.985, 0.9
SWEEP = math.asin(EAVE / ROUND)
# The doorway, the shop window.
DOOR_X, DOOR_HALF, DOOR_TOP, DOOR_RISE = -0.66, 0.33, 2.05, 0.12
WINDOW = (-0.13, 1.07, 1.05, 1.83)


class Wagon(House):
    """Small parts keep plain edges: from the path nobody sees a rounding under a centimetre, and it costs three times the triangles."""

    def span(self, *parts, bevel: float = 0.0, **more) -> None:
        super().span(*parts, bevel=bevel if bevel > 0.0085 else 0.0, **more)

    def plate(self, *parts, bevel: float = 0.0, **more) -> None:
        super().plate(*parts, bevel=bevel if bevel > 0.0055 else 0.0, **more)


def head(x: float) -> float:
    """How high the walls reach at `x`."""
    return MIDDLE + math.sqrt(max(ROUND ** 2 - x * x, 0.0))


def loft(h: House, rings: list, code: str, paint: str = "plain", closed: bool = False, caps: bool = False, soft: float = 50.0, away: tuple | None = None, loop_rings: bool = False,
         stretch: float = 1.0) -> None:
    """A skin over `rings`, each the same number of Godot points. `closed`: a ring's end meets its start. `loop_rings`: the last ring
    meets the first. `away`: an open skin faces away from this point. Its paint runs along the rings' row."""
    bm = bmesh.new()
    n = len(rings[0])
    made = [[bm.verts.new(at(*p)) for p in ring] for ring in rings]
    across = [0.0]
    for i in range(n if closed else n - 1):
        across.append(across[-1] + max((made[k][i].co - made[k][(i + 1) % n].co).length for k in range(len(made))))
    along = [0.0]
    for a, b in zip(made, made[1:] + made[:1]):
        along.append(along[-1] + max((p.co - q.co).length for p, q in zip(a, b)))
    top, tall = BANDS[paint]
    shift = h.rng.random()
    lay: dict = {}
    count = len(made) if loop_rings else len(made) - 1

    def uv(i: int, k: int) -> tuple:
        t = across[k] / max(across[-1], 1e-6)
        part = min(1.0, max(across[-1] * TEXEL * 1.5 / tall, 0.12)) if across[-1] < 0.05 else 1.0
        return (along[i] * TEXEL / SIZE * stretch + shift, 1.0 - (top + 1 + (0.5 + (t - 0.5) * part) * (tall - 2)) / SIZE)
    for i in range(count):
        a, b = made[i], made[(i + 1) % len(made)]
        for k in range(n if closed else n - 1):
            j = (k + 1) % n
            quad = [(a[k], uv(i, k)), (a[j], uv(i, k + 1)), (b[j], uv(i + 1, k + 1)), (b[k], uv(i + 1, k))]
            f = bm.faces.new([v for v, _ in quad])
            for v, spot in quad:
                lay[(f, v)] = spot
    if caps:
        for ring in (made[0], made[-1]):
            f = bm.faces.new(ring)
            for v in ring:
                lay[(f, v)] = (v.co.x * TEXEL / SIZE + shift, 1.0 - (top + tall * 0.5) / SIZE + v.co.z * 0.01)
    if away is None:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    if away is not None:
        c = at(*away)
        if sum(f.normal.dot(f.calc_center_median() - c) * f.calc_area() for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
            bm.normal_update()
    h.add(bm, code, paint, uv=lambda f, loop: lay[(f, loop.vert)], soft=soft)


def disc(h: House, centre: tuple, r: float, kind: str, sides: int = 16, zoom: float = 0.4, middle: float = 0.42) -> None:
    """A round lit pane facing south."""
    x, y, z = centre
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(at(x + r * math.cos(math.tau * k / sides), y + r * math.sin(math.tau * k / sides), z)) for k in range(sides)])
    bm.normal_update()
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    h.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv(kind, 0.5 + (l.vert.co.x - x) / r * zoom, middle - (l.vert.co.z - y) / r * zoom))


def ring(h: House, centre: tuple, r_in: float, r_out: float, z0: float, z1: float, code: str, paint: str = "trim", sides: int = 16) -> None:
    h.arch(centre, r_in, r_out, z0, z1, code, paint, sides=sides, start=0.0, end=2 * math.pi)


# ---------------------------------------------------------------- the body
def end_wall(h: House, z: float, out: int, code: str, holes: list) -> None:
    """The front (out 1) or the back (-1): boards up to the round of the roof, `holes` [(from, to, low, high)...] left open."""
    cuts = {-HALF + 2 * HALF * k / 18 for k in range(19)}
    for x0, x1, _y0, _y1 in holes:
        cuts = {c for c in cuts if min(abs(c - x0), abs(c - x1)) > 0.05} | {x0, x1}
    cuts = sorted(cuts)
    bm = bmesh.new()
    for a, b in zip(cuts, cuts[1:]):
        hole = [q for q in holes if q[0] < (a + b) / 2 < q[1]]
        runs = [(FLOOR - 0.05, FLOOR - 0.05, head(a), head(b))] if not hole else [(FLOOR - 0.05, FLOOR - 0.05, hole[0][2], hole[0][2]), (hole[0][3], hole[0][3], head(a), head(b))]
        for a0, b0, a1, b1 in runs:
            if min(a1 - a0, b1 - b0) < 1e-3:
                continue
            f = bm.faces.new([bm.verts.new(at(*p)) for p in ((a, a0, z), (b, b0, z), (b, b1, z), (a, a1, z))])
            f.normal_update()
            if f.normal.dot(at(0, 0, out)) < 0:
                f.normal_flip()
    h.add(bm, code, "batten", origin=FLOOR, soft=5.0)


def roof(h: House) -> None:
    """The barrel: five courses of round shingles down each side, each lapping over the next, a boarded underside."""
    top, tall = BANDS["scale"]
    courses, parts = 5, 2
    r = ROUND + THICK
    long = SWEEP / courses
    grow = (tall / TEXEL) / (r * long)
    for side in (-1, 1):
        for k in range(courses):
            slide = h.rng.randrange(32) / 32
            a0, a1 = long * k, long * (k + 1)
            lap = 0.012
            rows = [(a0 + (a1 - a0) * j / parts, r + lap * j / parts, j / parts) for j in range(parts + 1)]
            bm = bmesh.new()
            made = [[bm.verts.new(at(side * g * math.sin(a), MIDDLE + g * math.cos(a), z)) for z in (ROOF_BACK, ROOF_FRONT)] for a, g, _t in rows]
            down = {v: row[2] for row, vs in zip(rows, made) for v in vs}
            for p, q in zip(made, made[1:]):
                f = bm.faces.new((p[0], p[1], q[1], q[0]))
                f.normal_update()
                if f.normal.z < 0:
                    f.normal_flip()
            first = len(h.normals)
            code = shade(ROOF, (1.0, 0.97, 1.03, 0.96, 1.0)[k])
            h.add(bm, code, "scale", uv=lambda _f, l, down=down, slide=slide: (-side * l.vert.co.y * TEXEL / SIZE * grow + slide, 1.0 - (top + min(max(down[l.vert], 0.004), 0.996) * tall) / SIZE), soft=60)
            for i in range(first, len(h.normals)):
                p = h.points[i]
                h.normals[i] = Vector((p.x, 0.0, p.z - MIDDLE)).normalized()
            loft(h, [[(side * g * math.sin(a1), MIDDLE + g * math.cos(a1), z) for g in (r - 0.004, r + lap)] for z in (ROOF_BACK, ROOF_FRONT)], shade(code, 0.95), "grain", away=(0, 3.5, 0))
    g = r + 0.002                                            # a gold cap along the ridge
    loft(h, [[(x, MIDDLE + g + up, z) for x, up in ((-0.06, -0.012), (-0.045, 0.012), (0.0, 0.021), (0.045, 0.012), (0.06, -0.012))] for z in (ROOF_BACK, ROOF_FRONT)], GOLD, "trim", away=(0, 0, 0), soft=80)
    n = 16
    loft(h, [[(ROUND * math.sin(-SWEEP + 2 * SWEEP * k / n), MIDDLE + ROUND * math.cos(-SWEEP + 2 * SWEEP * k / n), z) for z in (ROOF_BACK, ROOF_FRONT)] for k in range(n + 1)], "c9a877", "grain", away=(0, 5, 0), soft=60)
    for side in (-1, 1):                                     # the eaves: a rounded board that closes the roof's edge
        g0, g1 = ROUND - 0.03, ROUND + THICK + 0.024
        a, da = SWEEP, 0.022
        line = [(g0, a - 0.02), (g1, a), (g1 + 0.004, a + da * 0.6), (g1 - 0.02, a + da), (g0 + 0.015, a + da), (g0, a + da * 0.5)]
        loft(h, [[(side * g * math.sin(q), MIDDLE + g * math.cos(q), z) for g, q in line] for z in (ROOF_BACK - 0.01, ROOF_FRONT + 0.01)], CREAM, "trim", closed=True, caps=True, soft=60)


def barge(h: House, z: float, out: int, scallops: int) -> None:
    """The carved board along the roof's round edge: a gold roll above, its lower edge cut in tongues (`scallops`; 0: plain)."""
    sweep = SWEEP + 0.028
    r0, r1 = ROUND - 0.045, ROUND + THICK + 0.035
    steps = scallops * 5 if scallops else 14
    rows = []
    for i in range(steps + 1):
        a = -sweep + 2 * sweep * i / steps
        t = (i % 5) / 5
        low = r0 - (0.075 * math.sin(math.pi * t) ** 0.7 if scallops and 0 < t else 0.0)
        s, c = math.sin(a), math.cos(a)
        rows.append([(g * s, MIDDLE + g * c, z + out * d) for g, d in ((low, 0.0), (low, 0.034), (r1, 0.036), (r1, -0.02))])
    loft(h, rows, CREAM, "trim", closed=True, caps=True, soft=40)
    roll = []
    n = 16
    for i in range(n + 1):
        a = -sweep + 2 * sweep * i / n
        roll.append([((r1 - 0.03 + 0.021 * math.cos(q)) * math.sin(a), MIDDLE + (r1 - 0.03 + 0.021 * math.cos(q)) * math.cos(a), z + out * (0.036 + 0.021 * math.sin(q))) for q in (-0.2, math.pi / 2, math.pi + 0.2)])
    loft(h, roll, GOLD, "metal", away=(0, MIDDLE + 1.2, z - out * 3), soft=80)
    for k in range(scallops):                                # a gold stud in each tongue
        a = -sweep + 2 * sweep * (k + 0.5) / scallops
        g = r0 - 0.012
        with h.turned(0.0 if out > 0 else 180.0):
            h.lathe((g * math.sin(a), MIDDLE + g * math.cos(a), abs(z) + 0.034), [(0.021, 0.0), (0.0, 0.015)], GOLD, "metal", sides=5, axis="south")


def panel(h: House, a: tuple, y: tuple, place: float, facing: str, motif: str) -> None:
    """A painted panel in a gold frame on a wall, a carved flower, spool or heart on it."""
    m = (a[0] + a[1]) / 2
    w = (a[1] - a[0]) / 2
    with h._placed(m, place, facing):
        h.span((-w, w), y, (0.0, 0.016), GOLD, "trim", bevel=0.01, drop="n")
        h.span((-w + 0.035, w - 0.035), (y[0] + 0.035, y[1] - 0.035), (0.016, 0.0195), TEAL_PALE, "trim", drop="nsewtb".replace("s", ""))
        c = (y[0] + y[1]) / 2
        if motif == "flower":
            for k in range(6):
                q = math.tau * k / 6 + 0.26
                h.lathe((0.06 * math.cos(q), c + 0.06 * math.sin(q), 0.019), [(0.042, 0.0), (0.0, 0.016)], CREAM, "plain", sides=6, axis="south")
            h.lathe((0.0, c, 0.024), [(0.036, 0.0), (0.0, 0.02)], CORAL, "plain", sides=8, axis="south")
            for way in (-1, 1):
                leafy(h, way * 0.18, c, way)
        elif motif == "heart":
            pts = [(0.1 * math.sin(t) ** 3, c + 0.007 + 0.0066 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in [math.tau * k / 14 for k in range(14)]]
            h.plate(pts, 0.019, 0.034, CORAL, "plain", bevel=0.006)
            for way in (-1, 1):
                leafy(h, way * 0.18, c, way)
        elif motif == "spool":
            h.span((-0.055, 0.055), (c + 0.05, c + 0.075), (0.019, 0.034), WOOD, "grain", drop="n")
            h.span((-0.055, 0.055), (c - 0.075, c - 0.05), (0.019, 0.034), WOOD, "grain", drop="n")
            for k in range(4):
                h.span((-0.042, 0.042), (c - 0.05 + 0.025 * k, c - 0.026 + 0.025 * k), (0.019, 0.036), shade(CORAL, 1.05 - 0.06 * (k % 2)), "plain", drop="ntb")
            for way in (-1, 1):
                leafy(h, way * 0.18, c, way)


def leafy(h: House, x: float, y: float, way: int) -> None:
    """A curl of three painted leaves beside a motif."""
    for dx, dy, turn, big in ((0.0, 0.0, 0, 1.35), (0.035 * way, 0.05, 42, 1.0), (0.035 * way, -0.05, -42, 1.0)):
        q = math.radians(turn * way)
        c, s = math.cos(q), math.sin(q)
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(at(x + dx + (u * c - v * s) * 0.045 * big, y + dy + (u * s + v * c) * 0.045 * big, 0.0225)) for u, v in ((-1, 0), (0.05, -0.38), (1, 0), (0.05, 0.38))])
        bm.normal_update()
        h.add(bm, CREAM, "plain")


# ---------------------------------------------------------------- the running gear
def wheel(h: House, x: float, z: float, r: float, facing: int, y: float = 0.0, spokes: int = 10) -> None:
    """A spoked wheel in the plane that faces south (`facing` 1) or north (-1), its foot at `y`: an iron tyre, a gold rim, cream
    spokes and a coral hub with a gold cap."""
    c = y + r
    sides = 16 if facing > 0 else 12                         # what stands behind is seen from further off
    with h.turned(0.0 if facing > 0 else 180.0):
        x, z = x * facing, z * facing

        def hoop(line: list, code: str, paint: str, closed: bool) -> None:
            loft(h, [[(x + g * math.sin(math.tau * k / sides), c + g * math.cos(math.tau * k / sides), z + d) for g, d in line] for k in range(sides)], code, paint, closed=closed, loop_rings=True, soft=50,
                 away=None if closed else (x, c, z))
        hoop([(r, -0.03), (r, 0.03), (r - 0.02, 0.036)], IRON, "metal", False)
        hoop([(r - 0.075, -0.024), (r - 0.012, -0.029), (r - 0.012, 0.031), (r - 0.07, 0.031)], GOLD, "trim", True)
        for k in range(spokes):
            a = math.tau * (k + 0.5) / spokes
            s, cc = math.sin(a), math.cos(a)
            rows = []
            for g, w in ((0.05, 0.016), (0.45 * r, 0.022), (r - 0.07, 0.016))[0 if facing > 0 else 1:]:
                rows.append([(x + g * s + w * cc * i, c + g * cc - w * s * i, z + 0.9 * w * j) for i, j in ((-1, 0), (0, -1), (1, 0), (0, 1))])
            loft(h, rows, CREAM, "trim", closed=True, soft=100)
        h.lathe((x, c, z - 0.04), [(0.07, 0.0), (0.07, 0.07), (0.05, 0.09)], CORAL, "trim", sides=8, axis="south", soft=35)
        h.lathe((x, c, z + 0.048), [(0.034, 0.0), (0.0, 0.024)], GOLD, "metal", sides=6, axis="south", soft=40)


def gear(h: House) -> None:
    """Wheels, axles, the frame under the floor and a drawer box slung between them."""
    z0, z1 = BACK - 0.06, FRONT + 0.095
    for x, r in ((-1.15, 0.285), (0.84, 0.385)):
        wheel(h, x, z1, r, 1, spokes=8)
        wheel(h, x, z0, r, -1, spokes=8)
        h.rod((x, r, z0 + 0.03), (x, r, z1 - 0.03), 0.032, IRON, "metal", sides=6)
        for z in (BACK + 0.16, FRONT - 0.16):                # the block each axle carries the frame on
            h.span((x - 0.06, x + 0.06), (r - 0.05, FLOOR - 0.07), (z - 0.05, z + 0.05), WOOD_DARK, "grain", drop="t")
    for z in (BACK + 0.16, FRONT - 0.16):
        h.span((-HALF + 0.02, HALF - 0.02), (0.3, FLOOR - 0.06), (z - 0.04, z + 0.04), WOOD_DARK, "grain", drop="t")
    h.span((-0.34, 0.36), (0.13, FLOOR - 0.06), (-0.6, FRONT - 0.1), shade(TEAL_DARK, 0.95), "grain", drop="t")   # the drawer box
    h.span((-0.29, 0.31), (0.17, 0.35), (FRONT - 0.1, FRONT - 0.08), TEAL, "trim", bevel=0.01, drop="n")
    ring(h, (0.01, 0.255), 0.022, 0.036, FRONT - 0.08, FRONT - 0.06, GOLD, "metal", sides=7)
    # The big wheel's guards, front and back.
    for out, z, wide in ((1, FRONT, 0.165), (-1, BACK, 0.135)):
        rows = []
        for k in range(10):
            a = -1.25 + 2.5 * k / 9
            s, c = math.sin(a), math.cos(a)
            rows.append([(0.84 + g * s, 0.385 + g * c, z + out * d) for g, d in ((0.418, 0.02), (0.418, wide), (0.44, wide - 0.006), (0.44, 0.02))])
        loft(h, rows, GOLD, "trim", closed=True, caps=True, soft=50)


def body(h: House) -> None:
    end_wall(h, FRONT, 1, TEAL, [(DOOR_X - DOOR_HALF, DOOR_X + DOOR_HALF, FLOOR + 0.02, DOOR_TOP), WINDOW])
    end_wall(h, BACK, -1, TEAL, [])
    for way, facing in ((-1, "west"), (1, "east")):
        h.wall((way * HALF, way * HALF), (FLOOR - 0.05, SPRING), (BACK, FRONT), TEAL, "batten", [(-0.38, 0.18, 1.2, 1.62)] if way > 0 else [], facing=facing, origin=FLOOR)
    h.span((-HALF, HALF), (FLOOR - 0.06, FLOOR - 0.05), (BACK, FRONT), shade(WOOD_DARK, 0.8), "grain", drop="nsewt")
    # The gold sill beam round the floor, the cream waist rail, the corner posts with their turned feet and heads.
    t = 0.045
    for y, d, code, bevel in (((FLOOR - 0.085, FLOOR + 0.045), t, GOLD, 0.016), ((0.985, 1.035), 0.034, CREAM, 0.012)):
        for z, out in ((FRONT, 1), (BACK, -1)):
            zs = tuple(sorted((z, z + (d if out > 0 else -0.024))))     # thin behind: the wheels run close there
            runs = [(-HALF - d, HALF + d)]
            if out > 0 and y[0] > FLOOR:
                runs = [(-HALF - d, DOOR_X - DOOR_HALF - 0.08), (DOOR_X + DOOR_HALF + 0.08, HALF + d)]
            for x in runs:
                h.span(x, y, zs, code, "trim", bevel=bevel, drop="n" if out > 0 else "s")
        for x, out in ((HALF, 1), (-HALF, -1)):
            h.span(tuple(sorted((x, x + out * d))), y, (BACK, FRONT), code, "trim", bevel=bevel, drop="ns" + ("w" if out > 0 else "e"))
    for x in (-1, 1):
        for z, out in ((FRONT, 1), (BACK, -1)):
            xs, zs = tuple(sorted((x * (HALF - 0.075), x * (HALF + 0.02)))), tuple(sorted((z - out * 0.075, z + out * 0.02)))
            h.span(xs, (FLOOR + 0.045, 0.985), zs, CREAM, "trim", bevel=0.018, drop="tb")
            h.span(xs, (1.035, SPRING + 0.02), zs, CREAM, "trim", bevel=0.018, drop="tb")
            for y in (1.1, 1.74):
                h.span((xs[0] - 0.012, xs[1] + 0.012), (y, y + 0.035), (zs[0] - 0.012, zs[1] + 0.012), GOLD, "metal")
    # ---- the right side: a window with a flower box, two painted panels
    h.window(-0.1, HALF, 0.56, (1.2, 1.62), "lamp", "east", CREAM, (1, 1), casing=0.06, deep=0.05)
    shelf_box(h, -0.1, 1.17, HALF, "east", 0.62, ("geranium", "daisy", "geranium"))
    # ---- the left side: coats on pegs
    pegs(h)
    # ---- the back: a round window, the spare wheel
    h.round_window(-0.62, BACK, 1.55, 0.2, "cat", "north", CREAM)
    wheel(h, 0.52, BACK - 0.065, 0.3, -1, y=1.2, spokes=8)
    h.lathe((0.52, 1.5, BACK - 0.02), [(0.03, -0.06), (0.03, 0.03)], IRON, "metal", sides=6, axis="south")
    for a, facing, place in (((-0.79, -0.13), "east", HALF), ((-0.07, 0.59), "east", HALF), ((-0.79, -0.13), "west", -HALF), ((-0.07, 0.59), "west", -HALF)):
        panel(h, a, (FLOOR + 0.085, 0.95), place, facing, "flower" if (a[0] < -0.5) == (place > 0) else "spool")
    for a, motif in (((-1.15, -0.5), "spool"), ((-0.42, 0.42), "heart")):
        panel(h, a, (FLOOR + 0.085, 0.95), BACK, "north", motif)


def shelf_box(h: House, a: float, top: float, place: float, facing: str, wide: float, flowers: tuple, out: float = 0.145, tall: float = 0.12) -> None:
    """A slim painted flower box under a window, its rim at `top`."""
    with h._placed(a, place, facing):
        z0, z1 = 0.0, out
        h.span((-wide / 2, wide / 2), (top - tall, top - 0.012), (z0, z1 - 0.01), CORAL, "trim", bevel=0.012, drop="n")
        h.span((-wide / 2 - 0.015, wide / 2 + 0.015), (top - 0.026, top), (z0, z1), CREAM, "trim", bevel=0.008, drop="n")
        h.span((-wide / 2 + 0.01, wide / 2 - 0.01), (top - 0.001, top + 0.002), (z0, z1 - 0.012), "5a4030", "plain", drop="nsewb")
        n = max(round(wide / 0.17), 2)
        for k in range(n):
            x = -wide / 2 + wide * (k + 0.5) / n + h.rng.uniform(-0.02, 0.02)
            s = h.rng.uniform(0.25, 0.29)
            h.leaf(flowers[k % len(flowers)], (x, top + s * 0.34, z1 * 0.74 + h.rng.uniform(-0.01, 0.015)), s, s * 0.95, h.rng.uniform(-28, 28), lean=-8)
        for k in range(n - 1):
            x = -wide / 2 + wide * (k + 1.0) / n
            h.leaf("strand", (x, top - 0.055, z1 + 0.012), 0.2, 0.2, h.rng.uniform(-10, 10), lean=-4)


def coat(h: House, a: float, top: float, code: str, trim: str, long: float, wide: float) -> None:
    """A coat on a peg against a south wall: a soft body, two hanging sleeves, a collar and buttons."""
    rows = []
    for t, w, d in ((0.0, 0.045, 0.03), (0.05, 0.11, 0.045), (0.12, 0.145, 0.055), (0.35, 0.13, 0.055), (0.7, 0.165, 0.065), (0.96, 0.2, 0.075), (1.0, 0.19, 0.065)):
        w *= wide
        rows.append([(a + w * math.sin(q) * (1.0 + 0.05 * math.sin(3 * q + 1) * t), top - long * t - 0.012 * math.cos(3 * q) * t, 0.012 + d * (0.5 + 0.5 * math.cos(q)) ** 0.8 * (1 + 0.22 * t * math.cos(5 * q))) for q in [-math.pi / 2 + math.pi * k / 6 for k in range(7)]])
    loft(h, rows, code, "plaster", away=(a, top - long * 0.5, -0.5), soft=80)
    for way in (-1, 1):
        x0 = a + way * 0.115 * wide
        h.rod((x0, top - 0.1 * long, 0.045), (a + way * 0.185 * wide, top - 0.62 * long, 0.075), 0.034, shade(code, 0.94), "plaster", sides=6)
        h.rod((a + way * 0.183 * wide, top - 0.6 * long, 0.074), (a + way * 0.188 * wide, top - 0.655 * long, 0.076), 0.039, trim, "plaster", sides=6)
        h.plate([(a + way * 0.002, top - 0.13 * long), (a + way * 0.075, top - 0.05 * long), (a + way * 0.04, top + 0.005), (a + way * 0.002, top - 0.03)][::way], 0.058, 0.074, trim, "plaster", bevel=0.004)
    for k in range(3):
        h.lathe((a, top - long * (0.32 + 0.17 * k), 0.062 + 0.006 * k), [(0.017, 0.0), (0.0, 0.012)], trim, "metal", sides=6, axis="south")


def pegs(h: House) -> None:
    with h._placed(-0.1, -HALF, "west"):
        h.span((-0.62, 0.62), (1.68, 1.75), (0.0, 0.022), CREAM, "trim", bevel=0.01, drop="n")
        for x in (-0.46, 0.0, 0.46):
            h.lathe((x, 1.71, 0.02), [(0.012, 0.0), (0.02, 0.066), (0.0, 0.08)], GOLD, "metal", sides=5, axis="south")
        coat(h, -0.42, 1.68, PLUM, GOLD, 0.58, 1.0)
        coat(h, 0.02, 1.68, GOLD, CREAM, 0.5, 0.95)
        # A striped scarf over the third peg.
        for x, long in ((0.415, 0.52), (0.49, 0.42)):
            n = 5
            for k in range(n):
                y0, y1 = 1.705 - long * k / n, 1.705 - long * (k + 1) / n
                h.span((x - 0.036, x + 0.036), (y1, y0), (0.024, 0.05), (CORAL, CREAM)[k % 2], "plaster", drop="nt" + ("b" if k < n - 1 else ""))


# ---------------------------------------------------------------- the front
def doorway(h: House) -> None:
    x, w = DOOR_X, DOOR_HALF
    r = (w * w + DOOR_RISE ** 2) / (2 * DOOR_RISE)
    cy, spring = DOOR_TOP - r, DOOR_TOP - DOOR_RISE
    a = math.acos(w / r)
    # The dark inside.
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = at(x + v.co.x * 2 * (w + 0.01), FLOOR + 0.02 + (v.co.z + 0.5) * (DOOR_TOP - FLOOR), FRONT - 0.3 + v.co.y * 0.5 + 0.0)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.y > 0.9], context="FACES")
    h.add(bm, HALL)
    # The frame: posts, a bent head, a gold keystone, a threshold.
    z0, z1 = FRONT - 0.09, FRONT + 0.045
    for way in (-1, 1):
        h.span(tuple(sorted((x + way * w, x + way * (w + 0.075)))), (FLOOR + 0.045, spring), (z0, z1), CREAM, "trim", bevel=0.014, drop="nb")
        h.span(tuple(sorted((x + way * w, x + way * (w + 0.09)))), (spring - 0.03, spring + 0.025), (z0, z1 + 0.012), GOLD, "trim", bevel=0.01, drop="n")
    h.arch((x, cy), r, r + 0.105, z0, z1, CREAM, "trim", sides=8, start=a, end=math.pi - a)
    h.span((x - 0.035, x + 0.035), (DOOR_TOP - 0.02, DOOR_TOP + 0.125), (FRONT, z1 + 0.018), GOLD, "trim", bevel=0.012, drop="n")
    h.span((x - w - 0.02, x + w + 0.02), (FLOOR - 0.02, FLOOR + 0.03), (z0, FRONT + 0.075), WOOD, "grain", bevel=0.012, drop="n")
    # The door: two leaves, one over the other, boards on a frame.
    h.part = DOOR
    d0, d1 = FRONT - 0.075, FRONT - 0.03
    gap, split = 0.006, 1.18
    round_ = [(x + (r - gap) * math.cos(a + (math.pi - 2 * a) * k / 8), cy + (r - gap) * math.sin(a + (math.pi - 2 * a) * k / 8)) for k in range(9)]
    upper = [(x - w + gap, split + 0.006), (x + w - gap, split + 0.006), *[(min(max(p[0], x - w + gap), x + w - gap), p[1]) for p in round_]]
    h.plate(upper, d0, d1, shade(CORAL, 0.94), "grain", bevel=0.01, along=at(0, 1, 0))
    h.span((x - w + gap, x + w - gap), (FLOOR + 0.035, split - 0.006), (d0, d1), shade(CORAL, 0.94), "grain", bevel=0.01, drop="n", along=at(0, 1, 0))
    n = 5
    for k in range(n):                                       # the boards, standing a little proud
        x0, x1 = x - w + 0.03 + (2 * w - 0.06) * k / n, x - w + 0.03 + (2 * w - 0.06) * (k + 1) / n
        tint = shade(CORAL, (1.0, 1.05, 0.97, 1.04, 1.0)[k])
        h.span((x0 + 0.004, x1 - 0.004), (FLOOR + 0.13, split - 0.09), (d1, d1 + 0.014), tint, "grain", bevel=0.006, drop="n", along=at(0, 1, 0))
    for y in (split - 0.075, split + 0.03):                  # gold straps on both leaves, with studs
        h.span((x - w + 0.012, x + w - 0.012), (y, y + 0.045), (d1, d1 + 0.02), GOLD, "metal", bevel=0.008, drop="n")
        for q in (-0.8, -0.27, 0.27):
            h.lathe((x + w * q, y + 0.0225, d1 + 0.02), [(0.012, 0.0), (0.0, 0.01)], shade(GOLD, 0.8), "metal", sides=5, axis="south")
    h.span((x - w + 0.012, x + w - 0.012), (FLOOR + 0.05, FLOOR + 0.115), (d1, d1 + 0.012), GOLD, "metal", bevel=0.006, drop="n")
    wy = 1.63
    disc(h, (x, wy, d1 + 0.006), 0.165, "lamp", zoom=0.36, middle=0.5)
    ring(h, (x, wy), 0.155, 0.225, d1, d1 + 0.04, GOLD, "trim", sides=14)
    h.span((x - 0.01, x + 0.01), (wy - 0.16, wy + 0.16), (d1 + 0.004, d1 + 0.024), CREAM, "trim", drop="ntb")
    h.span((x - 0.16, x + 0.16), (wy - 0.01, wy + 0.01), (d1 + 0.004, d1 + 0.024), CREAM, "trim", drop="new")
    h.lathe((x + w - 0.075, 1.03, d1 + 0.012), [(0.012, 0), (0.012, 0.03), (0.032, 0.046), (0.0, 0.07)], GOLD, "metal", sides=7, axis="south")
    h.part = 0


def steps(h: House) -> None:
    x0, x1 = DOOR_X - 0.225, DOOR_X + 0.245
    for x in (x0 + 0.02, x1 - 0.055):
        h.plate([(FRONT + 0.05, 0.12), (1.22, 0.0), (1.4, 0.0), (1.4, 0.1), (1.19, 0.1), (1.19, 0.25), (0.97, 0.25), (0.97, 0.395), (FRONT + 0.05, 0.395)], x, x + 0.035, shade(WOOD, 0.86), "grain", facing="east", back=True)
    for top, z in ((0.435, (FRONT + 0.047, 1.0)), (0.29, (0.955, 1.215)), (0.14, (1.175, 1.43))):
        h.span((x0 - 0.01, x1 + 0.01), (top - 0.042, top), z, shade(WOOD, 1.12), "grain", bevel=0.014)
    # A turned post with a gold knob, a rope up to the door.
    px, pz = x1 + 0.035, 1.36
    h.lathe((px, 0.0, pz), [(0.034, 0.0), (0.034, 0.05), (0.02, 0.08), (0.028, 0.3), (0.018, 0.6), (0.027, 0.65), (0.018, 0.74)], CREAM, "trim", sides=7, soft=60)
    h.ball((px, 0.77, pz), 0.038, GOLD, "metal", sides=10)
    pts = []
    for k in range(7):
        t = k / 6
        pts.append((px + (DOOR_X + DOOR_HALF + 0.045 - px) * t, 0.7 + 0.42 * t - 0.16 * math.sin(math.pi * t), pz + (FRONT + 0.06 - pz) * t))
    rope(h, pts, 0.013, CORAL)
    h.lathe((DOOR_X + DOOR_HALF + 0.045, 1.12, FRONT + 0.04), [(0.022, 0.0), (0.022, 0.02), (0.0, 0.035)], GOLD, "metal", sides=8, axis="south")


def rope(h: House, pts: list, r: float, code: str, sides: int = 4) -> None:
    rows = []
    for i, p in enumerate(pts):
        a, b = Vector(pts[max(i - 1, 0)]), Vector(pts[min(i + 1, len(pts) - 1)])
        way = (b - a).normalized()
        side = way.cross(Vector((0, 1, 0)))
        side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
        up = side.cross(way)
        rows.append([tuple(Vector(p) + side * r * math.cos(math.tau * k / sides) + up * r * math.sin(math.tau * k / sides)) for k in range(sides)])
    loft(h, rows, code, "plain", closed=True, caps=True, soft=80)


def shop_window(h: House) -> None:
    x0, x1, y0, y1 = WINDOW
    deep = FRONT - 0.34
    # The box behind it: a lit back, wooden sides, floor and ceiling.
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(at(*p)) for p in ((x0, y0, deep), (x1, y0, deep), (x1, y1, deep), (x0, y1, deep))])
    bm.normal_update()
    h.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv("hall", 0.1 + (l.vert.co.x - x0) / (x1 - x0) * 0.26, 0.54 - (l.vert.co.z - y0) * 0.29))
    for x, d in (((x0 - 0.02, x0), "nswtb"), ((x1, x1 + 0.02), "nsetb")):
        h.span(x, (y0, y1), (deep, FRONT), "e8c79a", "grain", drop=d)
    h.span((x0, x1), (y0 - 0.02, y0), (deep, FRONT), "d9a86c", "grain", drop="nsewb")
    h.span((x0, x1), (y1, y1 + 0.02), (deep, FRONT), "c9a070", "grain", drop="nsewt")
    # Curtains gathered at both sides.
    for way, x in ((1, x0), (-1, x1)):
        rows = []
        for y, w in ((y1, 0.2), (y1 - 0.15, 0.17), (y1 - 0.34, 0.1), (y1 - 0.42, 0.075), (y1 - 0.52, 0.1), (y0 + 0.01, 0.13)):
            rows.append([(x + way * w * k / 6, y, deep + 0.06 + 0.018 * math.cos(math.pi * k) * (0.6 + w * 3)) for k in range(7)])
        loft(h, rows, CORAL, "plaster", away=((x0 + x1) / 2, 1.4, -2), soft=80)
        h.span(tuple(sorted((x, x + way * 0.085))), (y1 - 0.435, y1 - 0.405), (deep + 0.03, deep + 0.092), GOLD, "metal", bevel=0.006, drop="n")
    # The casing: cream boards, a gold bead inside, a counter on brackets.
    c = 0.065
    for way, x in ((-1, x0), (1, x1)):
        h.span(tuple(sorted((x, x + way * c))), (y0 - 0.01, y1 + 0.01), (FRONT - 0.03, FRONT + 0.045), CREAM, "trim", bevel=0.014, drop="nb")
        h.span(tuple(sorted((x, x - way * 0.022))), (y0, y1), (FRONT - 0.02, FRONT + 0.02), GOLD, "trim", bevel=0.007, drop="ntb")
    h.span((x0 - c - 0.015, x1 + c + 0.015), (y1, y1 + 0.075), (FRONT - 0.03, FRONT + 0.055), CREAM, "trim", bevel=0.014, drop="n")
    h.span((x0 - c - 0.03, x1 + c + 0.03), (y0 - 0.045, y0 + 0.006), (FRONT - 0.03, FRONT + 0.1), shade(WOOD, 1.12), "grain", bevel=0.016, drop="n")
    for k in (1, 2):
        x = x0 + (x1 - x0) * k / 3
        h.span((x - 0.013, x + 0.013), (y0, y1), (FRONT - 0.02, FRONT + 0.012), CREAM, "trim", bevel=0.007, drop="tb")
    # What it sells.
    bay = [x0 + (x1 - x0) * (k + 0.5) / 3 for k in range(3)]
    z = FRONT - 0.17
    stand(h, bay[0], y0, z, 0.2)
    straw_hat(h, bay[0], y0 + 0.2, z)
    stand(h, bay[1], y0, z - 0.05, 0.36)
    cap(h, bay[1], y0 + 0.36, z - 0.05)
    stand(h, bay[2], y0, z, 0.22)
    beanie(h, bay[2], y0 + 0.22, z)
    folded_shirt(h, bay[1], y0 + 0.004, FRONT - 0.1)
    # The awning over it.
    awning(h, (x0 - 0.1, x1 + 0.055), y1 + 0.19, FRONT + 0.02, 0.44, 0.2, 9, 0.12)
    h.span((x0 - 0.115, x1 + 0.07), (y1 + 0.175, y1 + 0.215), (FRONT, FRONT + 0.045), GOLD, "trim", bevel=0.01, drop="n")
    shelf_box(h, (x0 + x1) / 2, y0 - 0.048, FRONT, "south", x1 - x0 - 0.1, ("geranium", "daisy", "pink", "daisy"), out=0.18, tall=0.125)


def awning(h: House, x: tuple, y: float, z: float, out: float, drop: float, n: int, hang: float) -> None:
    """The striped cloth over the window, a little hollow, its front edge cut in round tongues, on two gold arms."""
    line = [(0.0, 0.0), (0.45, 0.54), (1.0, 1.0)]           # (out, down), as shares
    for k in range(n):
        a, b = x[0] + (x[1] - x[0]) * k / n, x[0] + (x[1] - x[0]) * (k + 1) / n
        code = (CORAL, CREAM)[k % 2]
        for up, under in ((0.0, 0), (-0.012, 1)):
            loft(h, [[(p, y - drop * d + up, z + out * o) for o, d in line] for p in (a, b)], code, "plaster", away=((a + b) / 2, y - 3.0 if not under else y + 3.0, z), soft=60)
        m, w, e = (a + b) / 2, (b - a) / 2, y - drop + 0.002
        tongue = [(a, e), (a, e - hang * 0.5)] + [(m - w * math.cos(math.pi * j / 5), e - hang * (0.5 + 0.5 * math.sin(math.pi * j / 5))) for j in range(1, 5)] + [(b, e - hang * 0.5), (b, e)]
        for d, way in ((0.004, 1), (-0.01, -1)):
            bm = bmesh.new()
            f = bm.faces.new([bm.verts.new(at(p, u, z + out + d + 0.02 * (e - u) / hang)) for p, u in tongue])
            f.normal_update()
            if f.normal.dot(at(0, 0, way)) < 0:
                f.normal_flip()
            h.add(bm, shade(code, 0.97), "plaster", along=at(1, 0, 0))
    h.rod((x[0], y - drop - 0.004, z + out - 0.012), (x[1], y - drop - 0.004, z + out - 0.012), 0.012, GOLD, "metal", sides=5)
    for sx, way in ((x[0], 1), (x[1], -1)):
        h.plate([(z, y - 0.01), (z, y - drop * 0.8), (z + out, y - drop - 0.008), (z + out * 0.66, y - drop * 0.75), (z + out * 0.3, y - drop * 0.4)], sx + way * 0.002, sx + way * 0.01, CORAL, "plaster", facing="east", back=True)
        h.rod((sx + way * 0.02, y - drop - 0.12, z), (sx + way * 0.02, y - drop - 0.01, z + out - 0.02), 0.011, GOLD, "metal", sides=5)


def stand(h: House, x: float, y: float, z: float, high: float) -> None:
    h.lathe((x, y, z), [(0.06, 0.0), (0.056, 0.016), (0.013, 0.03), (0.013, high - 0.02), (0.045, high + 0.02)], WOOD_DARK, "trim", sides=5, soft=50)


def straw_hat(h: House, x: float, y: float, z: float) -> None:
    h.lathe((x, y, z), [(0.1, 0.0), (0.165, 0.003), (0.092, 0.022), (0.088, 0.07), (0.07, 0.106), (0.0, 0.118)], STRAW, "grain", sides=10, soft=50)
    h.lathe((x, y, z), [(0.0945, 0.02), (0.0925, 0.053)], CORAL, "plain", sides=10)


def cap(h: House, x: float, y: float, z: float) -> None:
    """A soft plum bowler with a feather."""
    h.lathe((x, y, z), [(0.08, 0.006), (0.142, 0.024), (0.088, 0.022), (0.094, 0.07), (0.08, 0.118), (0.0, 0.148)], PLUM, "plaster", sides=10, soft=60)
    h.lathe((x, y, z), [(0.0945, 0.022), (0.0965, 0.053)], GOLD, "plain", sides=10)
    h.plate([(x + 0.06, y + 0.035), (x + 0.085, y + 0.04), (x + 0.115, y + 0.12), (x + 0.105, y + 0.175), (x + 0.075, y + 0.12)], z + 0.075, z + 0.083, CREAM, "plain", back=True)


def beanie(h: House, x: float, y: float, z: float) -> None:
    h.lathe((x, y, z), [(0.088, -0.03), (0.104, -0.026), (0.108, 0.0), (0.104, 0.024), (0.092, 0.028)], CREAM, "louvre", sides=10, soft=60)
    h.lathe((x, y, z), [(0.096, 0.022), (0.1, 0.05), (0.086, 0.095), (0.052, 0.125), (0.0, 0.135)], TEAL, "louvre", sides=10, soft=70)
    h.ball((x, y + 0.158, z), 0.036, CORAL, "plaster", sides=8)


def folded_shirt(h: House, x: float, y: float, z: float) -> None:
    """Two folded shirts, the upper one leaning on the lower towards the street."""
    h.span((x - 0.12, x + 0.12), (y, y + 0.032), (z - 0.075, z + 0.075), GOLD, "plaster", bevel=0.014)
    with h.moved(x, y + 0.036, z + 0.045), h.tilted(24.0, (0, 0, 0)):
        h.span((-0.105, 0.105), (0.0, 0.2), (-0.03, 0.0), TEAL_PALE, "plaster", bevel=0.013)
        for way in (-1, 1):
            h.plate([(way * 0.002, 0.135), (way * 0.052, 0.165), (way * 0.045, 0.203), (way * 0.002, 0.18)][::way], 0.0, 0.012, CREAM, "plain", bevel=0.003)
        h.span((-0.011, 0.011), (0.012, 0.14), (0.0, 0.005), CREAM, "plain", drop="n")
        for k in range(3):
            h.lathe((0.0, 0.03 + 0.038 * k, 0.005), [(0.007, 0.0), (0.0, 0.005)], CORAL, "plain", sides=6, axis="south")


SHIRT = [(-0.055, 0.115), (-0.03, 0.09), (0.0, 0.082), (0.03, 0.09), (0.055, 0.115), (0.105, 0.09), (0.15, 0.012), (0.1, -0.022), (0.08, 0.012), (0.084, -0.115), (-0.084, -0.115), (-0.08, 0.012), (-0.1, -0.022), (-0.15, 0.012), (-0.105, 0.09)]


def sign(h: House, y: float, z: float) -> None:
    """The hanging board under the roof's middle: a shirt and a hat carved on it, two chains."""
    w, t, big = 0.31, 0.165, 1.13
    with h.moved(0.0, y, z, big):
        line = [(-w, -t + 0.05), (-w + 0.05, -t), (-0.1, -t), (0.0, -t - 0.035), (0.1, -t), (w - 0.05, -t), (w, -t + 0.05), (w, t - 0.05), (w - 0.05, t), (-w + 0.05, t), (-w, t - 0.05)]
        h.plate(line, -0.03, 0.012, GOLD, "trim", bevel=0.012, back=True)
        inner = [(a * 0.9, b * 0.86) for a, b in line]
        h.plate(inner, 0.012, 0.017, WOOD_DARK, "grain", along=at(1, 0, 0))
        h.plate([(a * 0.9 - 0.13, b * 0.9 - 0.004) for a, b in SHIRT], 0.017, 0.04, CORAL, "plain", bevel=0.007)
        h.plate([(-0.13 + a, b) for a, b in ((-0.032, 0.09), (0.0, 0.066), (0.032, 0.09), (0.04, 0.099), (0.0, 0.05), (-0.04, 0.099))][::-1], 0.04, 0.044, CREAM, "plain")
        for k in range(3):
            h.lathe((-0.13, 0.024 - 0.04 * k, 0.038), [(0.011, 0.0), (0.0, 0.008)], CREAM, "plain", sides=6, axis="south")
        hx, hy = 0.145, -0.05
        h.plate([(hx + a, hy + b) for a, b in ((-0.125, 0.0), (-0.08, -0.024), (0.0, -0.032), (0.08, -0.024), (0.125, 0.0), (0.08, 0.018), (-0.08, 0.018))], 0.017, 0.036, "c4579f", "plain", bevel=0.006)
        h.plate([(hx + a, hy + b) for a, b in ((-0.076, 0.012), (0.076, 0.012), (0.072, 0.055), (0.058, 0.095), (0.082, 0.104), (0.092, 0.08), (0.11, 0.09), (0.108, 0.122), (0.078, 0.148), (0.028, 0.156), (-0.028, 0.138), (-0.064, 0.085))], 0.017, 0.042, "c4579f", "plain", bevel=0.007)
        h.plate([(hx + a, hy + b) for a, b in ((-0.079, 0.01), (0.079, 0.01), (0.074, 0.044), (-0.071, 0.044))], 0.042, 0.047, CORAL, "plain")
    for x in (-0.22, 0.22):
        top = head(x)
        for k in range(2):
            y0, y1 = y + (t - 0.012) * big, top
            a, b = y0 + (y1 - y0) * k / 3, y0 + (y1 - y0) * (k + 1) / 3
            with h.turned(90.0 * (k % 2), x, z - 0.009):
                ring_link(h, x, (a + b) / 2, z - 0.009, (b - a) / 2 + 0.008)


def ring_link(h: House, x: float, y: float, z: float, r: float) -> None:
    n = 6
    loft(h, [[(x + (g * 0.6) * math.sin(math.tau * k / n), y + g * math.cos(math.tau * k / n), z + d) for g, d in ((r, 0.0), (r - 0.012, 0.007), (r - 0.012, -0.007))] for k in range(n)], IRON, "metal", closed=True, loop_rings=True, soft=80)


def bunting(h: House, a: tuple, b: tuple, hang: float, n: int, out: tuple, size: float = 0.1) -> None:
    """Little flags on a cord from `a` to `b` (Godot points), hanging `hang` in the middle; `out`: the way they face."""
    def spot(t: float) -> Vector:
        return Vector(a).lerp(Vector(b), t) - Vector((0, 4 * hang * t * (1 - t), 0))
    rope(h, [tuple(spot(k / n)) for k in range(n + 1)], 0.007, CREAM, sides=3)
    o = Vector(out)
    for k in range(n):
        p, q = spot((k + 0.12) / n), spot((k + 0.88) / n)
        m = (p + q) / 2 - Vector((0, size * 1.25, 0)) + o * 0.012
        code = (CORAL, GOLD, PLUM, CREAM)[k % 4]
        bm = bmesh.new()
        for d in (0.006, -0.006):
            f = bm.faces.new([bm.verts.new(at(*(v + o * d))) for v in (p, q, m)])
            f.normal_update()
            if f.normal.dot(at(*(o * d))) < 0:
                f.normal_flip()
        h.add(bm, code, "plaster", along=at(0, 1, 0))


# ---------------------------------------------------------------- the hat on the roof
def big_hat(h: House, x: float, z: float) -> None:
    """The landmark: a soft pointed felt hat, its brim lying on the round roof, its tip flopped over, a coral ribbon with a big
    gold button."""
    sides = 20
    base = MIDDLE + ROUND + THICK

    def drape(px: float) -> float:
        g = ROUND + THICK + 0.026
        return MIDDLE + math.sqrt(g * g - px * px) - base

    def brim(g: float, up: float, wave: float) -> list:
        out = []
        for k in range(sides):
            q = math.tau * k / sides
            px, pz = g * math.cos(q) * 1.04, g * math.sin(q) * 0.94
            lift = wave * (0.5 + 0.5 * math.sin(3 * q + 0.9)) + 0.6 * wave * (0.5 + 0.5 * math.cos(2 * q + 0.4))
            out.append((x + px, base + drape(px) * min(1.0, g / 0.5) + up + lift, z + pz))
        return out
    # The brim: over, round its edge, under; a coral cord along the edge.
    loft(h, [brim(0.36, 0.055, 0.0), brim(0.44, 0.028, 0.01), brim(0.53, 0.024, 0.045), brim(0.6, 0.034, 0.085), brim(0.625, 0.03, 0.092), brim(0.62, 0.012, 0.09), brim(0.45, 0.0, 0.012)], PLUM, "plaster",
         closed=True, soft=80, away=(x, base - 0.0, z) if False else None)
    cord = brim(0.63, 0.024, 0.093)
    rows = []
    for k in range(sides):
        p = Vector(cord[k])
        o = Vector((p.x - x, 0, p.z - z)).normalized()
        rows.append([tuple(p + o * 0.018 * math.cos(math.tau * j / 4) + Vector((0, 0.018 * math.sin(math.tau * j / 4), 0))) for j in range(4)])
    loft(h, rows, CORAL, "plain", closed=True, loop_rings=True, soft=80)
    # The crown: round and full below, one soft fold, its tip flopped over to the right with a gold bobble.
    #        up,    aside,  forward, radius
    line = [(0.04, 0.0, 0.0, 0.4), (0.13, 0.0, 0.0, 0.408), (0.25, 0.0, 0.004, 0.402), (0.345, -0.006, 0.006, 0.375), (0.425, -0.016, 0.01, 0.325), (0.468, -0.02, 0.012, 0.298), (0.53, -0.012, 0.018, 0.288), (0.605, 0.012, 0.026, 0.236),
            (0.66, 0.05, 0.034, 0.186), (0.698, 0.115, 0.046, 0.14), (0.692, 0.2, 0.058, 0.1), (0.64, 0.27, 0.066, 0.068), (0.56, 0.31, 0.07, 0.04)]
    rows = []
    for i, (up, dx, dz, g) in enumerate(line):
        a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
        lean = math.atan2(b[1] - a[1], b[0] - a[0]) if i > 3 else 0.0
        out = []
        for k in range(sides):
            q = math.tau * k / sides
            fold = 1.0 + 0.02 * math.sin(3 * q + i * 0.6) * min(max(i - 2, 0) / 4, 1.0)
            px, pz = g * fold * math.cos(q), g * fold * math.sin(q) * 0.96
            out.append((x + dx + px * math.cos(lean), base + up - px * math.sin(lean), z + dz + pz))
        rows.append(out)
    loft(h, rows, PLUM, "plaster", closed=True, soft=80, away=(x, base + 0.3, z))
    h.ball((x + 0.32, base + 0.505, z + 0.071), 0.066, GOLD, "plaster", sides=10)
    # Cream felt dots sewn on.
    for i, k, g in ((3, 7, 0.042), (4, 3, 0.038), (7, 5, 0.032), (3, 11, 0.036), (3, 1, 0.04), (4, 15, 0.04), (3, 18, 0.036), (7, 13, 0.03), (7, 17, 0.028)):
        p, along, up = Vector(rows[i][k]), Vector(rows[i][(k + 1) % sides]) - Vector(rows[i][k - 1]), Vector(rows[i + 1][k]) - Vector(rows[i - 1][k])
        along.normalize()
        up = (up - along * up.dot(along)).normalized()
        o = up.cross(along)
        if o.dot(p - Vector((x + line[i][1], p.y, z))) < 0:
            o = -o
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new(at(*(p + o * 0.007 + (along * math.cos(math.tau * j / 9) + up * math.sin(math.tau * j / 9)) * g))) for j in range(9)])
        f.normal_update()
        if f.normal.dot(at(*o)) < 0:
            f.normal_flip()
        h.add(bm, CREAM, "plaster")
    # The ribbon and its button.
    def band(up: float, g: float) -> list:
        return [(x + g * math.cos(math.tau * k / sides), base + up, z + g * math.sin(math.tau * k / sides) * 0.96) for k in range(sides)]
    loft(h, [band(0.1, 0.4), band(0.108, 0.425), band(0.238, 0.42), band(0.246, 0.396)], CORAL, "plaster", closed=True, soft=40, away=(x, base + 0.17, z))
    with h.moved(x - 0.1, base + 0.185, z + 0.395), h.turned(-14.0, 0.0, 0.0), h.tilted(3.0, (0, 0, 0)):
        h.lathe((0.0, 0.0, 0.0), [(0.12, 0.0), (0.127, 0.014), (0.124, 0.032), (0.106, 0.04), (0.094, 0.028), (0.0, 0.027)], GOLD, "trim", sides=12, axis="south", soft=40)
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            h.lathe((0.034 * dx, 0.034 * dy, 0.0275), [(0.018, 0.0), (0.0, 0.001)], shade(PLUM, 0.5), "plain", sides=5, axis="south")
        for way in (-1, 1):
            h.rod((-0.032, 0.032 * way, 0.031), (0.032, -0.032 * way, 0.031), 0.009, CREAM, "plain", sides=4)


def chimney(h: House, x: float, z: float) -> None:
    y = head(x) + 0.05
    h.lathe((x, y - 0.1, z), [(0.1, 0.0), (0.1, 0.13), (0.075, 0.16)], GOLD, "metal", sides=8, soft=35)
    h.lathe((x, y, z), [(0.058, 0.0), (0.058, 0.42)], IRON, "metal", sides=8)
    h.lathe((x, y + 0.2, z), [(0.066, 0.0), (0.066, 0.035)], GOLD, "metal", sides=10)
    h.lathe((x, y + 0.4, z), [(0.075, 0.0), (0.075, 0.03), (0.05, 0.035)], IRON, "metal", sides=8, soft=30)
    h.lathe((x, y + 0.45, z), [(0.115, 0.0), (0.12, 0.012), (0.05, 0.06), (0.0, 0.075)], CORAL, "metal", sides=8, soft=35)
    for k in range(3):
        a = math.tau * k / 3 + 0.4
        h.rod((x + 0.05 * math.sin(a), y + 0.42, z + 0.05 * math.cos(a)), (x + 0.055 * math.sin(a), y + 0.47, z + 0.055 * math.cos(a)), 0.007, IRON, "metal", sides=4)


def basket(h: House, x: float, z: float) -> None:
    """A round basket of cloth rolls."""
    line = [(0.125, 0.0), (0.15, 0.06), (0.165, 0.13), (0.172, 0.2), (0.178, 0.235)]
    h.lathe((x, 0.0, z), line, "c98f52", "louvre", sides=11, soft=50)
    for y, g in ((0.075, 0.156), (0.15, 0.169)):
        h.lathe((x, y, z), [(g, 0.0), (g + 0.013, 0.015), (g, 0.03)], shade("c98f52", 0.82), "grain", sides=11, soft=70)
    h.lathe((x, 0.222, z), [(0.165, 0.0), (0.194, 0.012), (0.18, 0.034), (0.155, 0.026)], shade("c98f52", 1.15), "grain", sides=11, soft=70)
    h.lathe((x, 0.17, z), [(0.16, 0.0), (0.0, 0.001)], "4a3324", "plain", sides=8)
    rolls = ((-0.085, 0.04, -0.13, 0.05, 0.52, 0.056, CORAL, CREAM), (0.075, 0.075, 0.12, 0.08, 0.45, 0.058, TEAL_PALE, TEAL), (-0.02, -0.055, -0.03, -0.03, 0.66, 0.058, GOLD, CORAL), (0.1, -0.045, 0.16, -0.03, 0.58, 0.052, PLUM, GOLD),
             (-0.012, 0.115, -0.02, 0.1, 0.37, 0.048, CREAM, CORAL))
    for dx, dz, lean_x, lean_z, tall, r, code, stripe in rolls:
        a, b = Vector((x + dx * 0.85, 0.17, z + dz * 0.85)), Vector((x + dx + lean_x * 0.7, tall, z + dz + lean_z * 0.7))
        d = (b - a).normalized()
        h.rod(tuple(a), tuple(b), r, code, "plaster", sides=7)
        for t in (0.74,):                                    # a woven stripe
            m = a.lerp(b, t)
            h.rod(tuple(m), tuple(m + d * 0.03), r + 0.003, stripe, "plaster", sides=7)
        for g, tint, up in ((0.8, shade(code, 0.74), 0.002), (0.6, shade(code, 1.1), 0.004), (0.32, "4a3324", 0.006)):   # the cloth's turns and the card tube
            side = d.cross(Vector((0, 0, 1))).normalized()
            over = side.cross(d)
            bm = bmesh.new()
            f = bm.faces.new([bm.verts.new(at(*(b + d * up + (side * math.cos(math.tau * k / 7) + over * math.sin(math.tau * k / 7)) * r * g))) for k in range(7)])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            h.add(bm, tint, "plain")


def wagon() -> House:
    h = Wagon("ShopWagon", seed=33)
    gear(h)
    body(h)
    roof(h)
    barge(h, ROOF_FRONT, 1, 13)
    barge(h, ROOF_BACK, -1, 0)
    doorway(h)
    steps(h)
    shop_window(h)
    sign(h, 2.285, FRONT + 0.125)
    for x in (-HALF + 0.028, HALF - 0.028):
        lantern(h, x, 1.6, FRONT + 0.02, 1.05)
    for x, way in ((EAVE + 0.02, 1), (-EAVE - 0.02, -1)):
        y = MIDDLE + ROUND * math.cos(SWEEP) - 0.035
        for z0, z1 in ((ROOF_BACK + 0.04, -0.05), (-0.05, ROOF_FRONT - 0.04)):
            bunting(h, (x, y, z0), (x, y, z1), 0.05, 6, (way, 0, 0), 0.085)
    r = ROUND - 0.12                                         # and across the back, under the round
    spots = [(r * math.sin(a), MIDDLE + r * math.cos(a) - 0.05, BACK - 0.05) for a in (-0.78, 0.0, 0.78)]
    for a, b in zip(spots, spots[1:]):
        bunting(h, a, b, -0.06, 6, (0, 0, -1), 0.11)
    big_hat(h, 0.0, 0.29)
    chimney(h, -0.78, -0.55)
    basket(h, 0.1, 1.12)
    # Grass at the wheels' feet.
    for x, z in ((-1.2, FRONT + 0.16), (0.62, FRONT + 0.16), (1.05, FRONT + 0.15), (-1.2, BACK - 0.1), (0.7, BACK - 0.1), (1.1, BACK - 0.1), (-1.32, 0.2), (1.31, -0.3), (1.28, 0.25)):
        s = h.rng.uniform(0.16, 0.24)
        h.leaf(h.rng.choice(("tuft", "tuft", "sprig", "daisy")), (x, s * 0.42, z), s * 1.1, s, h.rng.uniform(-40, 40) + (180 if z < BACK else 0))
    return h


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    a = ap.parse_args(argv)
    fresh()
    h = wagon()
    lo, hi = h.bounds()
    print("HOUSE-BOUNDS shop-wagon x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    total = h.export(a.out, "shop-wagon", (DOOR_X - DOOR_HALF, FLOOR + 0.03, FRONT - 0.075), samples=8 if a.quick else 64, size=512 if a.quick else 1024)
    if not BUDGET[0] <= total <= BUDGET[1]:
        raise SystemExit("build_shop_wagon: %d triangles, outside %s" % (total, BUDGET))


if __name__ == "__main__":
    main()
