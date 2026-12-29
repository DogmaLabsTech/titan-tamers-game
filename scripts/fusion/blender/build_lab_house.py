"""The Fusion Lab's house in the town, as assets/fusion/lab-house.glb with its baked light: a round brick tower with a glazed ring and
a copper dome, and two glass pipes, one orange and one blue, that climb it and meet in the glowing ball on its mast.

Run from the repo root (headless Blender, or bpy as a package):
  python3 scripts/fusion/blender/build_lab_house.py --out assets/fusion [--quick]

It is painted as the town's houses are (scripts/story/blender/house_kit.py). What shines by day too keeps
a material of its own, "GlowCore" (the mesh "Ball": the pipes' coloured glass and the ball), which breathes (scripts/fusion/lab_door.gd).
"Door" is a mesh along +x from its hinge, its origin on the hinge, a dark hall behind it.
"""
import argparse
import math
import os
import sys

import bpy  # noqa: F401  (first: as a package it brings bmesh)
import bmesh
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "story", "blender"))
from build_lab import C, Part, WHITE_GLOW, material  # noqa: E402
from house_kit import BANDS, DOOR, GLOW, SIZE, TEXEL, House, at, fresh, pane_uv, shade  # noqa: E402
from build_hearth_houses import BRASS, BRICK, IRON, LIMESTONE, TERRACOTTA, WOOD, WOOD_DARK, lantern, pot  # noqa: E402

R = 1.75                    # the brick wall's radius (LabDoor.ROUND is where the tamer stops)
HALF, WALL = 0.5, 1.86      # the doorway's half width; the door's outer face, south of the middle
DOOR_THICK, DOOR_TALL, HALL = 0.07, 2.08, 1.05
TEAL, TEAL_DARK, COPPER = "3f9fa0", "226a74", "c9744a"
ORANGE, BLUE = "f0793a", "3f97ea"
BUDGET = (3000, 14000)
SIDES = 40
## The round wall, its foot and its belt leave this many of their SIDES open either side of the south, for the doorway (its
## stone piers close them off).
OPEN = 2


def round_wall(h: House, r: float, y: tuple, code: str, paint: str, whole: float, sides: int = SIDES, slope: float = 0.0) -> None:
    """A round wall of radius `r` from y[0] to y[1], its paint wrapped `whole` times round (no seam where bricks still meet).
    `slope`: how much narrower it is at its top."""
    top, tall = BANDS[paint]
    high = tall / TEXEL
    u0, row = y[0], 0
    while u0 < y[1] - 1e-4:
        u1 = min(y[0] + high * (row + 1), y[1])
        bm = bmesh.new()
        where = {}
        for k in range(OPEN, sides - OPEN):
            quad = []
            for i, u in ((k, u0), (k + 1, u0), (k + 1, u1), (k, u1)):
                a = 2 * math.pi * i / sides
                g = r - slope * (u - y[0]) / (y[1] - y[0])
                v = bm.verts.new(at(math.sin(a) * g, u, math.cos(a) * g))
                where[v] = (i / sides * whole + 0.38 * row, 1.0 - (top + (1.0 - (u - u0) / high) * tall) / SIZE)
                quad.append(v)
            bm.faces.new(quad)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        n = where                                                        # the corners' own places on the sheet
        for f in bm.faces:
            c = f.calc_center_median()
            if f.normal.dot(Vector((c.x, c.y, 0.0))) < 0:
                f.normal_flip()
        bm.normal_update()
        first = len(h.normals)
        h.add(bm, code, paint, uv=lambda _f, loop, n=n: n[loop.vert], soft=5.0)
        for i in range(first, len(h.normals)):                           # lit as one round wall
            p = h.points[i]
            h.normals[i] = Vector((p.x, p.y, 0.0)).normalized()
        u0, row = u1, row + 1


def round_band(h: House, profile: list, code: str, paint: str) -> None:
    """A moulding round the tower, [(radius, up)...], open at the doorway as the wall is."""
    bm = bmesh.new()
    rows = [[bm.verts.new(at(math.sin(math.tau * k / SIDES) * r, u, math.cos(math.tau * k / SIDES) * r)) for k in range(OPEN, SIDES - OPEN + 1)] for r, u in profile]
    top, tall = BANDS[paint]
    long = [0.0]
    for (r0, u0), (r1, u1) in zip(profile, profile[1:]):
        long.append(long[-1] + math.hypot(r1 - r0, u1 - u0))
    where = {v: (k / SIDES * 2.0, 1.0 - (top + 1 + (1.0 - long[i] / long[-1]) * (tall - 2)) / SIZE) for i, row in enumerate(rows) for k, v in enumerate(row)}
    for p, q in zip(rows, rows[1:]):
        for a, b, c, d in zip(p, p[1:], q[1:], q):
            bm.faces.new((a, b, c, d))
    bm.normal_update()
    h.add(bm, code, paint, uv=lambda _f, loop: where[loop.vert], soft=35.0)


def tube(h: House, path: list, radius: float, code: str, sides: int = 8, rounds: int = 5) -> None:
    """A bent pipe through Godot points, its corners rounded."""
    bm = bmesh.new()
    pipe_into(bm, path, radius, sides, rounds)
    h.add(bm, code, "metal", soft=70.0)


def pipe_into(bm: bmesh.types.BMesh, path: list, radius: float, sides: int, rounds: int) -> None:
    way = [at(*p) for p in path]
    pts = [way[0]]
    for a, b, c in zip(way, way[1:], way[2:]):
        r = min((b - a).length, (c - b).length) * 0.48
        p, q = b + (a - b).normalized() * r, b + (c - b).normalized() * r
        pts += [p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t for t in [i / rounds for i in range(rounds + 1)]]
    pts.append(way[-1])
    pts = [p for i, p in enumerate(pts) if i == 0 or (p - pts[i - 1]).length > 1e-3]
    rings, side = [], None
    for i, p in enumerate(pts):
        along = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        side = (along.orthogonal() if side is None else side - along * side.dot(along)).normalized()
        over = along.cross(side)
        rings.append([bm.verts.new(p + (side * math.cos(a) + over * math.sin(a)) * radius) for a in [math.tau * k / sides for k in range(sides)]])
    for a, b in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(rings[0])
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()


def porthole(h: House, degrees: float, y: float, r: float, kind: str, place: float = R) -> None:
    """A round brass window on the round wall, `degrees` from the south towards the east."""
    with h.turned(degrees):
        h.arch((0.0, y), r, r + 0.17, place - 0.06, place + 0.05, LIMESTONE, "plaster", sides=12, start=0.0, end=2 * math.pi, blocks=0.03)
        with h._placed(0.0, place + 0.035, "south"):
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(at((r + 0.01) * math.cos(math.tau * k / 16), y + (r + 0.01) * math.sin(math.tau * k / 16), 0.0)) for k in range(16)])
            bm.normal_update()
            bmesh.ops.triangulate(bm, faces=list(bm.faces))
            h.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv(kind, 0.5 + l.vert.co.x / r * 0.42, 0.42 - (l.vert.co.z - y) / r * 0.36))
        h.arch((0.0, y), r - 0.035, r + 0.045, place, place + 0.09, BRASS, "metal", sides=16, start=0.0, end=2 * math.pi)
        h.span((-0.014, 0.014), (y - r, y + r), (place + 0.035, place + 0.06), BRASS, "metal", drop="ntb")
        h.span((-r, r), (y - 0.014, y + 0.014), (place + 0.035, place + 0.06), BRASS, "metal", drop="new")


def drop(x: float, y: float, z: float, r: float, side: int) -> list:
    """Half of the lab's sign, two drops that make a round, as strips of quads (Godot points facing south): from a full round cut
    along an S, the rows level."""
    rows = []
    for k in range(17):
        u = math.cos(math.pi * k / 16)                                   # 1 at its top, -1 at its foot
        edge = math.sqrt(max(1.0 - u * u, 0.0))
        bulge = math.sqrt(max(0.25 - (abs(u) - 0.5) ** 2, 0.0)) * (1.0 if u > 0 else -1.0)
        a, b = (bulge, edge) if side > 0 else (-edge, bulge)
        rows.append((at(x + a * r, y + u * r, z), at(x + b * r, y + u * r, z)))
    return rows


def tower() -> tuple:
    h = House("Lab", seed=21)
    # ---- the round wall: a sloping stone foot, brick, a stone belt, a brass band with studs
    round_wall(h, R + 0.16, (0.0, 0.42), "fff6e6", "block", 2.0, slope=0.05)
    round_band(h, [(R + 0.1, 0.39), (R + 0.13, 0.4), (R + 0.13, 0.44), (R - 0.02, 0.48)], LIMESTONE, "plaster")
    round_wall(h, R, (0.42, 2.42), BRICK, "brick", 45 / 26)
    round_band(h, [(R - 0.02, 2.32), (R + 0.08, 2.35), (R + 0.08, 2.43), (R + 0.15, 2.48), (R + 0.15, 2.56), (R - 0.2, 2.6)], LIMESTONE, "plaster")
    for k in range(20):                                                  # brick blocks under the belt
        a = 360.0 * (k + 0.5) / 20
        if abs((a + 180) % 360 - 180) < 27:
            continue
        with h.turned(a):
            h.span((-0.055, 0.055), (2.2, 2.33), (R - 0.02, R + 0.085), LIMESTONE, "plaster", drop="nt")
    # ---- the glazed ring over it: twelve lit panes between brass bars, a brass band
    ring, y0, y1 = R - 0.13, 2.58, 2.98
    n = 14
    for k in range(n):
        with h.turned(360.0 * (k + 0.5) / n):
            w = ring * math.tan(math.pi / n)
            with h._placed(0.0, ring, "south"):
                h._pane((-w + 0.03, w - 0.03), (y0 + 0.04, y1), 0.0, ("works", "hall", "books")[k % 3])
            h.span((-w, w), (y0, y0 + 0.06), (ring - 0.03, ring + 0.03), BRASS, "metal", drop="new")
        with h.turned(360.0 * k / n):
            e = ring / math.cos(math.pi / n)
            h.span((-0.04, 0.04), (y0, y1 + 0.02), (e - 0.05, e + 0.03), LIMESTONE, "trim", bevel=0.01, drop="ntb")
    h.lathe((0.0, y1, 0.0), [(ring - 0.05, -0.02), (R + 0.02, 0.0), (R + 0.09, 0.05), (R + 0.09, 0.15), (R + 0.02, 0.19), (R - 0.06, 0.2)], BRASS, "metal", sides=SIDES, soft=35)
    for k in range(28):
        a = math.tau * k / 28
        h.lathe((math.sin(a) * (R + 0.09), y1 + 0.075, math.cos(a) * (R + 0.09)), [(0.026, 0.0), (0.0, 0.03)], shade(BRASS, 1.12), "metal", sides=5)
    # ---- the dome: twelve copper-green leaves with turned-up seams, brass ribs, its tip drawn up to the mast
    dy = y1 + 0.18
    line = [(R - 0.02, dy), (R - 0.03, dy + 0.22), (R - 0.16, dy + 0.52), (R - 0.42, dy + 0.82), (R - 0.78, dy + 1.08), (R - 1.16, dy + 1.27), (R - 1.45, dy + 1.42), (R - 1.56, dy + 1.58)]
    gores = 12
    for k in range(gores):
        code = shade(TEAL if k % 2 else "4aaea9", h.rng.uniform(0.96, 1.04))
        for j in (0, 1):
            a0, a1 = math.tau * (k + j / 2) / gores, math.tau * (k + (j + 1) / 2) / gores
            bm = bmesh.new()
            rows = [[bm.verts.new(at(math.sin(a) * r, u, math.cos(a) * r)) for a in (a0, a1)] for r, u in line]
            for p, q in zip(rows, rows[1:]):
                f = bm.faces.new((p[0], p[1], q[1], q[0]))
                f.normal_update()
                if f.normal.dot(f.calc_center_median() - at(0, dy, 0)) < 0:
                    f.normal_flip()
            first = len(h.normals)
            h.add(bm, code, "metal", soft=50.0, along=at(0, 1, 0))
            for i in range(first, len(h.normals)):
                p, m = h.points[i], h.normals[i]
                flat = Vector((p.x, p.y, 0.0)).normalized()
                h.normals[i] = (flat * math.hypot(m.x, m.y) + Vector((0, 0, m.z))).normalized()
        with h.turned(360.0 * k / gores):
            bm = bmesh.new()
            rows = [[bm.verts.new(at(x, u + up, r + out)) for x, out, up in ((-0.035, 0.0, -0.01), (-0.022, 0.035, 0.012), (0.022, 0.035, 0.012), (0.035, 0.0, -0.01))] for r, u in line]
            for p, q in zip(rows, rows[1:]):
                for j in range(3):
                    f = bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
                    f.normal_update()
                    if f.normal.dot(at((j - 1) * 0.6, 0.5, 1.0)) < 0:
                        f.normal_flip()
            h.add(bm, BRASS, "metal", soft=30.0, along=at(0, 1, 0))
    # ---- the mast: a brass foot, a copper coil, the ring that holds the ball
    my = line[-1][1]
    h.lathe((0.0, my - 0.06, 0.0), [(0.3, 0.0), (0.32, 0.05), (0.32, 0.12), (0.2, 0.18), (0.13, 0.22), (0.12, 1.02), (0.2, 1.08), (0.2, 1.14), (0.0, 1.16)], shade(BRASS, 0.9), "metal", sides=14, soft=35)
    for k in range(7):
        g = 0.2 - 0.008 * k
        h.lathe((0.0, my + 0.2 + 0.105 * k, 0.0), [(g - 0.05, 0.0), (g, 0.022), (g, 0.055), (g - 0.05, 0.077)], COPPER, "metal", sides=12, soft=80)
    ball = my + 1.42
    for k in range(3):                                                   # three claws round the ball
        a = math.tau * k / 3 + 0.5
        pts = [(0.12, my + 1.08), (0.3, my + 1.2), (0.345, ball + 0.02), (0.27, ball + 0.22)]
        for (r0, u0), (r1, u1) in zip(pts, pts[1:]):
            h.rod((math.sin(a) * r0, u0, math.cos(a) * r0), (math.sin(a) * r1, u1, math.cos(a) * r1), 0.024, BRASS, "metal", sides=5)
    h.lamp(0.0, ball - 0.1, 0.0, 1.0)
    # ---- the two pipes: up from the ground on each side of the door, over the dome, into the mast
    glows = []
    for sx, tint in ((-1, ORANGE), (1, BLUE)):
        a = math.radians(52.0 * sx)
        ox, oz = math.sin(a), math.cos(a)

        def spot(r: float, u: float, ox=ox, oz=oz) -> tuple:
            return (ox * r, u, oz * r)
        rp = R + 0.17
        h.lathe(spot(rp, 0.0), [(0.17, 0.0), (0.17, 0.05), (0.12, 0.1)], IRON, "metal", sides=10)
        tube(h, [spot(rp, 0.05), spot(rp, 0.78)], 0.075, COPPER)
        tube(h, [spot(rp, 1.42), spot(rp, 2.02)], 0.075, COPPER)
        for u, g in ((0.76, 0.125), (1.4, 0.125), (0.4, 0.1), (1.98, 0.11)):
            h.lathe(spot(rp, u - 0.035), [(g, 0.0), (g + 0.012, 0.02), (g + 0.012, 0.05), (g, 0.07)], BRASS, "metal", sides=10)
        glows.append(("ball", spot(rp, 1.09), 0.27, tint))
        h.lamp(*spot(rp + 0.35, 1.09), 0.45)
        over = [spot(rp, 2.0), spot(rp + 0.03, 2.75), spot(rp + 0.05, 3.32)]
        glows.append(("pipe", [*over, spot(R - 0.12, dy + 0.75), spot(R - 0.85, dy + 1.28), spot(0.5, my + 0.42), spot(0.1, my + 0.62)], 0.052, tint))
        for r_, u in ((rp + 0.04, 2.94), (R + 0.02, dy + 0.5), (R - 0.62, dy + 1.17)):   # brass clips over the glass
            h.ball(spot(r_, u), 0.09, BRASS, "metal", sides=8, squash=(1.0, 0.7, 1.0))
        with h.turned(52.0 * sx):                                        # a little wheel to turn it off
            h.lathe((0.0, 0.58, rp + 0.07), [(0.02, 0.0), (0.02, 0.07)], IRON, "metal", sides=6, axis="south")
            h.arch((0.0, 0.58), 0.07, 0.1, rp + 0.12, rp + 0.15, "c8322b", "metal", sides=10, start=0.0, end=2 * math.pi)
            for q in (0.0, math.pi / 2):
                h.rod((-0.08 * math.cos(q), 0.58 - 0.08 * math.sin(q), rp + 0.135), (0.08 * math.cos(q), 0.58 + 0.08 * math.sin(q), rp + 0.135), 0.012, "c8322b", "metal", sides=4)
    # ---- the doorway: a stone porch with a round head, the lab's sign over the door, lanterns, a worn step
    px, spring = 0.79, 2.14
    front = WALL
    for way in (-1, 1):
        xs = tuple(sorted((way * HALF, way * px)))
        for k in range(5):                                               # long and short stones
            u0 = 0.36 + (spring - 0.36) * k / 5
            wide = px + (0.03 if k % 2 else 0.0)
            h.span(tuple(sorted((way * HALF, way * wide))), (u0 + 0.006, u0 + (spring - 0.36) / 5 - 0.006), (1.35, front + (0.02 if k % 2 else 0.0)), shade(LIMESTONE, h.rng.uniform(0.93, 1.04)), "plaster", bevel=0.016, drop="n")
        h.span((xs[0] - 0.03 * (way < 0), xs[1] + 0.03 * (way > 0)), (0.0, 0.36), (1.35, front + 0.05), "f4ead6", "plaster", bevel=0.02, drop="bn")
        h.span((xs[0] - 0.05 * (way < 0) - 0.0, xs[1] + 0.05 * (way > 0)), (spring - 0.05, spring + 0.06), (1.35, front + 0.07), LIMESTONE, "plaster", bevel=0.018, drop="n")
    h.span((-HALF, HALF), (2.09, 2.15), (front - 0.1, front + 0.03), BRASS, "metal", bevel=0.01, drop="n")
    head = [(px * math.cos(math.pi * k / 14), spring + 0.06 + px * 0.92 * math.sin(math.pi * k / 14)) for k in range(15)]
    h.plate(head, 1.1, front - 0.02, shade(TEAL_DARK, 1.0), "grain")
    h.arch((0.0, spring + 0.04), px - 0.2, px + 0.03, 1.1, front + 0.05, LIMESTONE, "plaster", sides=9, blocks=0.03)
    h.arch((0.0, spring + 0.04), px - 0.19, px + 0.0, 1.1, front + 0.02, shade(LIMESTONE, 0.75), "plaster", sides=9)
    sy = spring + 0.3
    h.arch((0.0, sy), 0.22, 0.29, front - 0.03, front + 0.05, BRASS, "metal", sides=18, start=0.0, end=2 * math.pi)
    glows += [("drop", drop(0.0, sy, front + 0.012, 0.225, side), 0.0, tint) for side, tint in ((-1, ORANGE), (1, BLUE))]
    h.lamp(0.0, sy, front + 0.3, 0.5)
    h.hall(0.0, HALF, WALL, HALL, 2.12, DOOR_THICK)
    for x in (-px + 0.12, px - 0.12):
        lantern(h, x, 1.86, front + 0.02, 0.95)
    h.span((-0.86, 0.86), (0.0, 0.05), (front + 0.003, front + 0.36), "e2d6bf", "plaster", bevel=0.016, drop="bn")
    # ---- round windows about it, none like its neighbour
    for degrees, y, r, kind in ((-86, 1.5, 0.3, "works"), (88, 1.5, 0.3, "books"), (138, 1.55, 0.25, "hall"), (-142, 1.55, 0.25, "plant")):
        porthole(h, degrees, y, r, kind)
    # ---- behind: a riveted boiler with a gauge and a tall flue, a ladder up to the dome
    with h.turned(180.0):
        bz = R - 0.02
        h.lathe((0.0, 0.16, bz), [(0.3, 0.0), (0.34, 0.06), (0.34, 0.98), (0.27, 1.16), (0.12, 1.26), (0.0, 1.27)], COPPER, "metal", sides=14, soft=40)
        h.lathe((0.0, 0.0, bz), [(0.38, 0.0), (0.38, 0.17)], IRON, "metal", sides=14)
        for u in (0.32, 0.74, 1.06):
            h.lathe((0.0, u, bz), [(0.345, 0.0), (0.36, 0.01), (0.36, 0.045), (0.345, 0.055)], BRASS, "metal", sides=14)
        tube(h, [(0.0, 1.36, bz + 0.0), (0.0, 1.75, bz + 0.06), (0.0, 3.85, bz + 0.14)], 0.085, IRON, sides=8)
        for u in (2.1, 3.1):
            h.lathe((0.0, u, bz + 0.09), [(0.105, 0.0), (0.105, 0.05)], BRASS, "metal", sides=8)
        h.lathe((0.0, 3.92, bz + 0.14), [(0.17, 0.0), (0.0, 0.14)], IRON, "metal", sides=8, soft=20)
        h.lathe((0.0, 3.8, bz + 0.14), [(0.13, 0.0), (0.13, 0.05)], IRON, "metal", sides=8, soft=20)
        h.lathe((0.0, 0.92, bz + 0.33), [(0.1, 0.0), (0.1, 0.04), (0.08, 0.05), (0.0, 0.05)], "f6efdc", "plain", sides=12, axis="south")
        h.arch((0.0, 0.92), 0.085, 0.115, bz + 0.33, bz + 0.4, BRASS, "metal", sides=12, start=0.0, end=2 * math.pi)
        h.rod((0.0, 0.92, bz + 0.388), (0.05, 0.97, bz + 0.388), 0.008, "c8322b", "plain", sides=3)
        h.span((-0.13, 0.13), (0.4, 0.62), (bz + 0.3, bz + 0.365), IRON, "metal", bevel=0.014, drop="n")
    with h.turned(-112.0):
        z = R + 0.09
        for x in (-0.17, 0.17):
            h.rod((x, 0.0, z + 0.03), (x, 3.3, z + 0.03), 0.022, IRON, "metal", sides=5)
        for k in range(11):
            h.rod((-0.17, 0.28 + 0.27 * k, z + 0.03), (0.17, 0.28 + 0.27 * k, z + 0.03), 0.014, IRON, "metal", sides=4)
    # ---- by the door: a crate of cogs, a pot of flowers; ivy and a green foot all round
    with h.turned(-27.0):
        pot(h, -0.03, R + 0.2, 0.0, 0.78, TERRACOTTA, "geranium")
    with h.turned(27.0):
        z = R + 0.02
        for k in range(3):
            h.span((-0.17, 0.17), (0.09 * k + 0.004, 0.09 * k + 0.086), (z, z + 0.24), shade(WOOD, 1.0 + 0.06 * (k % 2)), "grain", drop="nb")
        for x, u, r, tilt in ((-0.07, 0.33, 0.1, 20), (0.08, 0.31, 0.075, -30)):
            with h.moved(x, u, z + 0.14), h.tilted(tilt, (0, 0, 0)):
                h.lathe((0.0, 0.0, 0.0), [(r, -0.02), (r, 0.02), (r * 0.4, 0.02), (r * 0.4, 0.035), (0.0, 0.035)], BRASS, "metal", sides=9, axis="south", soft=20)
                for k in range(7):
                    q = math.tau * k / 7
                    h.rod((r * 0.9 * math.cos(q), r * 0.9 * math.sin(q), 0.0), (r * 1.25 * math.cos(q), r * 1.25 * math.sin(q), 0.0), 0.018, BRASS, "metal", square=True)
    for degrees, y_top, size in ((-160, 2.3, 0.5), (116, 1.9, 0.5), (160, 1.3, 0.46)):
        with h.turned(degrees):
            h.vine([(0.0, 0.1, R + 0.05), (0.08, 0.7, R + 0.02), (-0.05, y_top * 0.7, R + 0.02), (0.1, y_top, R + 0.02)], ("ivy", "ivy", "bush2"), (size, 0.24), spread=0.15, out=0.03, gap=0.13, lift=0.015)
    for k in range(34):
        a = 360.0 * (k + 0.5) / 34
        if abs((a + 180) % 360 - 180) < 32:
            continue
        with h.turned(a + h.rng.uniform(-2, 2)):
            if k % 5 == 2:
                h.bush((0.0, -0.03, R + 0.15), h.rng.uniform(0.17, 0.22), h.rng.choice(("hydrangea", "bush", "daisy", "bush2")), cards=4, half="n")
            else:
                h.tufts((-0.08, 0.08), R + 0.17, along="x", way=1, kinds=("tuft", "hosta", "sprig", "lavender"), gap=0.3, size=(0.2, 0.32))
    # ---- the door: teal boards on brass straps, a round window
    h.part = DOOR
    w, t = 2 * HALF, DOOR_THICK
    with h.moved(-HALF, 0.0, WALL - DOOR_THICK):
        h.span((0, w), (0, DOOR_TALL), (0, t), TEAL_DARK, "trim", along=at(0, 1, 0))
        for k in range(5):
            h.span((w * k / 5 + 0.005, w * (k + 1) / 5 - 0.005), (0.0, DOOR_TALL), (t, t + 0.016), shade(TEAL, h.rng.uniform(0.84, 0.98)), "grain", bevel=0.006, drop="nb", along=at(0, 1, 0))
        for u in (0.3, 1.0):
            h.span((0.02, w - 0.14), (u, u + 0.085), (t + 0.016, t + 0.03), BRASS, "metal", bevel=0.006, drop="n")
            for a in (0.1, 0.4, 0.7):
                h.lathe((a, u + 0.0425, t + 0.03), [(0.018, 0.0), (0.0, 0.014)], shade(BRASS, 0.8), "metal", sides=5, axis="south")
        with h.moved(w / 2, 0.0, 0.0):
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(at(0.25 * math.cos(math.tau * k / 16), 1.55 + 0.25 * math.sin(math.tau * k / 16), t + 0.022)) for k in range(16)])
            bm.normal_update()
            bmesh.ops.triangulate(bm, faces=list(bm.faces))
            h.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv("works", 0.5 + l.vert.co.x / 0.25 * 0.4, 0.45 - (l.vert.co.z - 1.55) / 0.25 * 0.4))
            h.arch((0.0, 1.55), 0.225, 0.31, t + 0.016, t + 0.05, BRASS, "metal", sides=16, start=0.0, end=2 * math.pi)
            for k in range(8):
                q = math.tau * (k + 0.5) / 8
                h.lathe((0.268 * math.cos(q), 1.55 + 0.268 * math.sin(q), t + 0.05), [(0.014, 0.0), (0.0, 0.012)], shade(BRASS, 0.8), "metal", sides=4, axis="south")
        h.lathe((w - 0.09, 1.04, t + 0.02), [(0.014, 0), (0.014, 0.035), (0.042, 0.05), (0.042, 0.07), (0.0, 0.085)], BRASS, "metal", sides=8, axis="south")
        h.span((0.02, w - 0.02), (0.02, 0.16), (t + 0.016, t + 0.022), BRASS, "metal", drop="n")
    h.part = 0
    return h, glows, ball


def shining(glows: list, ball: float) -> list:
    """What shines by day too, one mesh: the coloured glass and the ball on the mast."""
    p = Part("Ball")
    for kind, where, size, tint in glows:
        colour = C("#" + tint)
        if kind == "ball":
            low, high = where[1] - size, where[1] + size                 # lit glass: deep at its foot, pale at its head
            p.ball(size, at(*where), lambda v, c=colour, low=low, high=high: tuple(x * (0.72 + 0.28 * (v.z - low) / (high - low)) + (1 - x) * 0.55 * max((v.z - low) / (high - low) - 0.45, 0) ** 1.4 for x in c), "GlowCore", segs=14)
        elif kind == "pipe":
            bm = bmesh.new()
            pipe_into(bm, where, size, 7, 4)
            p.add(bm, colour, "GlowCore")
        else:
            bm = bmesh.new()
            for (a0, b0), (a1, b1) in zip(where, where[1:]):
                pts = [v for v, w in zip((a0, a1, b1, b0), (a1, b1, b0, a0)) if (v - w).length > 1e-5]
                if len(pts) > 2:
                    bm.faces.new([bm.verts.new(v) for v in pts])
            bm.normal_update()
            bmesh.ops.reverse_faces(bm, faces=[f for f in bm.faces if f.normal.y > 0])
            me = bpy.data.meshes.new("part")
            bm.to_mesh(me)
            bm.free()
            layer = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
            for loop in me.loops:
                layer.data[loop.index].color = (*colour, 1.0)
            me.materials.append(material("GlowCore"))
            ob = bpy.data.objects.new("part", me)
            bpy.context.collection.objects.link(ob)
            p.obs.append(ob)
    p.ball(0.27, at(0.0, ball, 0.0), WHITE_GLOW, "GlowCore", segs=18)
    return [p.done()]


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    a = ap.parse_args(argv)
    fresh()
    h, glows, ball = tower()
    lo, hi = h.bounds()
    print("HOUSE-BOUNDS lab-house x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    extras = shining(glows, ball)
    total = h.export(a.out, "lab-house", (-HALF, 0.0, WALL - DOOR_THICK), samples=8 if a.quick else 64, size=512 if a.quick else 1024, extras=extras)
    total += sum(len(p.vertices) - 2 for ob in extras for p in ob.data.polygons)
    print("LAB-HOUSE tris=%d" % total)
    if not BUDGET[0] <= total <= BUDGET[1]:
        raise SystemExit("build_lab_house: %d triangles, outside %s" % (total, BUDGET))


if __name__ == "__main__":
    main()
