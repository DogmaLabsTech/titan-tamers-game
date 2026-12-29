"""Builds two of Hearthfield's landmarks out of house_kit's painted parts: the depot (ticket office, platform and
canopy) and the clock tower, as assets/story/places/hearth/<name>.glb with their baked soft shade and lamplight.

Run from the repo root (headless Blender, or bpy as a package):
  python3 scripts/story/blender/build_hearth_station.py --out assets/story/places/hearth [--only depot] [--quick]

Where they stand and what they block is HearthTown's (scripts/story/hearth_town.gd): each model's origin is its middle on the
ground, its front to the south. The clock tower's hands are meshes of their own, "HourHand0".."MinuteHand3", their origins on their
faces' middles; at rest they point at twelve (scripts/story/clock_hands.gd turns them).
"""

import argparse
import math
import os
import sys

import bpy  # noqa: F401  (first: as a package it brings bmesh)
import bmesh
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from house_kit import BANDS, GLOW, SIZE, TEXEL, House, WHITE, at, fresh, pane_uv, shade  # noqa: E402
from build_hearth_houses import (BRASS, BRICK, BUTTER, GOLD, IRON, LIMESTONE, MARKET, RED, SLATE, TERRACOTTA, VERDIGRIS, WOOD, WOOD_DARK, crate, downpipe, lantern,  # noqa: E402
                                  lantern_on, pot, quoins, seams)

PLATFORM_TOP = 0.3          # HearthTown.PLATFORM_TOP
CLOCK_Y = 5.8
NAVY = "233a6b"
IVORY = "fffbea"
BUDGET = {"depot": (3000, 12000), "clock-tower": (3000, 11000)}


def roof_face(h: House, eave: tuple, ridge: tuple, code: str, paint: str = "shingle") -> None:
    """One flat side of a hipped roof: `eave` (left, right) and `ridge` (left, right) as Godot points seen from outside (the two ridge
    points may be one), its rows level."""
    top, tall = BANDS[paint]
    row = tall / TEXEL
    el, er, rl, rr = (Vector(p) for p in (*eave, *ridge))
    foot = (el + er) / 2
    long = ((rl + rr) / 2 - foot).length
    along = (er - el).normalized()
    slide = h.rng.random()
    d, k = 0.0, 0
    while d < long - 1e-4:
        e = min(d + row, long)
        quad = [el.lerp(rl, d / long), er.lerp(rr, d / long), er.lerp(rr, e / long), el.lerp(rl, e / long)]
        spots = [(p.dot(along) * TEXEL / SIZE + slide + 0.37 * k, 1.0 - (top + (1.0 - t) * tall) / SIZE) for p, t in zip(quad, (0.0, 0.0, (e - d) / row, (e - d) / row))]
        keep = [i for i in range(4) if (quad[i] - quad[i - 1]).length > 1e-4]
        bm = bmesh.new()
        verts = [bm.verts.new(at(*quad[i])) for i in keep]
        where = {v: spots[i] for v, i in zip(verts, keep)}
        f = bm.faces.new(verts)
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        h.add(bm, code, paint, uv=lambda _f, loop, where=where: where[loop.vert])
        d, k = e, k + 1


def hipped(h: House, x: tuple, z: tuple, up: float, rise: tuple, ridge: float, code: str, trim: str, flare: float = 0.42) -> None:
    """A hipped roof with kicked eaves over the walls x by z whose eaves stand `flare` out at `up`; `rise`: how high the kick and then the
    main slope climb; `ridge`: half the ridge's length."""
    mx, mz = (x[0] + x[1]) / 2, (z[0] + z[1]) / 2
    o = (x[0] - flare, x[1] + flare, z[0] - flare, z[1] + flare)
    i = (x[0] + 0.12, x[1] - 0.12, z[0] + 0.12, z[1] - 0.12)
    y0, y1, y2 = up, up + rise[0], up + rise[0] + rise[1]
    ring = lambda b, y: [(b[0], y, b[3]), (b[1], y, b[3]), (b[1], y, b[2]), (b[0], y, b[2])]  # noqa: E731  (from the south-west, seen from above)
    low, middle = ring(o, y0), ring(i, y1)
    tips = [(mx - ridge, y2, mz), (mx + ridge, y2, mz)]
    heads = [(tips[0], tips[1]), (tips[1], tips[1]), (tips[1], tips[0]), (tips[0], tips[0])]
    for k in range(4):
        j = (k + 1) % 4
        roof_face(h, (low[k], low[j]), (middle[k], middle[j]), code)
        roof_face(h, (middle[k], middle[j]), heads[k], code)
        for a, b, g in ((low[k], middle[k], 0.05), (middle[k], heads[k][0], 0.055)):      # the hips' tiles
            h.rod((a[0], a[1] + 0.02, a[2]), (b[0], b[1] + 0.02, b[2]), g, shade(code, 0.88), "grain", sides=6)
    h.span((mx - ridge - 0.04, mx + ridge + 0.04), (y2 - 0.03, y2 + 0.07), (mz - 0.075, mz + 0.075), shade(code, 0.85), "grain", bevel=0.03, drop="b")
    for way in (-1, 1):
        h.lathe((mx + way * ridge, y2 + 0.04, mz), [(0.07, 0.0), (0.07, 0.06), (0.03, 0.09), (0.065, 0.16), (0.035, 0.22), (0.0, 0.34)], trim, "metal", sides=7)
    h.span((o[0], o[1]), (y0 - 0.12, y0 - 0.09), (o[2], o[3]), "e9dcc0", "grain", drop="tnsew", along=at(0, 0, 1))
    for xs, zs in (((o[0] - 0.02, o[1] + 0.02), (o[3] - 0.05, o[3] + 0.02)), ((o[0] - 0.02, o[1] + 0.02), (o[2] - 0.02, o[2] + 0.05)), ((o[0] - 0.02, o[0] + 0.05), (o[2] + 0.05, o[3] - 0.05)), ((o[1] - 0.05, o[1] + 0.02), (o[2] + 0.05, o[3] - 0.05))):
        h.span(xs, (y0 - 0.14, y0 + 0.012), zs, trim, "trim", bevel=0.014)


def eave_bracket(h: House, a: float, place: float, facing: str, y: float, code: str, out: float = 0.38) -> None:
    """A sawn bracket under a deep eave, on the wall that faces `facing`."""
    with h._placed(a, place, facing):
        h.plate([(0.0, y), (0.0, y - 0.52), (0.05, y - 0.5), (0.1, y - 0.32), (0.24, y - 0.14), (out, y - 0.08), (out, y)], -0.035, 0.035, code, facing="east", back=True)
        h.span((-0.05, 0.05), (y - 0.6, y), (0.0, 0.05), code, bevel=0.01, drop="nt")


def lit(_f, _l) -> tuple:
    return pane_uv("hall", 0.5, 0.34)


def depot() -> tuple:
    """The railroad depot: a red-brick ticket office under a deep hipped slate roof, a planked platform, and a long green canopy on iron
    posts. The rails are to its south, the town to its north."""
    h = House("Depot", seed=21)
    px0, px1, pz0, pz1, top = -4.5, 4.5, -1.25, 1.25, PLATFORM_TOP
    # ---- the platform: block sides, a stone edge, old planks, the yellow line along the rail side
    for facing, place, run in (("south", pz1, (px0, px1)), ("north", pz0, (px0, px1)), ("east", px1, (pz0, pz1)), ("west", px0, (pz0, pz1))):
        flat = facing in ("south", "north")
        h.wall(run if flat else (place, 0), (0.0, top - 0.06), (place, 0) if flat else run, "fff6e6", "block", facing=facing, origin=-0.25)
    for xs, zs in (((px0 - 0.04, px1 + 0.04), (pz1 - 0.24, pz1 + 0.04)), ((px0 - 0.04, px1 + 0.04), (pz0 - 0.04, pz0 + 0.12)), ((px0 - 0.04, px0 + 0.12), (pz0 + 0.12, pz1 - 0.24)), ((px1 - 0.12, px1 + 0.04), (pz0 + 0.12, pz1 - 0.24))):
        h.span(xs, (top - 0.08, top), zs, LIMESTONE, "plaster", bevel=0.016, drop="b")
    n = 30
    for k in range(n):
        a = px0 + 0.12 + k * (px1 - px0 - 0.24) / n
        b = a + (px1 - px0 - 0.24) / n
        if a > -3.4 and b < 0.4:                                         # under the office
            continue
        h.span((a + 0.005, b - 0.005), (top - 0.05, top - 0.004), (pz0 + 0.12, pz1 - 0.24), shade("b08c66", h.rng.uniform(0.84, 1.08)), "grain", drop="nsb", along=at(0, 0, 1))
    h.span((px0, px1), (top, top + 0.004), (pz1 - 0.17, pz1 - 0.07), "f2c83a", "plaster", drop="nsewb")
    # ---- the ticket office: brick on a stone foot, quoins, a green band under the eaves
    ox0, ox1, oz0, oz1, wall = -3.5, 0.5, -1.15, 1.15, 2.98
    foot = top + 0.3
    south = [(-2.86, 0.7, 1.02, 2.2, "plant"), (-0.12, 0.6, 1.02, 2.2, "books")]
    ticket = (-1.5, 0.92, 1.08, 2.0)
    north = [(-2.86, 0.7, 1.02, 2.2, "lamp"), (-0.14, 0.7, 1.02, 2.2, "cat")]
    door = (-1.5, 0.92, 2.3)

    def holes(windows: list) -> list:
        return [(a - w / 2, a + w / 2, u0, u1) for a, w, u0, u1, _k in windows]
    h.wall((ox0, ox1), (top, wall), (oz1, 0), BRICK, "brick", holes(south) + [(ticket[0] - ticket[1] / 2, ticket[0] + ticket[1] / 2, ticket[2], ticket[3])])
    h.wall((ox0, ox1), (top, wall), (oz0, 0), BRICK, "brick", [*holes(north), (door[0] - door[1] / 2, door[0] + door[1] / 2, top, door[2])], facing="north")
    h.wall((ox1, 0), (top, wall), (oz0, oz1), BRICK, "brick", [(-0.38, 0.38, 1.02, 2.2)], facing="east")
    h.wall((ox0, 0), (top, wall), (oz0, oz1), BRICK, "brick", [(-0.38, 0.38, 1.02, 2.2)], facing="west")
    for xs, zs in (((ox0 - 0.045, ox1 + 0.045), (oz1 - 0.02, oz1 + 0.05)), ((ox0 - 0.045, door[0] - 0.56), (oz0 - 0.05, oz0 + 0.02)), ((door[0] + 0.56, ox1 + 0.045), (oz0 - 0.05, oz0 + 0.02)), ((ox0 - 0.05, ox0 + 0.02), (oz0, oz1)), ((ox1 - 0.02, ox1 + 0.05), (oz0, oz1))):
        h.span(xs, (top, foot), zs, "fff6e6", "block", drop="b")
        h.span((xs[0] - 0.015, xs[1] + 0.015), (foot - 0.02, foot + 0.05), (zs[0] - 0.015, zs[1] + 0.015), LIMESTONE, "plaster", bevel=0.012, drop="b")
    for sx in (ox0, ox1):
        for sz in (oz0, oz1):
            quoins(h, sx, sz, (foot + 0.05, wall - 0.2), (-1 if sx > -1 else 1, -1 if sz > 0 else 1), LIMESTONE, 0.32, bevel=0.0)
    for xs, zs in (((ox0 - 0.05, ox1 + 0.05), (oz1, oz1 + 0.055)), ((ox0 - 0.05, ox1 + 0.05), (oz0 - 0.055, oz0)), ((ox0 - 0.055, ox0), (oz0, oz1)), ((ox1, ox1 + 0.055), (oz0, oz1))):
        h.span(xs, (wall - 0.2, wall + 0.06), zs, MARKET, "trim", bevel=0.012, drop="tb")
    for facing, place, wins in (("south", oz1, south), ("north", oz0, north), ("east", ox1, [(0.0, 0.76, 1.02, 2.2, "hall")]), ("west", ox0, [(0.0, 0.76, 1.02, 2.2, "plant")])):
        for a, w, u0, u1, kind in wins:
            h.window(a, place, w, (u0, u1), kind, facing=facing, frame=shade(MARKET, 1.15), sash=WHITE, casing=0.06, sill=False, box="geranium" if facing == "north" else "")
            with h._placed(a, place, facing):
                h.span((-w / 2 - 0.14, w / 2 + 0.14), (u1 + 0.06, u1 + 0.24), (0.0, 0.05), LIMESTONE, "plaster", bevel=0.012, drop="n")
                h.span((-w / 2 - 0.12, w / 2 + 0.12), (u0 - 0.09, u0), (-0.05, 0.09), LIMESTONE, "plaster", bevel=0.012, drop="n")
    # The ticket window: bars, a wooden shelf with a bell, its sign, the timetable beside it.
    tx, tw, u0, u1 = ticket
    with h._placed(tx, oz1, "south"):
        h._pane((-tw / 2, tw / 2), (u0, u1), -0.08, "hall")
        for k in range(8):
            bx = -tw / 2 + 0.07 + k * (tw - 0.14) / 7
            h.rod((bx, u0, -0.02), (bx, u1, -0.02), 0.012, BRASS, "metal", sides=5)
        for sx in (-1, 1):
            h.span(tuple(sorted((sx * tw / 2, sx * (tw / 2 + 0.07)))), (u0 - 0.02, u1), (-0.08, 0.05), shade(MARKET, 1.15), bevel=0.01, drop="n")
        h.span((-tw / 2 - 0.09, tw / 2 + 0.09), (u1, u1 + 0.09), (-0.08, 0.06), shade(MARKET, 1.15), bevel=0.012, drop="n")
        h.span((-tw / 2 - 0.12, tw / 2 + 0.12), (u0 - 0.075, u0), (-0.05, 0.26), WOOD, "grain", bevel=0.012)
        for sx in (-0.4, 0.4):
            h.plate([(0.0, u0 - 0.075), (0.0, u0 - 0.27), (0.05, u0 - 0.24), (0.2, u0 - 0.075)], sx - 0.02, sx + 0.02, WOOD_DARK, "grain", facing="east", back=True)
        h.lathe((0.34, u0, 0.14), [(0.065, 0.0), (0.055, 0.03), (0.03, 0.055), (0.012, 0.06), (0.012, 0.08), (0.0, 0.085)], BRASS, "metal", sides=9)
    h.sign("Tickets", (tx, u1 + 0.24, oz1), 0.86, 0.25, MARKET, GOLD, "f3e6c8", deep=0.05)
    h.sign("Trains soon!", (-0.72, 1.62, oz1), 0.42, 0.5, "1f2a33", WHITE, WOOD, deep=0.03, size=0.11)
    for k in range(3):
        h.span((-0.86, -0.58 - 0.05 * (k % 2)), (1.47 - 0.05 * k, 1.485 - 0.05 * k), (oz1 + 0.034, oz1 + 0.037), "dfe6e4", "plain", drop="n")
    # The door to the town: green, glazed, under a sign of its own.
    dx, dw, dt = door
    with h._placed(dx, oz0, "north"):
        half = dw / 2
        h.span((-half, half), (top, dt - 0.32), (-0.07, -0.02), MARKET, "trim", drop="n", along=at(0, 1, 0))
        h._pane((-half + 0.13, half - 0.13), (1.2, dt - 0.42), -0.016, "cafe")
        for a, b in ((-half, -half + 0.13), (half - 0.13, half)):
            h.span((a, b), (top, dt - 0.32), (-0.02, 0.0), shade(MARKET, 1.2), drop="n")
        for a, b in ((top, top + 0.2), (1.06, 1.2), (dt - 0.44, dt - 0.32)):
            h.span((-half + 0.13, half - 0.13), (a, b), (-0.02, 0.0), shade(MARKET, 1.2), drop="new")
        h.span((-half + 0.18, half - 0.18), (top + 0.25, 1.01), (-0.02, -0.006), shade(MARKET, 1.05), bevel=0.012, drop="n")
        h._pane((-half, half), (dt - 0.28, dt), -0.05, "hall")
        h.span((-half, half), (dt - 0.33, dt - 0.27), (-0.07, 0.03), shade(MARKET, 1.2), drop="n")
        h.ball((half - 0.07, 1.12, 0.03), 0.032, BRASS, "metal", sides=6)
        for sx in (-1, 1):
            h.span(tuple(sorted((sx * half, sx * (half + 0.1)))), (top, dt), (-0.07, 0.06), LIMESTONE, "plaster", bevel=0.014, drop="nb")
        h.span((-half - 0.16, half + 0.16), (dt, dt + 0.17), (-0.02, 0.08), LIMESTONE, "plaster", bevel=0.014, drop="n")
        h.sign("Depot", (0.0, dt + 0.31, 0.0), 0.86, 0.24, MARKET, GOLD, "f3e6c8", deep=0.05)
    for a in (dx - 0.72, dx + 0.72):
        lantern_on(h, a, 1.86, oz0, "north", 0.9)
    h.span((dx - 0.6, dx + 0.6), (0.0, 0.15), (pz0 - 0.32, pz0 - 0.03), LIMESTONE, "block", bevel=0.016, drop="bs", ends="plaster")
    # ---- the roof: hipped, kicked out, a gable each way with the town's name, a chimney
    hipped(h, (ox0, ox1), (oz0, oz1), wall + 0.06, (0.24, 1.0), 0.95, SLATE, shade(MARKET, 1.1), flare=0.5)
    for a in (ox0 + 0.12, tx - 1.02, tx + 1.02, ox1 - 0.12):
        for facing, place in (("south", oz1), ("north", oz0)):
            eave_bracket(h, a, place, facing, wall - 0.03, shade(MARKET, 1.2))
    for facing, place, a in (("east", ox1, -0.72), ("east", ox1, 0.72), ("west", ox0, -0.72), ("west", ox0, 0.72)):
        eave_bracket(h, a, place, facing, wall - 0.03, shade(MARKET, 1.2))
    gy, apex, gh = wall + 0.1, 4.12, 0.98                               # the cross gables: their foot, peak and half width
    for way in (1, -1):
        zg = way * (oz1 + 0.2)
        line = [(0.0, apex + 0.06), (0.62, gy + 0.44), (0.9, gy + 0.2), (1.16, gy + 0.05)]
        run = (0.15, zg + 0.24) if way > 0 else (zg - 0.24, -0.15)
        for side in (1, -1):
            h.slope(run, [(tx + side * o, u) for o, u in line], shade(SLATE, 1.05), "shingle", 0.09, along="z", under="e9dcc0", steps=1, lip=False)
        with h._placed(tx, zg, "south" if way > 0 else "north"):
            h.fascia(line, 0.1, 0.2, 0.27, WHITE, low=0.07)
        h.ridge((min(run) - (0.03 if way < 0 else 0), max(run) + (0.03 if way > 0 else 0)), tx, apex + 0.17, shade(SLATE, 0.9), along="z", wide=0.12, drop=0.09)
        h.wall((tx - gh, tx + gh), (gy - 0.1, gy + 0.02), (zg, 0), shade(MARKET, 1.15), "trim", facing="south" if way > 0 else "north")
        h.wall((tx - gh, tx + gh), (gy + 0.02, gy + 0.021), (zg, 0), "f4e4c4", "scale", facing="south" if way > 0 else "north", gable=apex + 0.02)
        with h._placed(tx, zg, "south" if way > 0 else "north"):
            h.sign("Hearthfield", (0.0, gy + 0.2, 0.0), 1.36, 0.3, MARKET, GOLD, "f3e6c8", deep=0.05, size=0.25)
            h.arch((0.0, gy + 0.6), 0.13, 0.19, 0.0, 0.05, WHITE, sides=12, start=0.0, end=2 * math.pi)
            h.lathe((0.0, gy + 0.6, 0.012), [(0.135, 0.0), (0.0, 0.002)], "ffffff", slot=GLOW, sides=12, axis="south", uv=lit)
        h.lathe((tx, apex + 0.13, zg + way * 0.22), [(0.05, 0.0), (0.05, 0.07), (0.025, 0.1), (0.06, 0.17), (0.04, 0.22), (0.0, 0.34)], WHITE, sides=7)
    cx, cz = -0.35, 0.1
    h.span((cx - 0.24, cx + 0.24), (3.5, 4.72), (cz - 0.22, cz + 0.22), BRICK, "brick", drop="tb")
    for g, y, tall, code, paint in ((0.045, 4.5, 0.08, BRICK, "brick"), (0.08, 4.58, 0.12, BRICK, "brick"), (0.05, 4.7, 0.06, LIMESTONE, "plaster")):
        h.span((cx - 0.24 - g, cx + 0.24 + g), (y, y + tall), (cz - 0.22 - g, cz + 0.22 + g), code, paint, bevel=0.012)
    h.lathe((cx, 4.76, cz), [(0.1, 0), (0.08, 0.2), (0.11, 0.22), (0.11, 0.28), (0.06, 0.28)], TERRACOTTA, "plaster", sides=8, soft=35)
    # ---- the canopy either side of the office: seamed green metal on fluted iron posts, a cut wooden valance
    cy, zb, zf, posts = 2.98, pz0 - 0.1, pz1 + 0.28, pz1 - 0.45
    for x0, x1 in ((px0 - 0.12, ox0 - 0.06), (ox1 + 0.06, px1 + 0.12)):
        line = [(zb, cy + 0.3), (0.2, cy + 0.13), (zf, cy - 0.02)]
        h.slope((x0, x1), line, shade(MARKET, 1.22), "metal", 0.05, along="x", under="efe6d0", lip=False, steps=2)
        seams(h, (x0 + 0.03, x1 - 0.03), max(round((x1 - x0) / 0.4), 2), line, 0.05, shade(MARKET, 1.0), high=0.03)
        for z, y in ((zf, cy - 0.02), (zb, cy + 0.3)):
            h.span((x0 - 0.02, x1 + 0.02), (y - 0.07, y + 0.07), (z - 0.03, z + 0.03), shade(MARKET, 1.05), bevel=0.01)
        n = round((x1 - x0) / 0.27)
        for z, y in ((zf + 0.012, cy - 0.08), (zb - 0.012, cy + 0.24)):
            for k in range(n):
                a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                h.plate([(a + 0.006, y), (a + 0.006, y - 0.12), ((a + b) / 2, y - 0.24), (b - 0.006, y - 0.12), (b - 0.006, y)], z - 0.01, z + 0.01, WHITE if k % 2 else "f1dfae", back=True)
        h.span((x0, x1), (cy + 0.0, cy + 0.09), (posts - 0.05, posts + 0.05), shade(MARKET, 1.05), drop="t")
        for x in (x0 + 0.02, x1 - 0.02):
            h.rod((x, cy + 0.26, zb + 0.05), (x, cy - 0.04, zf - 0.05), 0.045, shade(MARKET, 1.05), "trim", square=True, wide=0.03)
    for x in (px0 + 0.15, 1.45, 2.95, px1 - 0.15):
        h.span((x - 0.13, x + 0.13), (top, top + 0.09), (posts - 0.13, posts + 0.13), IRON, "metal", bevel=0.014, drop="b")
        h.lathe((x, top + 0.09, posts), [(0.1, 0.0), (0.1, 0.3), (0.075, 0.36), (0.06, 0.4), (0.052, 1.9), (0.08, 1.95), (0.055, 2.0), (0.055, 2.3), (0.1, 2.42), (0.1, 2.6)], shade(MARKET, 1.1), "metal", sides=9, soft=40)
        for dx, dz in ((0.42, 0.0), (-0.42, 0.0), (0.0, 0.42), (0.0, -0.42)):  # curled iron in the corners
            if abs(x + dx) > px1:
                continue
            pts = [(x + dx * (1 - math.cos(math.pi / 2 * k / 3)) + dx * 0.1, cy - 0.44 + 0.42 * math.sin(math.pi / 2 * k / 3), posts + dz * (1 - math.cos(math.pi / 2 * k / 3)) + dz * 0.1) for k in range(4)]
            for p, q in zip(pts, pts[1:]):
                h.rod(p, q, 0.018, shade(MARKET, 1.1), "metal", sides=4)
    # The station clock under it, lit at night, and two hanging lamps.
    ckx, cky = 2.2, cy - 0.5
    h.rod((ckx, cy + 0.02, posts), (ckx, cky + 0.27, posts), 0.018, IRON, "metal", sides=5)
    for turn, facing in ((0.0, "south"), (180.0, "north")):
        with h.turned(turn, ckx, posts):
            h.lathe((ckx, cky, posts), [(0.3, 0.0), (0.3, 0.05), (0.27, 0.08), (0.235, 0.08)], shade(MARKET, 1.15), "metal", sides=16, axis="south")
            h.lathe((ckx, cky, posts + 0.081), [(0.24, 0.0), (0.0, 0.001)], "ffffff", slot=GLOW, sides=16, axis="south", uv=lambda _f, _l: pane_uv("cat", 0.42, 0.21))
            for k in range(12):
                q = math.pi * k / 6
                g = 0.011 if k % 3 else 0.019
                h.span((ckx + 0.19 * math.sin(q) - g, ckx + 0.19 * math.sin(q) + g), (cky + 0.19 * math.cos(q) - g, cky + 0.19 * math.cos(q) + g), (posts + 0.084, posts + 0.09), NAVY, "plain", drop="newtb")
            h.span((ckx - 0.012, ckx + 0.012), (cky - 0.03, cky + 0.17), (posts + 0.09, posts + 0.096), NAVY, "plain", drop="n")
            h.span((ckx - 0.02, ckx + 0.11), (cky - 0.014, cky + 0.014), (posts + 0.09, posts + 0.096), NAVY, "plain", drop="n")
    for x in (1.0, 3.7):
        h.rod((x, cy + 0.16, 0.0), (x, cy - 0.28, 0.0), 0.01, IRON, "metal", sides=4)
        h.lathe((x, cy - 0.42, 0.0), [(0.19, 0.0), (0.15, 0.05), (0.05, 0.12), (0.0, 0.15)], shade(MARKET, 1.25), "metal", sides=9)
        h.lathe((x, cy - 0.47, 0.0), [(0.0, 0.0), (0.075, 0.03), (0.075, 0.07)], "ffffff", slot=GLOW, sides=7, uv=lit)
        h.lamp(x, cy - 0.52, 0.0, 1.2)
    lantern(h, tx - 0.78, 1.8, oz1, 0.9)
    # ---- what stands about: the luggage scale, mail sacks, trunks; flowers along the town side
    sx = 0.98
    h.span((sx - 0.24, sx + 0.24), (top, top + 0.08), (-0.62, -0.14), IRON, "metal", bevel=0.016, drop="b")
    h.span((sx - 0.2, sx + 0.2), (top + 0.08, top + 0.1), (-0.58, -0.18), "8f979b", "metal", drop="b")
    h.span((sx - 0.035, sx + 0.035), (top + 0.08, top + 1.02), (-0.66, -0.6), IRON, "metal", bevel=0.01, drop="b")
    h.lathe((sx, top + 1.14, -0.68), [(0.15, 0.0), (0.15, 0.06), (0.125, 0.08), (0.0, 0.08)], BRASS, "metal", sides=12, axis="south")
    h.lathe((sx, top + 1.14, -0.598), [(0.115, 0.0), (0.0, 0.002)], IVORY, "plain", sides=12, axis="south")
    h.rod((sx, top + 1.14, -0.59), (sx + 0.06, top + 1.2, -0.59), 0.008, RED, "plain", sides=3)
    for x, z, r, code in ((1.62, -0.72, 0.24, "d9c49a"), (1.98, -0.66, 0.2, "cdb588")):
        h.lathe((x, top, z), [(r * 0.8, 0.0), (r, r * 0.45), (r * 0.92, r * 1.2), (r * 0.5, r * 1.75), (r * 0.28, r * 1.9), (r * 0.42, r * 2.15), (0.0, r * 2.1)], code, "plaster", sides=8, soft=75)
        h.lathe((x, top + r * 1.86, z), [(r * 0.31, 0.0), (r * 0.31, 0.03)], "6b4a2f", "plain", sides=8)
    for (x0, x1), (z0, z1), y, tall, code in (((2.5, 3.2), (-0.95, -0.5), top, 0.4, "7d4f33"), ((2.6, 3.08), (-0.9, -0.55), top + 0.4, 0.26, "2f6b4f")):
        h.span((x0, x1), (y, y + tall), (z0, z1), code, "grain", bevel=0.025, drop="b")
        for x in (x0 + 0.12, x1 - 0.12):
            h.span((x - 0.02, x + 0.02), (y - 0.0, y + tall + 0.008), (z0 - 0.008, z1 + 0.008), shade(BUTTER, 0.8), "plaster", drop="b")
        h.span(((x0 + x1) / 2 - 0.04, (x0 + x1) / 2 + 0.04), (y + tall * 0.55, y + tall * 0.8), (z0 - 0.012, z1 + 0.012), BRASS, "metal")
    h.tufts((px0, dx - 0.7), pz0 - 0.09, along="x", way=-1, kinds=("tuft", "hosta", "lavender"), gap=0.26, size=(0.2, 0.34))
    h.tufts((dx + 0.7, px1), pz0 - 0.09, along="x", way=-1, kinds=("tuft", "hosta", "lavender", "daisy"), gap=0.26, size=(0.2, 0.34))
    h.tufts((pz0, pz1), px1 + 0.09, along="z", way=1, kinds=("tuft", "hosta"), gap=0.28)
    h.tufts((pz0, pz1), px0 - 0.09, along="z", way=-1, kinds=("tuft", "hosta"), gap=0.28)
    h.vine([(ox0, top, -0.85), (ox0, 1.1, -0.8), (ox0, 1.9, -0.88), (ox0, 2.6, -0.7)], ("ivy", "ivy", "bush2"), (0.46, 0.24), facing=-90, spread=0.12, out=0.03, gap=0.15, lift=0.014)
    return h, {}


def clock_tower() -> tuple:
    """The clock tower: brick with stone corners on a stepped foot, a stone clock stage with a gold-ringed face on every side, an
    open white belfry with its bell, a copper-green dome."""
    h = House("ClockTower", seed=23)
    w = 1.1
    base, stage, cornice, bell = 5.0, 6.62, 6.9, 8.25
    sides = (("south", 0.0), ("east", 90.0), ("north", 180.0), ("west", 270.0))
    # ---- a stepped stone foot with the plaque, the brick shaft with a sunk arched panel on each side
    h.span((-w - 0.14, w + 0.14), (0.0, 0.2), (-w - 0.14, w + 0.14), "e2d6bf", "block", bevel=0.02, drop="b", ends="plaster")
    for facing, turn in sides:
        with h.turned(turn):
            h.wall((-w - 0.07, w + 0.07), (0.2, 0.62), (w + 0.07, 0), "fff6e6", "block", origin=0.2)
            h.span((-w - 0.1, w + 0.1), (0.6, 0.7), (w - 0.1, w + 0.1), LIMESTONE, "plaster", bevel=0.018, drop="n")
            r = 0.52
            hole = (-r, r, 1.0 if facing != "south" else 0.7, 3.62)
            h.wall((-w, w), (0.7, base), (w, 0), BRICK, "brick", [(hole[0], hole[1], hole[2], 3.1 + r)], origin=0.7, reveal=0.09)
            h.wall((-r, r), (hole[2], 3.1 + r), (w - 0.09, 0), shade(BRICK, 0.84), "brick", origin=0.7)
            h.arch((0.0, 3.1), r - 0.01, r + 0.23, w - 0.09, w + 0.03, shade(LIMESTONE, 0.8), "plaster", sides=8)
            h.arch((0.0, 3.1), r, r + 0.22, w - 0.02, w + 0.055, LIMESTONE, "plaster", sides=9, blocks=0.03)
            h.plate([(-0.07, 3.1 + r - 0.03), (0.07, 3.1 + r - 0.03), (0.11, 3.1 + r + 0.28), (-0.11, 3.1 + r + 0.28)], w, w + 0.1, shade(LIMESTONE, 1.04), "plaster", bevel=0.014)
            if facing != "south":
                h.span((-r - 0.12, r + 0.12), (0.9, 1.0), (w - 0.08, w + 0.08), LIMESTONE, "plaster", bevel=0.014, drop="n")
            # A tall lit window in the panel.
            y0, y1 = 2.45, 3.18
            h.window(0.0, w - 0.09, 0.42, (y0, y1), "hall", frame=LIMESTONE, sash=WHITE, head="arch", casing=0.07, bars=(1, 1), deep=0.0 + 0.012)
            # The belt under the clock and small blocks.
            h.span((-w - 0.08, w + 0.08), (base - 0.18, base - 0.04), (w - 0.06, w + 0.08), LIMESTONE, "plaster", bevel=0.018, drop="n")
            for k in range(8):
                x = -w + 0.14 + k * (2 * w - 0.28) / 7
                h.span((x - 0.06, x + 0.06), (base - 0.3, base - 0.18), (w, w + 0.05), LIMESTONE, "plaster", drop="nt")
    for sx in (-1, 1):
        for sz in (-1, 1):
            quoins(h, sx * w, sz * w, (0.72, base - 0.2), (-sx, -sz), LIMESTONE, 0.34, bevel=0.0)
    # The door at its foot (it stays shut), its lamps, the plaque.
    h.span((-0.42, 0.42), (0.7, 2.06), (w - 0.09, w - 0.04), shade(MARKET, 0.95), "trim", drop="n", along=at(0, 1, 0))
    for a, b in ((-0.38, -0.02), (0.02, 0.38)):
        h.span((a + 0.03, b - 0.03), (0.8, 1.3), (w - 0.04, w - 0.02), shade(MARKET, 1.2), bevel=0.012, drop="n")
        h.span((a + 0.03, b - 0.03), (1.4, 1.96), (w - 0.04, w - 0.02), shade(MARKET, 1.2), bevel=0.012, drop="n")
    h.ball((0.05, 1.35, w - 0.01), 0.03, BRASS, "metal", sides=6)
    h.span((-0.52, 0.52), (2.06, 2.2), (w - 0.09, w + 0.03), LIMESTONE, "plaster", bevel=0.014, drop="n")
    for sx in (-0.47, 0.47):
        h.span((sx - 0.05, sx + 0.05), (0.7, 2.06), (w - 0.09, w + 0.0), LIMESTONE, "plaster", bevel=0.01, drop="nb")
    for sx in (-0.8, 0.8):
        lantern(h, sx, 1.95, w, 1.0)
    h.span((-0.72, 0.72), (0.0, 0.46), (w + 0.07, w + 0.24), "f0e6d2", "plaster", bevel=0.02, drop="bn")
    h.words("Learn. Play. Grow.", (0.0, 0.27, w + 0.24), 0.17, NAVY, 1.24)
    # ---- the clock stage
    fy = CLOCK_Y
    h.span((-w - 0.02, w + 0.02), (base - 0.04, stage), (-w - 0.02, w + 0.02), "f3e9d4", "plaster", drop="tb")
    for sx in (-1, 1):
        for sz in (-1, 1):
            h.span(tuple(sorted((sx * (w - 0.16), sx * (w + 0.08)))), (base, stage), tuple(sorted((sz * (w - 0.16), sz * (w + 0.08)))), LIMESTONE, "plaster", bevel=0.022, drop="tb")
    for facing, turn in sides:
        with h.turned(turn):
            z = w + 0.02
            h.arch((0.0, fy), 0.6, 0.74, z - 0.02, z + 0.09, GOLD, "plaster", sides=18, start=0.0, end=2 * math.pi)
            h.arch((0.0, fy), 0.5, 0.615, z - 0.02, z + 0.07, "2c4f96", "plaster", sides=18, start=0.0, end=2 * math.pi)
            h.lathe((0.0, fy, z + 0.055), [(0.51, 0.0), (0.0, 0.002)], "ffffff", slot=GLOW, sides=24, axis="south", uv=lambda _f, _l: pane_uv("cat", 0.42, 0.21))
            for k in range(12):
                q = math.pi * k / 6
                long = 0.085 if k % 3 == 0 else 0.05
                c, s = math.cos(q), math.sin(q)
                a, b, g = 0.475 - long, 0.475, 0.02 if k % 3 == 0 else 0.012
                h.plate([(s * a - c * g, fy + c * a + s * g), (s * a + c * g, fy + c * a - s * g), (s * b + c * g, fy + c * b - s * g), (s * b - c * g, fy + c * b + s * g)], z + 0.055, z + 0.066, NAVY, "plain")
            for sx in (-1, 1):                                           # a leaf of stone in each corner
                for u in (fy + 0.62, fy - 0.62):
                    h.lathe((sx * 0.74, u, z), [(0.085, 0.0), (0.05, 0.03), (0.0, 0.04)], GOLD, "plain", sides=5, axis="south")
            for k in range(8):
                x = -w + 0.1 + k * (2 * w - 0.2) / 7
                h.span((x - 0.055, x + 0.055), (stage - 0.12, stage), (w + 0.02, w + 0.13), LIMESTONE, "plaster", drop="nt")
    for g, u0, u1 in ((0.13, stage, stage + 0.08), (0.22, stage + 0.08, stage + 0.18), (0.16, stage + 0.18, cornice)):
        h.span((-w - g, w + g), (u0, u1), (-w - g, w + g), LIMESTONE, "plaster", bevel=0.022)
    # ---- the open belfry: white corner piers, round arches, a rail, the bell
    b = w - 0.13
    for sx in (-1, 1):
        for sz in (-1, 1):
            h.span(tuple(sorted((sx * (b - 0.15), sx * (b + 0.13)))), (cornice, bell), tuple(sorted((sz * (b - 0.15), sz * (b + 0.13)))), WHITE, bevel=0.02, drop="tb")
            h.span(tuple(sorted((sx * (b - 0.18), sx * (b + 0.16)))), (cornice, cornice + 0.14), tuple(sorted((sz * (b - 0.18), sz * (b + 0.16)))), WHITE, bevel=0.02, drop="b")
            h.lathe((sx * (w + 0.02), cornice, sz * (w + 0.02)), [(0.07, 0.0), (0.04, 0.04), (0.09, 0.12), (0.09, 0.18), (0.0, 0.32)], LIMESTONE, "plaster", sides=7)
    for facing, turn in sides:
        with h.turned(turn):
            r = b - 0.17
            sy = bell - 0.98 + 0.06
            arch = [(-r - 0.03, bell), (-r - 0.03, sy)] + [(-r * math.cos(math.pi * k / 10), sy + (bell - 0.16 - sy) * math.sin(math.pi * k / 10)) for k in range(11)] + [(r + 0.03, sy), (r + 0.03, bell)]
            half = len(arch) // 2
            for part in (arch[:half + 1] + [(0.0, bell)], [(0.0, bell)] + arch[half:]):
                h.plate(part, b - 0.06, b + 0.07, WHITE, back=True)
            h.span((-r, r), (cornice + 0.38, cornice + 0.45), (b - 0.04, b + 0.05), WHITE, bevel=0.012, drop="ew")
            for k in range(7):
                x = -r + 0.09 + k * (2 * r - 0.18) / 6
                h.span((x - 0.022, x + 0.022), (cornice, cornice + 0.38), (b - 0.017, b + 0.027), WHITE, drop="tb")
    for g, u0, u1 in ((0.17, bell - 0.02, bell + 0.06), (0.26, bell + 0.06, bell + 0.16)):
        h.span((-b - g, b + g), (u0, u1), (-b - g, b + g), WHITE, bevel=0.022)
    h.rod((-b, bell - 0.14, 0.0), (b, bell - 0.14, 0.0), 0.05, WOOD_DARK, "grain", square=True)
    h.lathe((0.0, bell - 0.86, 0.0), [(0.4, 0.0), (0.36, 0.05), (0.27, 0.2), (0.22, 0.42), (0.17, 0.52), (0.06, 0.58), (0.05, 0.66)], BRASS, "metal", sides=14)
    h.lathe((0.0, bell - 0.84, 0.0), [(0.0, 0.02), (0.36, 0.0)], shade(BRASS, 0.4), "metal", sides=14)
    h.ball((0.0, bell - 0.88, 0.0), 0.075, shade(BRASS, 0.7), "metal", sides=8)
    h.lathe((0.0, bell - 0.1, 0.0), [(0.0, 0.0), (0.07, 0.03), (0.07, 0.08)], "ffffff", slot=GLOW, sides=8, uv=lit)
    h.lamp(0.4, bell - 0.25, 0.4, 0.9)
    h.lamp(-0.4, bell - 0.25, -0.4, 0.9)
    # ---- the dome: a round drum, twelve seamed copper leaves, a gold finial
    dy = bell + 0.16
    h.lathe((0.0, dy, 0.0), [(1.0, 0.0), (1.0, 0.05), (0.93, 0.08), (0.93, 0.2), (0.98, 0.24), (0.98, 0.29), (0.9, 0.31)], WHITE, "trim", sides=24, soft=30)
    line = [(0.93, dy + 0.29), (0.92, dy + 0.42), (0.84, dy + 0.63), (0.68, dy + 0.82), (0.46, dy + 0.98), (0.24, dy + 1.08), (0.1, dy + 1.18)]
    for k in range(12):
        for j in (0, 1):
            a0, a1 = math.tau * (k + j / 2) / 12, math.tau * (k + (j + 1) / 2) / 12
            bm = bmesh.new()
            rows = [[bm.verts.new(at(math.sin(a) * r, u, math.cos(a) * r)) for a in (a0, a1)] for r, u in line]
            for p, q in zip(rows, rows[1:]):
                f = bm.faces.new((p[0], p[1], q[1], q[0]))
                f.normal_update()
                if f.normal.dot(f.calc_center_median() - at(0, dy, 0)) < 0:
                    f.normal_flip()
            h.add(bm, shade(VERDIGRIS, 0.94 + 0.1 * (k % 2)), "metal", soft=50.0, along=at(0, 1, 0))
        with h.turned(30.0 * k):
            seams(h, (-0.03, 0.03), 1, line, 0.0, shade(VERDIGRIS, 0.8), along="x", high=0.03, wide=0.022)
    h.lathe((0.0, line[-1][1] - 0.03, 0.0), [(0.13, 0.0), (0.13, 0.05), (0.05, 0.09), (0.1, 0.19), (0.1, 0.24), (0.03, 0.32), (0.02, 0.36), (0.0, 0.62)], GOLD, "metal", sides=9)
    h.tufts((-w, -0.75), w + 0.22, along="x", way=1, kinds=("tuft", "hosta", "lavender"), gap=0.2)
    h.tufts((0.75, w), w + 0.22, along="x", way=1, kinds=("tuft", "hosta", "lavender"), gap=0.2)
    for turn in (90.0, 180.0, 270.0):
        with h.turned(turn):
            h.tufts((-w, w), w + 0.2, along="x", way=1, kinds=("tuft", "hosta", "sprig", "daisy"), gap=0.24)
    h.vine([(w * 0.7, 0.2, w + 0.02), (w * 0.72, 1.2, w + 0.02), (w * 0.62, 2.3, w + 0.02), (w * 0.76, 3.4, w + 0.02)], ("ivy", "ivy", "bush2"), (0.46, 0.22), spread=0.12, out=0.05, gap=0.14, lift=0.014)
    # ---- the hands, at rest on twelve
    pieces = {}
    for i, (_facing, turn) in enumerate(sides):
        for j, (kind, long, wide, deep) in enumerate((("HourHand", 0.3, 0.06, 0.1), ("MinuteHand", 0.42, 0.042, 0.115))):
            h.part = 2 + 2 * i + j
            pieces[h.part] = ("%s%d" % (kind, i), (0.0, fy, 0.0))
            with h.turned(turn):
                h.plate([(-wide / 2, fy - 0.07), (wide / 2, fy - 0.07), (wide / 2 * 0.7, fy + long * 0.8), (0.0, fy + long + 0.04), (-wide / 2 * 0.7, fy + long * 0.8)], w + deep - 0.01, w + deep, NAVY, "plain")
                h.lathe((0.0, fy, w + deep - 0.004), [(0.045, 0.0), (0.03, 0.014), (0.0, 0.016)], GOLD, "plain", sides=8, axis="south")
    h.part = 0
    return h, pieces


BUILDERS = {"depot": depot, "clock-tower": clock_tower}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    a = p.parse_args(argv)
    wrong = []
    for name, build in BUILDERS.items():
        if a.only and name not in a.only.split(","):
            continue
        fresh()
        h, pieces = build()
        lo, hi = h.bounds()
        print("HOUSE-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        total = h.export(a.out, name, samples=8 if a.quick else 64, size=512 if a.quick else 1024, pieces=pieces)
        if not BUDGET[name][0] <= total <= BUDGET[name][1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, BUDGET[name]))
    if wrong:
        raise SystemExit("build_hearth_station: " + "; ".join(wrong))


if __name__ == "__main__":
    main()
