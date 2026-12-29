"""Builds Hearthfield's enterable buildings out of house_kit's painted parts, as
assets/story/places/hearth/<name>.glb with <name>-light.png, their baked soft shade.

Run from the repo root (headless Blender, or bpy as a package):
  python3 scripts/story/blender/build_hearth_houses.py --out assets/story/places/hearth [--only porch-house] [--quick]

Each keeps its building's contract (assets/story/buildings/<name>/building.json): its footprint, its origin
at the footprint's middle on the ground, the door facing +z, and a "Door" mesh as wide as the doorway, whose origin is the hinge
(the doorway's west side, on the inside face of the shut door), so the door spot, the doorway, the step and the room behind
it fit together. Nothing but a low step stands outside the footprint below a head's height.
"""

import argparse
import math
import os
import sys

import bpy  # noqa: F401  (first: as a package it brings bmesh)
import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from house_kit import DOOR, GLASS, GLOW, House, WHITE, at, fresh, pane_uv, shade  # noqa: E402

# Footprint (x, height, z), the door's middle x, the door wall's z, half the doorway's width, the hall's depth behind it.
CONTRACT = {
    "depot-store": {"footprint": (6.5, 5.0, 4.5), "door_x": 1.5, "wall": 1.687, "half": 0.53, "hall": 1.11},
    "greenhouse": {"footprint": (8.198, 4.94, 7.949), "door_x": 0.0, "wall": 3.575, "half": 0.66, "hall": 1.37},
    "porch-house": {"footprint": (5.93, 5.52, 4.46), "door_x": 0.7, "wall": 1.0, "half": 0.48, "hall": 1.01},
    "mountain-clinic": {"footprint": (5.4, 5.12, 5.99), "door_x": 0.0, "wall": 2.95, "half": 0.538, "hall": 1.126},
}
DOOR_THICK = 0.07
DOOR_TALL = 2.08
BUDGET = (3000, 14000)

BUTTER = "ffd068"
GREEN = "37805e"
DOOR_GREEN = "459a76"
SLATE = "5b7087"
BRASS = "e0b04c"
IRON = "2f3338"
WOOD = "a06c42"
WOOD_DARK = "6f4a30"
TERRACOTTA = "cf7a50"
RED = "c8322b"


def lantern(h: House, x: float, y: float, z: float, size: float = 1.0) -> None:
    """A wall lantern on a south wall whose face is at z: a bracket, a lit glass box and a little roof."""
    s = size
    h.span((x - 0.035 * s, x + 0.035 * s), (y - 0.02, y + 0.2 * s), (z, z + 0.02), IRON, "metal", drop="n")
    h.rod((x, y + 0.17 * s, z), (x, y + 0.17 * s, z + 0.12 * s), 0.012, IRON, "metal", sides=4)
    c = z + 0.12 * s
    h.lamp(x, y - 0.03 * s, c + 0.02, s)
    h.lathe((x, y - 0.12 * s, c), [(0.035 * s, 0), (0.058 * s, 0.17 * s)], "ffffff", slot=GLOW, sides=6, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.lathe((x, y + 0.05 * s, c), [(0.08 * s, 0), (0.02 * s, 0.09 * s), (0.0, 0.12 * s)], IRON, "metal", sides=6, soft=20)
    h.lathe((x, y - 0.145 * s, c), [(0.02 * s, 0), (0.045 * s, 0.025 * s)], IRON, "metal", sides=6, soft=20)


def lantern_on(h: House, a: float, y: float, place: float, facing: str, size: float = 1.0) -> None:
    """The same on a wall that faces another way, its middle at `a` along it."""
    with h._placed(a, place, facing):
        lantern(h, 0.0, y, 0.0, size)


def pot(h: House, x: float, z: float, y: float, size: float, code: str, plant: str, cards: int = 4) -> None:
    h.lathe((x, y, z), [(0.13 * size, 0), (0.18 * size, 0.24 * size), (0.205 * size, 0.25 * size), (0.205 * size, 0.31 * size), (0.17 * size, 0.31 * size)], code, "plaster", sides=10, soft=35)
    h.bush((x, y + 0.24 * size, z), 0.25 * size, plant, cards=cards)


def turned_post(h: House, x: float, z: float, y0: float, y1: float, code: str = WHITE) -> None:
    """A porch post: a square foot and head, a turned shaft between."""
    h.span((x - 0.085, x + 0.085), (y0, y0 + 0.34), (z - 0.085, z + 0.085), code, bevel=0.012, drop="b")
    h.span((x - 0.1, x + 0.1), (y0, y0 + 0.07), (z - 0.1, z + 0.1), code, bevel=0.012, drop="b")
    top = y1 - y0
    h.lathe((x, y0 + 0.34, z), [(0.05, 0), (0.078, 0.03), (0.05, 0.07), (0.064, 0.3), (0.056, top - 1.08), (0.044, top - 0.96), (0.074, top - 0.9), (0.044, top - 0.84), (0.055, top - 0.72)],
            code, sides=12, soft=75.0)
    h.span((x - 0.075, x + 0.075), (y1 - 0.4, y1), (z - 0.075, z + 0.075), code, bevel=0.012, drop="t")


def bracket(h: House, x: float, y: float, z: float, way: int, size: float = 0.3, code: str = WHITE) -> None:
    """A sawn brace in the corner of a post's side (x) and the beam's underside (y), its inner edge a quarter circle."""
    arc = [(x + way * size * (1 - math.cos(math.pi / 2 * k / 6)), y - size * (1 - math.sin(math.pi / 2 * k / 6))) for k in range(7)]
    h.plate([(x, y), *arc], z - 0.022, z + 0.022, code, back=True)
    h.rod((x + way * 0.02, y - size - 0.02, z), (x + way * 0.02, y - size + 0.06, z), 0.03, code, "trim", square=True)


def rail(h: House, x: tuple, y: float, z: float, code: str = WHITE) -> None:
    h.span(x, (y + 0.76, y + 0.83), (z - 0.05, z + 0.05), code, bevel=0.014, drop="ew")
    h.span(x, (y + 0.09, y + 0.145), (z - 0.03, z + 0.03), code, drop="ew")
    n = max(round((x[1] - x[0]) / 0.135), 1)
    for k in range(n):
        bx = x[0] + (k + 0.5) * (x[1] - x[0]) / n
        h.span((bx - 0.019, bx + 0.019), (y + 0.145, y + 0.76), (z - 0.019, z + 0.019), code, drop="tb")


def rocking_chair(h: House, x: float, z: float, y: float, turn: float, quilt: bool) -> None:
    with h.moved(x, y, z), h.turned(turn):
        for sx in (-0.23, 0.23):
            line = [(sx, 0.075, -0.36), (sx, 0.02, -0.14), (sx, 0.02, 0.12), (sx, 0.07, 0.34)]
            for a, b in zip(line, line[1:]):
                h.rod(a, b, 0.017, WOOD_DARK, "grain", square=True)
            h.rod((sx, 0.03, 0.18), (sx, 0.62, 0.2), 0.02, WOOD, "grain", square=True)
            h.rod((sx, 0.03, -0.16), (sx, 1.1, -0.3), 0.02, WOOD, "grain", square=True)
            h.span((sx - 0.04, sx + 0.04), (0.6, 0.635), (-0.22, 0.27), WOOD, "grain", bevel=0.01)
        h.span((-0.24, 0.24), (0.36, 0.4), (-0.2, 0.24), WOOD, "grain", bevel=0.012)
        for k in range(4):
            sx = -0.15 + 0.1 * k
            h.rod((sx, 0.4, -0.2), (sx, 0.98, -0.285), 0.024, WOOD, "grain", square=True, wide=0.03)
        h.rod((-0.26, 1.02, -0.292), (0.26, 1.02, -0.292), 0.05, WOOD, "grain", square=True, wide=0.018)
        if quilt:
            for k, c in enumerate(["cf4a3c", "f3d27a", "7db3dc", "f3ead8"]):
                h.span((-0.22 + 0.11 * k, -0.11 + 0.11 * k), (0.4, 0.425), (-0.19, 0.25), c, "plaster", drop="bew")
                h.span((-0.22 + 0.11 * k, -0.11 + 0.11 * k), (0.2, 0.425), (0.25, 0.265), shade(c, 0.94), "plaster", drop="new")
        else:
            h.span((-0.2, 0.2), (0.4, 0.46), (-0.17, 0.21), "d98a6a", "plaster", bevel=0.025, drop="b")


def porch_house() -> House:
    """The inn, home: a yellow house on a leafy street, its gable to the front, a deep porch across it."""
    c = CONTRACT["porch-house"]
    h = House("PorchHouse", seed=13)
    hx, back, front = 2.6, -2.12, c["wall"]
    deck, edge = 0.12, 2.2
    wall_top, apex = 3.8, 5.68
    x0, x1 = c["door_x"] - c["half"], c["door_x"] + c["half"]
    base = 0.36
    # ---- the walls, on a foot of round field stones
    for facing, run, place in (("south", (-hx - 0.05, x0 - 0.12), front + 0.04), ("south", (x1 + 0.12, hx + 0.05), front + 0.04), ("north", (-hx - 0.05, hx + 0.05), back - 0.05)):
        h.wall(run, (0.0, base), (place, 0), "fbf4ea", "stone", facing=facing)
        h.span(run, (base - 0.035, base + 0.02), (place - 0.05, place + 0.012) if facing == "south" else (place - 0.012, place + 0.05), "e9dfca", "plaster", bevel=0.012, drop="b")
    for facing, place, way in (("east", hx + 0.05, 1), ("west", -hx - 0.05, -1)):
        h.wall((place, 0), (0.0, base), (back - 0.05, front + 0.04), "fbf4ea", "stone", facing=facing)
        h.span(tuple(sorted((place - way * 0.05, place + way * 0.012))), (base - 0.035, base + 0.02), (back - 0.06, front + 0.05), "e9dfca", "plaster", bevel=0.012, drop="b")
    front_windows = [(-1.4, 1.05, 0.98, 2.06, "lamp"), (1.98, 0.5, 1.12, 2.02, "plant"), (-1.25, 0.72, 3.07, 3.56, "cat"), (1.25, 0.72, 3.07, 3.56, "books")]
    side_windows = {"east": [(-0.95, 0.86, 1.02, 2.0, "cafe"), (-0.95, 0.76, 2.76, 3.42, "lamp")], "west": [(0.38, 0.7, 1.02, 2.0, "books")], "north": [(-1.2, 0.8, 1.05, 2.0, "plant"), (1.2, 0.8, 1.05, 2.0, "cafe"), (0.0, 0.8, 2.76, 3.42, "lamp")]}

    def holes(windows: list) -> list:
        return [(a - w / 2, a + w / 2, y0, y1) for a, w, y0, y1, _k in windows]
    door_top = 2.42
    h.wall((-hx, hx), (base, wall_top), (front, 0), BUTTER, "siding", holes(front_windows) + [(x0 - 0.05, x1 + 0.05, base, door_top)])
    h.wall((-hx, hx), (base, wall_top), (back, 0), BUTTER, "siding", holes(side_windows["north"]), facing="north")
    h.wall((-hx, hx), (wall_top, wall_top + 0.001), (back, 0), "ffd883", "scale", facing="north", gable=apex)
    h.wall((hx, 0), (base, wall_top), (back, front), BUTTER, "siding", holes(side_windows["east"]), facing="east")
    h.wall((-hx, 0), (base, wall_top), (back, front), BUTTER, "siding", holes(side_windows["west"]), facing="west")
    h.wall((-hx, hx), (wall_top, wall_top + 0.001), (front + 0.03, 0), "ffd883", "scale", gable=apex + 0.02)
    h.hall(c["door_x"], c["half"], c["wall"], c["hall"], 2.2, DOOR_THICK)
    for (sx, sz) in ((-1, 1), (1, 1), (-1, -1), (1, -1)):               # corner boards
        cx, cz = sx * hx, front if sz > 0 else back
        h.span((cx - 0.09, cx + 0.035) if sx < 0 else (cx - 0.035, cx + 0.09), (base + 0.02, wall_top), tuple(sorted((cz + sz * 0.035, cz - sz * 0.09))), WHITE, bevel=0.012, drop="tb")
        if sx > 0:
            pass
    # The belt under the gable, with a row of little blocks.
    h.span((-hx - 0.06, hx + 0.06), (wall_top - 0.1, wall_top + 0.06), (front, front + 0.075), WHITE, bevel=0.016, drop="n")
    h.span((-hx - 0.09, hx + 0.09), (wall_top + 0.06, wall_top + 0.105), (front, front + 0.12), WHITE, bevel=0.016, drop="n")
    for k in range(21):
        bx = -hx + 0.1 + k * (2 * hx - 0.2) / 20
        if abs(abs(bx) - 1.25) < 0.55:                                   # not over the window heads
            continue
        h.span((bx - 0.045, bx + 0.045), (wall_top - 0.165, wall_top - 0.1), (front, front + 0.055), WHITE, drop="nt")
    h.span((-hx - 0.06, hx + 0.06), (wall_top - 0.1, wall_top + 0.06), (back - 0.075, back), WHITE, bevel=0.016, drop="s")
    # ---- windows
    for a, w, y0, y1, kind in front_windows:
        low = y0 < 2.5
        h.window(a, front, w, (y0, y1), kind, shutters=GREEN if w > 0.6 else "", head="cap", bars=(1, 1) if w > 0.6 else (0, 1), casing=0.095 if low else 0.08)
    for a, w, y0, y1, kind in side_windows["east"]:
        h.window(a, hx, w, (y0, y1), kind, facing="east", shutters=GREEN, head="cap", box="pink" if y0 < 2 else "")
    for a, w, y0, y1, kind in side_windows["west"]:
        h.window(a, -hx, w, (y0, y1), kind, facing="west", shutters=GREEN, head="cap", box="geranium")
    for a, w, y0, y1, kind in side_windows["north"]:
        h.window(a, back, w, (y0, y1), kind, facing="north", head="cap")
    h.round_window(0.0, front + 0.03, 4.5, 0.31, "lamp")
    # ---- the roof: steep, thick, its eaves kicked out
    line = [(0.0, apex + 0.03), (1.75, 4.44), (2.2, 4.13), (2.55, 3.915), (2.83, 3.775), (3.08, 3.68)]
    run = (back - 0.34, front + 0.44)
    for way in (1, -1):
        h.slope(run, [(way * o, u) for o, u in line], SLATE, "shingle", 0.12, along="z", under="dcb98e", sag=0.05)
        for k in range(9):                                               # rafter tails
            z = back + 0.1 + k * (front - back - 0.2) / 8
            h.rod((way * 2.62, 3.79, z), (way * 3.0, 3.655, z), 0.04, WHITE, "trim", square=True, wide=0.032)
        for z in (run[1] + 0.02, run[0] - 0.02):                         # bargeboards
            if way > 0:
                h.fascia(line, 0.135, z - 0.035, z + 0.035, WHITE, low=0.07)
    h.ridge((run[0] - 0.02, run[1] + 0.02), 0.0, apex + 0.17, shade(SLATE, 0.92), along="z", sag=0.05)
    # The gable's open truss and its turned drop.
    z = run[1] + 0.0
    h.rod((-0.86, 5.02, z), (0.86, 5.02, z), 0.04, WHITE, "trim", square=True, wide=0.03)
    h.lathe((0.0, 4.86, z), [(0.0, 0.0), (0.045, 0.04), (0.025, 0.09), (0.05, 0.14), (0.05, 0.3), (0.03, 0.34), (0.03, 0.75)], WHITE, sides=8)
    for sx in (0.2, 0.42, 0.62):                                         # a sunburst of spokes up to the roof
        for way in (-1, 1):
            h.rod((way * 0.04, 5.05, z), (way * sx, apex - 0.02 - 0.72 * sx, z), 0.017, WHITE, "trim", square=True)
    h.lathe((0.0, 5.05, z + 0.02), [(0.1, 0.0), (0.1, 0.02), (0.05, 0.04), (0.0, 0.045)], WHITE, sides=12, axis="south")
    h.plate([(-0.2, apex + 0.0), (0.0, apex - 0.16), (0.2, apex + 0.0), (0.0, apex + 0.2)], z + 0.05, z + 0.075, WHITE, bevel=0.01)
    h.lathe((0.0, apex + 0.12, run[1] + 0.02), [(0.06, 0.0), (0.06, 0.09), (0.03, 0.12), (0.075, 0.2), (0.05, 0.27), (0.0, 0.4)], WHITE, sides=8)
    # ---- the chimney up the west side: a stone foot, brick shoulders, a corbelled cap and two pots
    ch, zc = -2.955, -0.95
    h.span((ch, -hx + 0.02), (0.0, 0.62), (zc - 0.52, zc + 0.52), "fbf4ea", "stone", bevel=0.02, drop="be")
    h.span((ch, -hx + 0.02), (0.62, 2.35), (zc - 0.46, zc + 0.46), "ffffff", "brick", drop="tbe")
    h.plate([(zc - 0.46, 2.35), (zc + 0.46, 2.35), (zc + 0.3, 2.72), (zc - 0.3, 2.72)], -hx + 0.02, ch, "ffffff", "brick", facing="east")
    h.span((ch, -hx + 0.14), (2.72, 6.12), (zc - 0.3, zc + 0.3), "ffffff", "brick", drop="tb")
    for k, (g, y) in enumerate(((0.045, 5.84), (0.08, 5.93), (0.05, 6.09))):
        h.span((ch - g, -hx + 0.14 + g), (y, y + (0.1 if k != 1 else 0.17)), (zc - 0.3 - g, zc + 0.3 + g), ["f2d9cc", "ffffff", "e9dfca"][k], ["brick", "brick", "plaster"][k], bevel=0.015)
    for dz in (-0.13, 0.13):
        h.lathe((-2.72, 6.18, zc + dz), [(0.1, 0), (0.085, 0.24), (0.11, 0.26), (0.11, 0.32), (0.07, 0.32)], TERRACOTTA, "plaster", sides=8, soft=35)
    h.span((ch - 0.014, -hx + 0.154), (3.84, 4.2), (zc - 0.314, zc + 0.314), "8e9aa2", "metal", bevel=0.01, drop="b")   # lead where the roof meets it
    # ---- the porch: boards, a stone step, posts, beam, roof
    n = 24
    for k in range(n):
        a = -hx - 0.1 + k * (2 * hx + 0.2) / n
        h.span((a + 0.004, a + (2 * hx + 0.2) / n - 0.004), (deck - 0.05, deck), (front if x0 - 0.3 < a < x1 + 0.1 else front - 0.02, edge), shade("b99a78", h.rng.uniform(0.9, 1.08)), "grain", drop="nb", along=at(0, 0, 1))
    h.span((-hx - 0.1, hx + 0.1), (0.0, deck - 0.03), (edge - 0.07, edge - 0.02), "e6dcc8", "stone", drop="nt")
    for way in (-1, 1):
        h.span(tuple(sorted((way * (hx + 0.1), way * (hx + 0.05)))), (0.0, deck - 0.03), (front, edge - 0.03), "e6dcc8", "stone", drop="t")
    h.span((x0 - 0.2, x1 + 0.2), (0.0, 0.07), (edge, edge + 0.26), "e9dfca", "block", bevel=0.02, drop="bn")
    pz, beam = edge - 0.13, 2.36
    posts = (-hx + 0.02, -0.86, 1.68, hx - 0.02)
    for px in posts:
        turned_post(h, px, pz, deck, beam)
        for way in (-1, 1):
            if abs(px + way * 0.3) < hx:
                bracket(h, px + way * 0.07, beam + 0.01, pz, way)
    h.span((-hx - 0.12, hx + 0.12), (beam, beam + 0.2), (pz - 0.09, pz + 0.09), WHITE, bevel=0.014, drop="t")
    h.span((-hx - 0.16, hx + 0.16), (beam + 0.16, beam + 0.215), (pz - 0.13, pz + 0.13), WHITE, bevel=0.014, drop="t")
    for way in (-1, 1):
        h.span(tuple(sorted((way * (hx - 0.07), way * (hx + 0.08)))), (beam, beam + 0.2), (front, pz - 0.09), WHITE, drop="ns")
    for k in range(12):
        bx = -hx + 0.03 + k * (2 * hx - 0.06) / 11
        h.span((bx - 0.042, bx + 0.042), (beam + 0.215, beam + 0.29), (pz + 0.02, edge + 0.2), WHITE, drop="nt")
    h.span((-hx - 0.12, hx + 0.12), (beam + 0.2, beam + 0.37), (pz - 0.02, pz + 0.03), "f1e6d2", drop="tb")
    porch_line = [(front, 2.87), (1.75, 2.755), (2.2, 2.685), (2.5, 2.65)]
    h.slope((-hx - 0.2, hx + 0.2), porch_line, shade(SLATE, 1.05), "shingle", 0.13, along="x", under="a8d0d4", sag=0.025, edge="efe8d8")
    h.span((-hx - 0.2, hx + 0.2), (2.87, 3.01), (front, front + 0.03), WHITE, bevel=0.012, drop="nb")
    for (r0, r1) in ((posts[0] + 0.04, posts[1] - 0.04), (posts[1] + 0.04, x0 - 0.22), (posts[2] + 0.04, posts[3] - 0.04)):
        rail(h, (r0, r1), deck, pz)
    h.span((x0 - 0.282, x0 - 0.158), (deck, 1.04), (pz - 0.062, pz + 0.062), WHITE, bevel=0.012, drop="b")
    h.ball((x0 - 0.22, 1.1, pz), 0.065, WHITE, sides=8)
    for way in (-1, 1):                                                  # the porch's sides
        with h.turned(90.0, way * (hx - 0.02), pz):
            pass
        for k in range(6):
            bz = front + 0.12 + k * (pz - front - 0.2) / 5.5
            h.span((way * (hx - 0.02) - 0.019, way * (hx - 0.02) + 0.019), (deck + 0.145, deck + 0.76), (bz - 0.019, bz + 0.019), WHITE, drop="tb")
        for (y0, y1, g) in ((0.76, 0.83, 0.05), (0.09, 0.145, 0.03)):
            h.span((way * (hx - 0.02) - g, way * (hx - 0.02) + g), (deck + y0, deck + y1), (front, pz - 0.08), WHITE, drop="ns")
    # ---- the doorway: pilasters, a lit fanlight, a cap; a lantern on each side
    for (a, b) in ((x0 - 0.15, x0), (x1, x1 + 0.15)):
        h.span((a, b), (deck, 2.4), (front - 0.1, front + 0.05), WHITE, bevel=0.012, drop="nt")
        h.span((a - 0.015, b + 0.015), (deck, deck + 0.2), (front, front + 0.07), WHITE, bevel=0.012, drop="nb")
    h.span((x0 - 0.17, x1 + 0.17), (2.1, 2.17), (front - 0.1, front + 0.07), WHITE, bevel=0.012, drop="n")
    with h._placed(c["door_x"], front, "south"):
        h._pane((-c["half"] - 0.03, c["half"] + 0.03), (2.15, 2.39), -0.03, "cafe")
        for k in range(1, 4):
            bx = -c["half"] + 2 * c["half"] * k / 4
            h.span((bx - 0.012, bx + 0.012), (2.17, 2.37), (-0.03, 0.0), WHITE, drop="ntb")
    h.span((x0 - 0.17, x1 + 0.17), (2.37, 2.47), (front - 0.05, front + 0.06), WHITE, bevel=0.012, drop="n")
    h.span((x0 - 0.23, x1 + 0.23), (2.47, 2.53), (front - 0.05, front + 0.12), WHITE, bevel=0.018, drop="n")
    for x in (x0 - 0.3, x1 + 0.28):
        lantern(h, x, 1.78, front + 0.0, 1.1)
    # ---- signs of life: the swing, two rocking chairs, ferns, a mat, pots, boots
    sx, sz = -1.72, front + 0.46
    for k in range(4):
        h.span((sx - 0.62, sx + 0.62), (0.47, 0.5), (sz - 0.2 + k * 0.105, sz - 0.105 + k * 0.105), shade(WOOD, 1 + 0.05 * (k % 2)), "grain")
    for k in range(3):
        h.span((sx - 0.62, sx + 0.62), (0.6 + k * 0.13, 0.7 + k * 0.13), (sz - 0.25 - 0.02 * k, sz - 0.225 - 0.02 * k), shade(WOOD, 1.02), "grain")
    for ax in (sx - 0.62, sx + 0.62):
        h.span((ax - 0.03, ax + 0.03), (0.44, 0.47), (sz - 0.26, sz + 0.26), WOOD_DARK, "grain")
        h.span((ax - 0.035, ax + 0.035), (0.72, 0.755), (sz - 0.26, sz + 0.26), WOOD, "grain", bevel=0.01)
        h.rod((ax, 0.45, sz - 0.25), (ax, 1.0, sz - 0.29), 0.022, WOOD, "grain", square=True)
        h.rod((ax, 0.45, sz + 0.22), (ax, 0.73, sz + 0.22), 0.022, WOOD, "grain", square=True)
        h.rod((ax, 0.75, sz + 0.22), (ax, 2.75, sz + 0.02), 0.009, IRON, "metal", sides=4)
        h.rod((ax, 0.98, sz - 0.28), (ax, 2.8, sz - 0.02), 0.009, IRON, "metal", sides=4)
    for px, code, lean in ((sx - 0.38, "8f74c0", 12), (sx + 0.4, "e58a6c", -10)):
        with h.moved(px, 0.52, sz - 0.12), h.tilted(18, (0, 0, 0)), h.tilted(lean, (0, 0.15, 0), "z"):
            h.span((-0.17, 0.17), (0.0, 0.32), (-0.05, 0.06), code, "plaster", bevel=0.05, rounds=2)
    rocking_chair(h, 2.15, front + 0.5, deck, -14, True)
    mx = c["door_x"]
    h.span((mx - 0.42, mx + 0.42), (deck, deck + 0.018), (front + 0.14, front + 0.62), "a5713f", "plaster", drop="b", bevel=0.008)
    h.words("Welcome", (mx, deck + 0.018, front + 0.38), 0.21, "fff4dc", 0.76, facing="up")
    for fx, fz in ((-0.52, pz + 0.24), (2.13, pz + 0.24)):
        h.rod((fx, beam - 0.03, fz - 0.24), (fx, beam + 0.02, fz - 0.24), 0.014, IRON, "metal", sides=5)
        for k in range(3):
            a = 2 * math.pi * k / 3
            h.rod((fx + 0.12 * math.cos(a), 2.0, fz + 0.12 * math.sin(a) - 0.24), (fx, beam - 0.01, fz - 0.24), 0.006, IRON, "metal", sides=3)
        h.lathe((fx, 1.87, fz - 0.24), [(0.05, 0), (0.12, 0.05), (0.14, 0.14), (0.11, 0.14)], TERRACOTTA, "plaster", sides=10, soft=35)
        h.bush((fx, 1.98, fz - 0.24), 0.17, "pink", cards=5, top=False)
        for k in range(5):                                               # trails over the rim
            a = 2 * math.pi * (k + h.rng.uniform(-0.2, 0.2)) / 5
            long = h.rng.uniform(0.24, 0.4)
            h.leaf("strand", (fx + 0.16 * math.sin(a), 2.03 - long / 2, fz - 0.24 + 0.16 * math.cos(a)), 0.2, long, math.degrees(a), 6)
    pot(h, x0 - 0.36, front + 0.24, deck, 0.8, TERRACOTTA, "geranium")
    pot(h, x1 + 0.35, front + 0.2, deck, 0.62, "6f94ad", "daisy")
    for bx in (x1 + 0.22, x1 + 0.34):
        h.span((bx - 0.045, bx + 0.045), (deck, deck + 0.05), (front + 0.42, front + 0.62), "d8a531", "plaster", bevel=0.018, drop="b")
        h.span((bx - 0.045, bx + 0.045), (deck + 0.04, deck + 0.26), (front + 0.42, front + 0.52), "e0b040", "plaster", bevel=0.02, drop="b")
    # The house's name on the beam.
    h.sign("Porch House", (mx, beam + 0.09, pz + 0.09), 1.24, 0.25, GREEN, "ffe9a8", "f3e6c8", deep=0.045)
    # "Home sweet home" on the porch rail, clear of the door.
    sx = (posts[2] + posts[3]) / 2
    h.span((sx - 0.35, sx + 0.35), (deck + 0.27, deck + 0.65), (pz + 0.03, pz + 0.055), "f6eedc", "grain", bevel=0.008)
    h.words("Home sweet", (sx, deck + 0.555, pz + 0.055), 0.15, "1f5a40", 0.62)
    h.words("home", (sx, deck + 0.38, pz + 0.055), 0.15, "1f5a40", 0.62)
    stem = [(posts[0] + 0.1 * math.sin(k * 0.9), 0.05 + 0.24 * k, pz + 0.1 * math.cos(k * 0.9)) for k in range(10)]
    for a, b in zip(stem, stem[1:]):                                     # the climber's stem, wound round the post
        h.rod(a, b, 0.016, WOOD_DARK, "grain", sides=5)
    # ---- what grows on it: roses up the west post, ivy up the chimney, flowers along its foot
    h.vine([(posts[0], 0.05, pz + 0.06), (posts[0] + 0.02, 1.2, pz + 0.07), (posts[0], 2.2, pz + 0.08), (posts[0] + 0.3, 2.5, pz + 0.12), (-1.5, 2.47, pz + 0.12), (-0.95, 2.5, pz + 0.12)],
           ("rose", "rose", "bush", "ivy", "rose", "pink"), (0.4, 0.24), spread=0.09, out=0.04, gap=0.095)
    for x, long in ((posts[0] + 0.42, 0.42), (-1.62, 0.3), (-1.22, 0.24)):       # uneven trails
        h.leaf("strand", (x, beam + 0.04 - long / 2, pz + 0.11), 0.34, long, h.rng.uniform(-10, 10))
    h.vine([(ch, 0.1, zc + 0.3), (ch, 0.9, zc + 0.24), (ch, 1.9, zc + 0.1), (ch, 2.9, zc - 0.04), (ch, 3.7, zc + 0.05)], ("ivy", "ivy", "bush2"), (0.58, 0.24), facing=-90, spread=0.17, out=0.012, gap=0.17, lift=0.006)
    h.vine([(ch, 0.1, zc - 0.35), (ch, 0.8, zc - 0.28), (ch, 1.5, zc - 0.3)], ("ivy",), (0.46, 0.22), facing=-90, spread=0.12, out=0.012, gap=0.18, lift=0.006)
    h.vine([(-hx, 0.4, zc + 0.6), (-hx, 1.2, zc + 0.62), (-hx, 2.1, zc + 0.52)], ("ivy",), (0.46, 0.22), facing=-90, spread=0.12, out=0.016, gap=0.18, lift=0.006)
    side = hx + 0.13
    h.tufts((back + 0.05, front - 0.1), side, along="z", way=1, kinds=("tuft", "hosta", "sprig"), gap=0.26)
    h.tufts((back + 0.05, zc - 0.55), -side, along="z", way=-1, kinds=("tuft", "hosta"), gap=0.26)
    h.tufts((zc + 0.6, front - 0.1), -side, along="z", way=-1, kinds=("tuft", "hosta", "lavender"), gap=0.24)
    for (z, kind, r) in ((back + 0.45, "hydrangea", 0.25), (-0.35, "bush", 0.2), (0.45, "hydrangea", 0.24)):
        h.bush((hx + 0.16, -0.03, z), r, kind, cards=4, half="w")
    h.bush((-hx - 0.14, -0.03, 0.55), 0.22, "bush2", cards=4, half="e")
    h.tufts((-hx, hx), back - 0.08, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.3, size=(0.14, 0.22))
    h.tufts((-hx - 0.02, x0 - 0.3), edge + 0.03, along="x", way=1, kinds=("tuft", "hosta", "tuft", "lavender"), gap=0.2, size=(0.14, 0.24))
    h.tufts((x1 + 0.3, hx), edge + 0.03, along="x", way=1, kinds=("tuft", "hosta"), gap=0.2, size=(0.14, 0.24))
    for x in (-2.5, -1.95, -1.3, -0.75, 1.62, 2.2, 2.62):
        r = h.rng.uniform(0.07, 0.11)
        h.ball((x + h.rng.uniform(-0.1, 0.1), 0.02, edge - 0.01), r, h.rng.choice(["cbbfa8", "b9b0a2", "d6c8ac"]), "plaster", squash=(1.35, 0.75, 0.8))
    # ---- the door
    h.part = DOOR
    w = 2 * c["half"]
    with h.moved(x0, 0.0, front - DOOR_THICK):
        h.span((0, w), (0, DOOR_TALL), (0, DOOR_THICK), DOOR_GREEN, "trim", along=at(0, 1, 0))
        t = DOOR_THICK
        for (a, b) in ((0.0, 0.13), (w - 0.13, w)):                      # stiles and rails, standing proud of the panels
            h.span((a, b), (0, DOOR_TALL), (t, t + 0.018), shade(GREEN, 1.08), "trim", bevel=0.006, drop="nb")
        for (a, b) in ((0.0, 0.2), (0.86, 1.02), (DOOR_TALL - 0.14, DOOR_TALL)):
            h.span((0.13, w - 0.13), (a, b), (t, t + 0.018), shade(GREEN, 1.08), "trim", drop="new")
        h.span((w / 2 - 0.045, w / 2 + 0.045), (0.2, 0.86), (t, t + 0.018), shade(GREEN, 1.08), "trim", drop="ntb")
        for (a, b) in ((0.13, w / 2 - 0.045), (w / 2 + 0.045, w - 0.13)):
            h.span((a + 0.035, b - 0.035), (0.24, 0.82), (t, t + 0.014), shade(GREEN, 0.94), "trim", bevel=0.012, drop="n")
        with h.moved(w / 2, 0, t):
            h._pane((-w / 2 + 0.13, w / 2 - 0.13), (1.02, DOOR_TALL - 0.14), 0.004, "cafe")
            h.span((-0.014, 0.014), (1.02, DOOR_TALL - 0.14), (0.004, 0.018), shade(GREEN, 1.08), drop="ntb")
            h.span((-w / 2 + 0.13, w / 2 - 0.13), (1.46, 1.49), (0.004, 0.018), shade(GREEN, 1.08), drop="new")
        h.span((w - 0.1, w - 0.03), (0.86, 1.12), (t + 0.018, t + 0.024), BRASS, "metal", drop="n")
        h.lathe((w - 0.065, 0.98, t + 0.02), [(0.012, 0), (0.012, 0.035), (0.034, 0.05), (0.034, 0.07), (0.0, 0.082)], BRASS, "metal", sides=8, axis="south")
        h.span((w / 2 - 0.16, w / 2 + 0.16), (0.9, 0.96), (t + 0.018, t + 0.026), BRASS, "metal", drop="n")
        h.span((0.02, w - 0.02), (0.02, 0.17), (t + 0.018, t + 0.023), BRASS, "metal", drop="n")
    h.part = 0
    return h


# ---------------------------------------------------------------- things that stand about more than one of them
def downpipe(h: House, a: float, place: float, top: float, facing: str = "south", code: str = IRON) -> None:
    """A rain pipe down a wall, its middle at `a` along it, from a hopper head at `top`."""
    with h._placed(a, place, facing):
        h.lathe((0.0, 0.1, 0.075), [(0.045, 0.0), (0.045, top - 0.1)], code, "metal", sides=6)
        h.rod((0.0, 0.14, 0.075), (0.0, 0.03, 0.15), 0.045, code, "metal", sides=6)
        h.span((-0.11, 0.11), (top - 0.02, top + 0.16), (0.005, 0.17), code, "metal", bevel=0.02, drop="n")
        for y in (0.5, top * 0.5, top - 0.35):
            h.span((-0.075, 0.075), (y, y + 0.045), (0.005, 0.13), shade(code, 0.8), "metal", drop="n")


def crate(h: House, x: tuple, z: tuple, y: float, high: float, filled: str = "", code: str = WOOD) -> None:
    """A slatted wooden crate; `filled`: the colour of the fruit heaped in it."""
    for k in range(3):
        y0 = y + high * k / 3
        h.span(x, (y0 + 0.006, y0 + high / 3 - 0.008), z, shade(code, 1.0 + 0.06 * (k % 2)), "grain", drop="tb" if k else "t")
    for sx in x:
        h.span((sx - 0.012, sx + 0.012), (y, y + high + 0.01), (z[1] - 0.04, z[1] + 0.012), shade(code, 0.8), "grain", drop="b")
    h.span((x[0] + 0.01, x[1] - 0.01), (y + high - 0.03, y + high - 0.025), (z[0] + 0.01, z[1] - 0.01), shade(code, 0.45), "plain", drop="nsewb")
    if filled:
        n = max(int((x[1] - x[0]) / 0.11), 1)
        for k in range(n):
            for j, dz in enumerate((0.3, 0.72)):
                h.ball((x[0] + (x[1] - x[0]) * (k + 0.5) / n + h.rng.uniform(-0.01, 0.01), y + high + 0.012 + 0.02 * j * (k % 2), z[0] + (z[1] - z[0]) * dz), 0.06, shade(filled, h.rng.uniform(0.85, 1.1)), sides=6)


def barrel(h: House, x: float, z: float, y: float, r: float, high: float, code: str = WOOD) -> None:
    line = [(r * 0.82, 0.0), (r * 0.95, high * 0.25), (r, high * 0.5), (r * 0.95, high * 0.75), (r * 0.82, high)]
    h.lathe((x, y, z), line, code, "grain", sides=10)
    for t, k in ((0.12, 0.905), (0.84, 0.915)):
        h.lathe((x, y + high * t, z), [(r * k, 0.0), (r * (k + 0.02), 0.045)], IRON, "metal", sides=10)


def gooseneck(h: House, x: float, y: float, z: float, code: str, reach: float = 0.42) -> None:
    """A shop lamp on a bent arm out of a south wall at z, shining down on the sign under it."""
    line = [(x, y, z), (x, y + 0.13, z + 0.06), (x, y + 0.2, z + reach * 0.45), (x, y + 0.14, z + reach * 0.85), (x, y + 0.02, z + reach)]
    h.lathe((x, y, z), [(0.05, 0.0), (0.05, 0.02)], IRON, "metal", sides=8, axis="south")
    for a, b in zip(line, line[1:]):
        h.rod(a, b, 0.016, IRON, "metal", sides=5)
    h.lathe((x, y - 0.12, z + reach), [(0.15, 0.0), (0.12, 0.05), (0.05, 0.11), (0.0, 0.17)], code, "metal", sides=9)
    h.lathe((x, y - 0.15, z + reach), [(0.0, 0.0), (0.06, 0.02), (0.07, 0.05)], "ffffff", slot=GLOW, sides=8, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.lamp(x, y - 0.16, z + reach, 0.8)


def awning(h: House, x: tuple, y: float, z: float, out: float, drop: float, colours: tuple, n: int, hang: float = 0.2) -> None:
    """A striped cloth awning from the wall at z, its cloth a little hollow, its front edge cut in tongues."""
    line = [(0.0, 0.0), (0.34, 0.41), (0.68, 0.74), (1.0, 1.0)]           # (out, down), as shares
    for k in range(n):
        a, b = x[0] + (x[1] - x[0]) * k / n, x[0] + (x[1] - x[0]) * (k + 1) / n
        code = colours[k % len(colours)]
        bm = bmesh.new()
        for lift, up in ((0.0, True), (-0.012, False)):
            rows = [[bm.verts.new(at(p, y - drop * d + lift, z + out * o)) for p in (a, b)] for o, d in line]
            for p, q in zip(rows, rows[1:]):
                f = bm.faces.new((p[0], q[0], q[1], p[1]))
                f.normal_update()
                if (f.normal.z > 0) != up:
                    f.normal_flip()
        h.add(bm, code, "plaster", along=at(0, 0, 1))
        m, e = (a + b) / 2, y - drop
        tongue = [(a, e), (a, e - hang * 0.62), (a + (b - a) * 0.2, e - hang * 0.9), (m, e - hang), (b - (b - a) * 0.2, e - hang * 0.9), (b, e - hang * 0.62), (b, e)]
        h.plate(tongue, z + out - 0.012, z + out + 0.006, shade(code, 0.97), "plaster", back=True)
    for sx in x:                                                         # its cheeks and the iron arms
        h.plate([(z + 0.02, y - 0.02), (z + 0.02, y - drop * 0.86), (z + out, y - drop), (z + out * 0.68, y - drop * 0.74), (z + out * 0.34, y - drop * 0.41)], sx - 0.006, sx + 0.006, shade(colours[0], 0.9), "plaster",
                facing="east", back=True)
        h.rod((sx, y - drop - 0.02, z), (sx, y - drop + 0.01, z + out - 0.02), 0.014, IRON, "metal", sides=5)


def stone_arch(h: House, y: float, r: float, code: str, deep: float = 0.055, wide: float = 0.17, sides: int = 7) -> None:
    """Cut stones round the top of an arched opening (inside a placed frame), covering the corners of the square hole behind."""
    h.arch((0, y), r - 0.01, r + wide - 0.02, -0.03, deep - 0.025, shade(code, 0.8), "plaster", sides=6)
    h.arch((0, y), r + 0.004, r + wide, 0.0, deep, code, "plaster", sides=sides, blocks=0.035)
    h.plate([(-0.055, y + r - 0.02), (0.055, y + r - 0.02), (0.09, y + r + wide + 0.05), (-0.09, y + r + wide + 0.05)], 0.0, deep + 0.035, shade(code, 1.04), "plaster", bevel=0.012)


def quoins(h: House, x: float, z: float, y: tuple, ways: tuple, code: str, step: float = 0.3, bevel: float = 0.012) -> None:
    """Long and short stones up a corner at (x, z); `ways`: which way each wall runs away from it, (east, south)."""
    n = round((y[1] - y[0]) / step)
    for k in range(n):
        y0 = y[0] + (y[1] - y[0]) * k / n
        a, b = (0.32, 0.2) if k % 2 else (0.2, 0.32)
        xs = sorted((x - ways[0] * 0.03, x + ways[0] * a))
        zs = sorted((z - ways[1] * 0.03, z + ways[1] * b))
        h.span(tuple(xs), (y0 + 0.008, y0 + (y[1] - y[0]) / n - 0.008), tuple(zs), shade(code, h.rng.uniform(0.94, 1.04)), "plaster", bevel=bevel, drop="tb")


def balls_sign(h: House, x: float, y: float, z: float) -> None:
    """The shop's hanging sign: a big Tamer Ball, blue crystal with a gold belt, on an iron arm out of the wall at z."""
    out = 0.52
    h.span((x - 0.04, x + 0.04), (y - 0.1, y + 0.5), (z, z + 0.025), IRON, "metal", drop="n")
    h.rod((x, y + 0.42, z), (x, y + 0.42, z + out + 0.16), 0.02, IRON, "metal", sides=6)
    h.rod((x, y + 0.02, z + 0.01), (x, y + 0.4, z + 0.36), 0.014, IRON, "metal", sides=5)
    h.ball((x, y + 0.42, z + out + 0.17), 0.035, BRASS, "metal", sides=6)
    h.rod((x, y + 0.42, z + out), (x, y + 0.27, z + out), 0.012, IRON, "metal", sides=5)
    r = 0.25
    h.lathe((x, y - 0.0, z + out), [(0.0, -r), (r * 0.62, -r * 0.8), (r * 0.95, -r * 0.34), (r, 0.0)], "2f6fe0", "plain", sides=10, soft=20)
    h.lathe((x, y + 0.0, z + out), [(r, 0.0), (r * 0.95, r * 0.34), (r * 0.62, r * 0.8), (0.0, r)], "58a8ff", "plain", sides=10, soft=20)
    h.lathe((x, y - 0.035, z + out), [(r * 0.98, 0.0), (r * 1.08, 0.012), (r * 1.08, 0.058), (r * 0.98, 0.07)], BRASS, "metal", sides=10)
    h.lathe((x, y, z + out + r * 1.02), [(0.075, 0.0), (0.075, 0.025), (0.045, 0.045), (0.0, 0.05)], "fff6e0", "plain", sides=10, axis="south")
    for way in (-1, 1):
        h.lathe((x + way * 0.12, y + r * 0.72, z + out), [(0.045, 0.0), (0.035, 0.06), (0.0, 0.12)], BRASS, "metal", sides=6)


# ================================================================ Depot Store (the shop)
BRICK = "f6e4de"
LIMESTONE = "ece0c8"
MARKET = "2f6b4f"
GOLD = "ffd56a"


def depot_store() -> House:
    """The shop: a brick store of 1901 on Main Street, a green iron shopfront under a striped awning, arched windows upstairs, a
    round-topped parapet, and on its roof the railroad's old water tank."""
    c = CONTRACT["depot-store"]
    h = House("DepotStore", seed=11)
    hx, back, front = 3.1, -2.15, 2.02
    d0, d1, wall = c["door_x"] - c["half"], c["door_x"] + c["half"], c["wall"]
    foot, sign0, sign1, roof, top = 0.34, 2.5, 2.98, 4.62, 5.02
    # ---- brick walls on a limestone foot
    ups = [(-2.02, 0.76), (0.0, 0.86), (2.02, 0.76)]
    y0, y1 = 3.42, 3.96
    h.wall((-hx, hx), (sign1, top), (front, 0), BRICK, "brick", [(a - w / 2, a + w / 2, y0, y1 + w / 2) for a, w in ups], origin=foot)
    west = [(0.95, 0.8, 1.05, 2.05, "plant")]
    east = [(-1.1, 0.86, 1.05, 2.05, "books"), (0.75, 0.86, 1.05, 2.05, "cafe"), (-1.1, 0.8, 3.3, 4.12, "lamp"), (0.75, 0.8, 3.3, 4.12, "plant")]
    north = [(-1.95, 0.8, 1.1, 2.05, "cafe"), (-1.95, 0.8, 3.3, 4.12, "lamp"), (0.35, 0.8, 3.3, 4.12, "books")]

    def holes(windows: list) -> list:
        return [(a - w / 2, a + w / 2, u0, u1) for a, w, u0, u1, _k in windows]
    h.wall((hx, 0), (foot, top), (back, front), BRICK, "brick", holes(east), facing="east", origin=foot)
    h.wall((-hx, 0), (foot, top), (back, front), BRICK, "brick", holes(west), facing="west", origin=foot)
    bay = (0.9, 2.5)                                                     # the loading bay in the back wall
    h.wall((-hx, hx), (foot, top), (back, 0), BRICK, "brick", holes(north) + [(bay[0], bay[1], foot, 2.3)], facing="north", origin=foot, reveal=0.0)
    for facing, place, run in (("east", hx + 0.045, (back - 0.045, front + 0.02)), ("west", -hx - 0.045, (back - 0.045, front + 0.02))):
        h.wall((place, 0), (0.0, foot), run, "fff6e6", "block", facing=facing)
        way = 1 if facing == "east" else -1
        h.span(tuple(sorted((place - way * 0.06, place + way * 0.014))), (foot - 0.03, foot + 0.035), (run[0], run[1]), LIMESTONE, "plaster", bevel=0.012, drop="b")
    for run in ((-hx - 0.045, bay[0]), (bay[1], hx + 0.045)):
        h.wall(run, (0.0, foot), (back - 0.045, 0), "fff6e6", "block", facing="north")
        h.span(run, (foot - 0.03, foot + 0.035), (back - 0.06, back), LIMESTONE, "plaster", bevel=0.012, drop="b")
    # ---- the loading bay: a dock with a green freight door, crates and a barrel, a lamp over it
    bz = back + 0.62
    h.wall(bay, (0.0, 2.3), (bz, 0), BRICK, "brick", facing="north", origin=foot)
    h.wall((bay[0], 0), (0.0, 2.3), (back - 0.045, bz), BRICK, "brick", facing="east", origin=foot)
    h.wall((bay[1], 0), (0.0, 2.3), (back - 0.045, bz), BRICK, "brick", facing="west", origin=foot)
    h.span(bay, (0.0, 0.24), (back - 0.045, bz), "e6dcc8", "block", drop="bs", ends="grain")
    h.span((bay[0] - 0.1, bay[1] + 0.1), (2.26, 2.48), (back - 0.05, bz), LIMESTONE, "plaster", bevel=0.014, drop="s")
    mid = (bay[0] + bay[1]) / 2
    h.span((mid - 0.52, mid + 0.52), (0.24, 2.06), (bz - 0.05, bz), MARKET, "trim", drop="sb", along=at(0, 1, 0))
    for k in range(5):
        bx = mid - 0.42 + 0.21 * k
        h.span((bx - 0.1, bx + 0.1), (0.28, 2.0), (bz - 0.075, bz - 0.05), shade(MARKET, 1.12 if k % 2 else 1.02), "grain", bevel=0.008, drop="sb", along=at(0, 1, 0))
    for y in (0.55, 1.68):
        h.span((mid - 0.5, mid + 0.36), (y, y + 0.07), (bz - 0.09, bz - 0.075), IRON, "metal", drop="s")
    h.span((mid - 0.75, mid + 0.75), (2.08, 2.13), (bz - 0.11, bz), IRON, "metal", drop="s")
    crate(h, (bay[0] + 0.06, bay[0] + 0.5), (back + 0.02, back + 0.36), 0.24, 0.3)
    barrel(h, bay[1] - 0.25, back + 0.26, 0.24, 0.19, 0.52)
    h.lamp(mid, 2.1, back + 0.3, 0.6)
    h.lathe((mid, 2.12, back + 0.3), [(0.0, 0.0), (0.06, 0.03), (0.06, 0.1)], "ffffff", slot=GLOW, sides=8, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.lathe((mid, 2.17, back + 0.3), [(0.14, 0.0), (0.05, 0.06), (0.03, 0.1)], MARKET, "metal", sides=10)
    # ---- the windows
    for (a, w) in ups:
        r = w / 2
        h.window(a, front, w, (y0, y1), "lamp" if a else "cat", frame=shade(MARKET, 1.1), sash=WHITE, head="arch", casing=0.06, sill=False, bars=(1, 1), box="geranium" if a == 0 else "", shutters="")
        with h._placed(a, front, "south"):
            stone_arch(h, y1, r + 0.05, LIMESTONE)
            for way in (-1, 1):                                          # stone jambs, long and short
                for k in range(3):
                    out = 0.17 if k % 2 == 0 else 0.11
                    u = y0 + (y1 - y0) * k / 3
                    h.span(tuple(sorted((way * (r + 0.055), way * (r + 0.05 + out)))), (u + 0.008, u + (y1 - y0) / 3 - 0.008), (0.0, 0.05), shade(LIMESTONE, h.rng.uniform(0.95, 1.03)), "plaster", drop="n")
            h.span((-r - 0.26, r + 0.26), (y0 - 0.1, y0), (-0.06, 0.12), LIMESTONE, "plaster", bevel=0.016, drop="n")
    for wins, facing, place in ((east, "east", hx), (west, "west", -hx), (north, "north", back)):
        for a, w, u0, u1, kind in wins:
            h.window(a, place, w, (u0, u1), kind, facing=facing, frame=shade(MARKET, 1.1), sash=WHITE, head="flat", casing=0.055, sill=False, bars=(1, 1), shutters="")
            with h._placed(a, place, facing):
                h.span((-w / 2 - 0.16, w / 2 + 0.16), (u1 + 0.05, u1 + 0.25), (0.0, 0.05), LIMESTONE, "plaster", drop="n")
                h.plate([(-0.06, u1 + 0.045), (0.06, u1 + 0.045), (0.09, u1 + 0.29), (-0.09, u1 + 0.29)], 0.0, 0.08, shade(LIMESTONE, 1.04), "plaster")
                h.span((-w / 2 - 0.14, w / 2 + 0.14), (u0 - 0.1, u0), (-0.06, 0.1), LIMESTONE, "plaster", bevel=0.014, drop="n")
    for sx, sz in ((-hx, front), (hx, front)):
        quoins(h, sx, sz, (sign1 + 0.16, 4.5), (-1 if sx > 0 else 1, -1), LIMESTONE, 0.28)
    for sx in (-hx, hx):
        quoins(h, sx, back, (foot + 0.04, 4.5), (-1 if sx > 0 else 1, 1), LIMESTONE, 0.32, bevel=0.0)
    # ---- the cornice: a brick corbel, then a green pressed-metal one on brackets, its ends turned round the corners
    n = 23
    for k in range(n):
        x = -hx + 0.09 + k * (2 * hx - 0.18) / (n - 1)
        h.span((x - 0.055, x + 0.055), (4.46, 4.58), (front, front + 0.05), shade("b9462f", h.rng.uniform(0.86, 1.06)), "plaster", drop="nt")
    h.span((-hx - 0.02, hx + 0.02), (4.57, 4.63), (front, front + 0.075), LIMESTONE, "plaster", bevel=0.012, drop="n")
    h.span((-hx - 0.03, hx + 0.03), (4.63, 4.86), (front - 0.3, front + 0.06), MARKET, "trim", drop="n")
    for k in range(9):
        x = -hx + 0.14 + k * (2 * hx - 0.28) / 8
        h.plate([(front + 0.05, 4.86), (front + 0.05, 4.6), (front + 0.1, 4.6), (front + 0.15, 4.7), (front + 0.27, 4.78), (front + 0.27, 4.86)], x - 0.055, x + 0.055, shade(MARKET, 1.2), "trim", facing="east", back=True)
        if k < 8:
            m = x + (hx - 0.14) / 8
            h.lathe((m, 4.745, front + 0.06), [(0.075, 0.0), (0.06, 0.02), (0.0, 0.03)], GOLD, "plain", sides=7, axis="south")
    for (a, b, out) in ((4.86, 4.93, 0.29), (4.93, 5.02, 0.35)):
        h.span((-hx - out + 0.06, hx + out - 0.06), (a, b), (front - 0.34, front + out), shade(MARKET, 1.08 if b < 5 else 1.22), "trim", bevel=0.018, drop="n" if b < 5 else "n")
    # ---- the parapet: its round-topped middle with the year, stone caps, a ball on each corner
    ph, half = 5.42, 1.12
    rise = 0.42
    big = (half * half + rise * rise) / (2 * rise)
    cy, turn = ph + rise - big, math.asin(half / big)
    arc = [(big * math.sin(turn * (1 - k / 5)), cy + big * math.cos(turn * (1 - k / 5))) for k in range(11)]
    for z0_, z1_ in ((front - 0.24, front - 0.0), (front - 0.0, front - 0.24)):
        h.plate([(-half, 5.02), (half, 5.02), *arc], z0_, z1_, BRICK, "brick")
    h.arch((0.0, cy), big - 0.02, big + 0.11, front - 0.3, front + 0.07, LIMESTONE, "plaster", sides=10, start=math.pi / 2 - turn, end=math.pi / 2 + turn)
    for way in (-1, 1):
        xs = tuple(sorted((way * (half - 0.0), way * (half + 0.26))))
        h.span(xs, (5.02, 5.38), (front - 0.24, front), BRICK, "brick", drop="b")
        h.span((xs[0] - 0.04, xs[1] + 0.04), (5.38, 5.5), (front - 0.3, front + 0.06), LIMESTONE, "plaster", bevel=0.018)
        h.lathe((sum(xs) / 2, 5.5, front - 0.12), [(0.07, 0.0), (0.045, 0.04), (0.1, 0.1), (0.115, 0.17), (0.08, 0.25), (0.0, 0.33)], LIMESTONE, "plaster", sides=7)
        xs = tuple(sorted((way * (half + 0.26), way * (hx - 0.28))))
        h.span(xs, (5.02, 5.16), (front - 0.2, front - 0.02), BRICK, "brick", drop="b")
        h.span(xs, (5.16, 5.24), (front - 0.24, front + 0.03), LIMESTONE, "plaster", bevel=0.014, drop="ew")
        xs = tuple(sorted((way * (hx - 0.3), way * (hx + 0.02))))
        h.span(xs, (5.02, 5.4), (front - 0.3, front + 0.02), BRICK, "brick", drop="b")
        h.span((xs[0] - 0.045, xs[1] + 0.045), (5.4, 5.5), (front - 0.345, front + 0.065), LIMESTONE, "plaster", bevel=0.02)
        h.lathe((sum(xs) / 2, 5.5, front - 0.14), [(0.07, 0.0), (0.05, 0.04), (0.12, 0.1), (0.15, 0.2), (0.12, 0.3), (0.0, 0.37)], LIMESTONE, "plaster", sides=9)
    h.span((-0.46, 0.46), (5.12, 5.48), (front, front + 0.045), LIMESTONE, "plaster", bevel=0.02, drop="n")
    h.words("1901", (0.0, 5.3, front + 0.045), 0.31, "7a5a3a", 0.8)
    # ---- the other three sides' caps, the flat roof
    for (xs, zs) in (((-hx, hx), (back, back + 0.2)), ((-hx, -hx + 0.2), (back + 0.2, front - 0.3)), ((hx - 0.2, hx), (back + 0.2, front - 0.3))):
        h.span((xs[0] + 0.001, xs[1] - 0.001), (roof - 0.05, top), (zs[0] + 0.001, zs[1] - 0.001), BRICK, "brick", drop="b", origin=foot)
        h.span((xs[0] - 0.05, xs[1] + 0.05), (top, top + 0.09), (zs[0] - (0.05 if zs[0] < back + 0.1 else 0), zs[1] + 0.05), LIMESTONE, "plaster", bevel=0.018)
    h.span((-hx + 0.1, hx - 0.1), (roof - 0.02, roof), (back + 0.1, front - 0.1), "8d857c", "plaster", drop="nsewb")
    for k in range(4):
        z = back + 0.85 + k * 0.8
        h.span((-hx + 0.2, hx - 0.2), (roof, roof + 0.008), (z - 0.03, z + 0.03), "6b645d", "plain", drop="b")
    h.span((0.35, 1.05), (roof, roof + 0.24), (-0.3, 0.45), "b9b2a6", "metal", bevel=0.02, drop="b")
    h.span((0.42, 0.98), (roof + 0.24, roof + 0.27), (-0.23, 0.38), "8fb6c4", "metal", drop="b")
    # A brick chimney with two pots at the back.
    cx, cz = 2.3, back + 0.55
    h.span((cx - 0.26, cx + 0.26), (roof, 5.72), (cz - 0.22, cz + 0.22), BRICK, "brick", drop="tb")
    for g, y, tall, code, paint in ((0.045, 5.5, 0.08, BRICK, "brick"), (0.08, 5.58, 0.13, BRICK, "brick"), (0.05, 5.71, 0.06, LIMESTONE, "plaster")):
        h.span((cx - 0.26 - g, cx + 0.26 + g), (y, y + tall), (cz - 0.22 - g, cz + 0.22 + g), code, paint, bevel=0.014)
    for dx in (-0.12, 0.12):
        h.lathe((cx + dx, 5.77, cz), [(0.08, 0), (0.07, 0.2), (0.09, 0.22), (0.09, 0.27), (0.055, 0.27)], TERRACOTTA, "plaster", sides=8, soft=35)
    # ---- the water tank on its timber stand: the store's own shape against the sky
    tx, tz, tr, tb = -1.72, -0.5, 0.74, 5.52
    for dx in (-0.5, 0.5):
        for dz in (-0.5, 0.5):
            h.rod((tx + dx * 1.08, roof, tz + dz * 1.08), (tx + dx * 0.92, tb - 0.12, tz + dz * 0.92), 0.055, WOOD_DARK, "grain", square=True)
    for s in (-0.5, 0.5):
        h.rod((tx - 0.52, roof + 0.08, tz + s), (tx + 0.47, tb - 0.2, tz + s), 0.025, WOOD_DARK, "grain", square=True)
        h.rod((tx + 0.52, roof + 0.08, tz + s), (tx - 0.47, tb - 0.2, tz + s), 0.025, WOOD_DARK, "grain", square=True)
        h.rod((tx + s, roof + 0.08, tz - 0.52), (tx + s, tb - 0.2, tz + 0.47), 0.025, WOOD_DARK, "grain", square=True)
        h.span((tx - 0.72, tx + 0.72), (tb - 0.14, tb - 0.04), (tz + s - 0.06, tz + s + 0.06), WOOD_DARK, "grain", bevel=0.012)
    h.span((tx - 0.7, tx + 0.7), (tb - 0.05, tb + 0.01), (tz - 0.7, tz + 0.7), shade(WOOD, 0.85), "grain", bevel=0.01)
    staves = 16
    for k in range(staves):
        a0, a1 = 2 * math.pi * k / staves, 2 * math.pi * (k + 1) / staves
        bm = bmesh.new()
        quad = [bm.verts.new(at(tx + math.sin(a) * tr * g, tb + u, tz + math.cos(a) * tr * g)) for a, u, g in ((a0, 0.0, 1.0), (a1, 0.0, 1.0), (a1, 1.12, 0.94), (a0, 1.12, 0.94))]
        bm.faces.new(quad)
        bm.normal_update()
        if next(iter(bm.faces)).normal.dot(at(math.sin(a0), 0, math.cos(a0))) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        h.add(bm, shade("b9794a", h.rng.uniform(0.84, 1.08)), "grain", along=at(0, 1, 0))
    for u in (0.1, 0.5, 0.96):
        g = tr * (1.0 - 0.06 * u / 1.12)
        h.lathe((tx, tb + u, tz), [(g + 0.004, 0.0), (g + 0.016, 0.006), (g + 0.016, 0.04), (g, 0.046)], IRON, "metal", sides=16)
    cone = [(0.0, 0.62), (0.3, 0.4), (0.62, 0.14), (0.9, -0.03)]
    sides = 12
    for k in range(sides):                                               # the shingled hat, in flat facets
        a0, a1 = 2 * math.pi * k / sides, 2 * math.pi * (k + 1) / sides
        code = shade(SLATE, h.rng.uniform(0.92, 1.08))
        for (r0, u0), (r1, u1) in zip(cone, cone[1:]):
            bm = bmesh.new()
            pts = [(r1, a0, u1), (r1, a1, u1), (r0, a1, u0), (r0, a0, u0)] if r0 else [(r1, a0, u1), (r1, a1, u1), (0.0, 0.0, u0)]
            f = bm.faces.new([bm.verts.new(at(tx + math.sin(a) * r, tb + 1.14 + u, tz + math.cos(a) * r)) for r, a, u in pts])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
            h.add(bm, code, "shingle", origin=tb + 1.1)
    h.lathe((tx, tb + 1.08, tz), [(0.0, 0.02), (0.88, 0.02), (0.9, 0.035)], shade(WOOD, 0.8), "grain", sides=12)
    h.lathe((tx, tb + 1.7, tz), [(0.075, 0.0), (0.075, 0.07), (0.03, 0.1), (0.055, 0.17), (0.0, 0.3)], shade(MARKET, 1.2), "metal", sides=8)
    h.rod((tx + 0.3, roof, tz + 0.3), (tx + 0.3, tb, tz + 0.3), 0.045, IRON, "metal", sides=6)
    # ---- the shopfront: stone piers at the corners, green pilasters, a deep display window, the door set back
    zf = front
    for way in (-1, 1):
        xs = tuple(sorted((way * (hx + 0.03), way * (hx - 0.27))))
        h.span(xs, (0.0, sign0), (1.5, zf + 0.03), BRICK, "brick", drop="tbn", origin=foot)
        h.span((xs[0] - 0.02, xs[1] + 0.02), (0.0, foot + 0.04), (1.5, zf + 0.06), "f4ead6", "plaster", bevel=0.02, drop="bn")
        h.span((xs[0] - 0.02, xs[1] + 0.02), (sign0 - 0.2, sign0), (1.5, zf + 0.07), LIMESTONE, "plaster", bevel=0.02, drop="tn")
        h.span((xs[0] - 0.01, xs[1] + 0.01), (sign0, sign1), (1.5, zf + 0.02), BRICK, "brick", drop="tbn", origin=foot)
    lights = [(-hx + 0.27, d0 - 0.17, 3), (d1 + 0.17, hx - 0.27, 1)]
    for px in (d0 - 0.095, d1 + 0.095):                                  # fluted pilasters either side of the door
        h.span((px - 0.075, px + 0.075), (0.0, sign0), (wall - 0.08, zf + 0.05), shade(MARKET, 1.12), "trim", drop="tbn", along=at(0, 1, 0))
        h.span((px - 0.1, px + 0.1), (0.0, 0.24), (wall, zf + 0.09), shade(MARKET, 0.95), "trim", bevel=0.014, drop="bn")
        h.span((px - 0.1, px + 0.1), (2.3, sign0), (wall, zf + 0.09), shade(MARKET, 1.25), "trim", bevel=0.014, drop="tn")
        for dx in (-0.03, 0.03):
            h.span((px + dx - 0.012, px + dx + 0.012), (0.3, 2.24), (zf + 0.05, zf + 0.062), shade(MARKET, 1.35), "trim", drop="n")
    for x0, x1, parts in lights:
        zb = zf - 0.4
        h.span((x0, x1), (0.0, 0.6), (zf - 0.1, zf), MARKET, "trim", drop="tbnew")
        h.span((x0, x1), (0.0, 0.12), (zf, zf + 0.04), shade(MARKET, 0.8), "trim", drop="bnew")
        n = max(round((x1 - x0) / 0.62), 1)
        for k in range(n):
            a, b = x0 + (x1 - x0) * k / n + 0.06, x0 + (x1 - x0) * (k + 1) / n - 0.06
            h.span((a, b), (0.18, 0.54), (zf, zf + 0.018), shade(MARKET, 1.2), "trim", bevel=0.012, drop="n")
            h.span((a + 0.05, b - 0.05), (0.23, 0.49), (zf + 0.018, zf + 0.022), shade(MARKET, 0.86), "trim", drop="n")
        h.span((x0 - 0.02, x1 + 0.02), (0.58, 0.65), (zb, zf + 0.07), LIMESTONE, "plaster", bevel=0.014, drop="n")
        h.wall((x0, 0), (0.65, 1.98), (zb, zf), "f1e2c4", "grain", facing="east")
        h.wall((x1, 0), (0.65, 1.98), (zb, zf), "f1e2c4", "grain", facing="west")
        h.span((x0, x1), (1.92, 2.09), (zb, zf + 0.035), shade(MARKET, 0.92), "trim", bevel=0.012, drop="new")
        with h._placed(0.0, zb, "south"):
            for k in range(parts):
                a, b = x0 + (x1 - x0) * k / parts, x0 + (x1 - x0) * (k + 1) / parts
                h._pane((a, b), (0.65, 1.97), 0.004, "shop" if parts > 1 else "books", flip=k % 2 == 1)
        for k in range(1, parts):
            mx = x0 + (x1 - x0) * k / parts
            h.span((mx - 0.026, mx + 0.026), (0.65, 1.96), (zf - 0.05, zf + 0.012), shade(MARKET, 1.12), "trim", drop="tb")
        for y in (0.65,):
            h.span((x0, x1), (y, y + 0.05), (zf - 0.05, zf + 0.012), shade(MARKET, 1.12), "trim", drop="new")
        for a in (x0, x1):
            h.span((a - 0.03, a + 0.03), (0.65, 1.96), (zf - 0.05, zf + 0.012), shade(MARKET, 1.12), "trim", drop="tb")
        n = max(round((x1 - x0) / 0.38), 1)                              # the small lights over it
        with h._placed(0.0, zf, "south"):
            h._pane((x0, x1), (2.09, 2.44), -0.05, "hall")
        for k in range(1, n):
            mx = x0 + (x1 - x0) * k / n
            h.span((mx - 0.014, mx + 0.014), (2.09, 2.44), (zf - 0.05, zf - 0.01), shade(MARKET, 1.12), "trim", drop="ntb")
        h.span((x0, x1), (2.42, sign0), (zf - 0.06, zf + 0.03), shade(MARKET, 1.12), "trim", drop="tnew")
        h.lamp((x0 + x1) / 2 - (0.8 if parts > 1 else 0.0), 1.85, zf - 0.15, 0.5)
        if parts > 1:
            h.lamp((x0 + x1) / 2 + 0.8, 1.85, zf - 0.15, 0.5)
    # What it shows: sweets in jars, a train that runs round, Tamer Balls in a heap, packs of cards.
    s0, sz = 0.65, zf - 0.2
    for k, tint in enumerate(("d9579b", "ffd640", "7fc6e8", "f28c3c", "9be07a")):
        jx, tall = -2.62 + k * 0.17, (0.2, 0.26, 0.18, 0.24, 0.2)[k]
        h.lathe((jx, s0, sz + 0.05 * (k % 2)), [(0.07, 0), (0.07, tall * 0.8), (0.045, tall)], tint, "plaster", sides=8)
        h.lathe((jx, s0 + tall, sz + 0.05 * (k % 2)), [(0.056, 0), (0.056, 0.03), (0.0, 0.055)], "d8dfe2", "metal", sides=8)
    tx0 = -1.52
    h.span((tx0 - 0.06, tx0 + 1.26), (s0, s0 + 0.025), (sz - 0.06, sz + 0.1), WOOD_DARK, "grain", drop="b")
    for dz in (-0.015, 0.06):
        h.span((tx0 - 0.06, tx0 + 1.26), (s0 + 0.025, s0 + 0.035), (sz + dz - 0.006, sz + dz + 0.006), "aab4bb", "metal", drop="bew")
    tz_ = sz + 0.022
    h.lathe((tx0 + 0.06, s0 + 0.16, tz_), [(0.058, 0.0), (0.058, 0.25)], RED, "metal", sides=8, axis="east")
    h.span((tx0 + 0.26, tx0 + 0.42), (s0 + 0.08, s0 + 0.29), (tz_ - 0.065, tz_ + 0.065), RED, "trim", bevel=0.01)
    h.span((tx0 + 0.24, tx0 + 0.44), (s0 + 0.29, s0 + 0.315), (tz_ - 0.08, tz_ + 0.08), IRON, "metal")
    h.lathe((tx0 + 0.12, s0 + 0.2, tz_), [(0.02, 0), (0.02, 0.07), (0.036, 0.11)], IRON, "metal", sides=6)
    h.span((tx0 + 0.02, tx0 + 0.42), (s0 + 0.07, s0 + 0.1), (tz_ - 0.055, tz_ + 0.055), IRON, "metal")
    for k, (a, b, code) in enumerate(((0.48, 0.82, "3f8f63"), (0.87, 1.21, BUTTER))):
        h.span((tx0 + a, tx0 + b), (s0 + 0.08, s0 + 0.23), (tz_ - 0.06, tz_ + 0.06), code, "trim", bevel=0.01)
        h.span((tx0 + a - 0.01, tx0 + b + 0.01), (s0 + 0.23, s0 + 0.255), (tz_ - 0.07, tz_ + 0.07), WHITE, "trim", bevel=0.008)
    for a in (0.1, 0.2, 0.34, 0.54, 0.76, 0.93, 1.15):
        h.lathe((tx0 + a, s0 + 0.07, tz_ + 0.055), [(0.036, 0.0), (0.036, 0.016)], "2a2c30", "metal", sides=6, axis="south")

    r = 0.084
    for bx, by in ((0.06, 0.084), (0.24, 0.084), (0.42, 0.084), (0.15, 0.23), (0.33, 0.23), (0.24, 0.37)):
        for line, code in (([(0.0, -r), (r * 0.72, -r * 0.7), (r, -r * 0.12)], "2f6fe0"), ([(r * 1.04, -r * 0.16), (r * 1.04, r * 0.16)], BRASS), ([(r, r * 0.12), (r * 0.72, r * 0.7), (0.0, r)], "58a8ff")):
            h.lathe((bx, s0 + by, sz), line, code, "plain", sides=7)
    for k, code in enumerate(("e2533f", "3f7cc0", "f2c85b")):
        with h.moved(2.36 + 0.13 * k, s0, sz + 0.04 * k), h.tilted(12, (0, 0, 0)):
            h.span((-0.055, 0.055), (0.0, 0.17), (-0.012, 0.012), code, "plaster", bevel=0.006)
            h.span((-0.035, 0.035), (0.05, 0.12), (0.012, 0.015), "fff6e0", "plain", drop="n")
    # The set-back door: panelled sides, a lit light over it, a stone floor.
    h.span((d0 - 0.02, d1 + 0.02), (0.0, 0.03), (wall + 0.002, c["footprint"][2] / 2), LIMESTONE, "plaster", drop="nb")
    for a, b in ((d0 - 0.03, d0), (d1, d1 + 0.03)):
        h.span((a, b), (0.0, 2.1), (wall - 0.09, wall + 0.02), shade(MARKET, 1.25), "trim", drop="nb")
    h.span((d0 - 0.03, d1 + 0.03), (2.09, 2.15), (wall - 0.09, wall + 0.03), shade(MARKET, 1.25), "trim", drop="n")
    with h._placed(c["door_x"], wall, "south"):
        h._pane((-c["half"], c["half"]), (2.15, 2.46), -0.03, "hall")
        for k in (-1, 1):
            h.span((k * 0.18 - 0.013, k * 0.18 + 0.013), (2.15, 2.46), (-0.03, 0.0), shade(MARKET, 1.25), "trim", drop="ntb")
    h.span((d0 - 0.02, d1 + 0.02), (2.44, sign0), (wall - 0.09, zf + 0.03), shade(MARKET, 0.9), "trim", drop="tn")
    h.hall(c["door_x"], c["half"], wall, c["hall"], 2.2, DOOR_THICK)
    for x in (d0 - 0.095, d1 + 0.095):
        lantern(h, x, 1.86, zf + 0.06, 0.95)
    # A brass bell on a curled bracket over the door.
    bx, bz = d1 - 0.16, wall + 0.16
    h.rod((bx, 2.42, wall + 0.02), (bx, 2.42, bz), 0.012, IRON, "metal", sides=5)
    h.rod((bx, 2.42, bz), (bx, 2.36, bz), 0.012, IRON, "metal", sides=5)
    h.lathe((bx, 2.2, bz), [(0.085, 0.0), (0.06, 0.04), (0.05, 0.1), (0.03, 0.15), (0.0, 0.17)], BRASS, "metal", sides=10)
    h.ball((bx, 2.19, bz), 0.02, BRASS, "metal", sides=6)
    # ---- the name over it, on a green board with gold letters, lit by two bent lamps
    h.span((-hx + 0.24, hx - 0.24), (sign0, sign1), (zf - 0.1, zf + 0.03), shade(MARKET, 1.05), "trim", drop="tbnew")
    h.span((-hx + 0.38, hx - 0.38), (sign0 + 0.06, sign1 - 0.05), (zf + 0.03, zf + 0.06), GOLD, "trim", bevel=0.012, drop="n")
    h.span((-hx + 0.41, hx - 0.41), (sign0 + 0.09, sign1 - 0.08), (zf + 0.06, zf + 0.066), "245540", "grain", drop="n")
    h.words("Depot Store", (0.0, (sign0 + sign1) / 2 - 0.005, zf + 0.066), 0.37, GOLD, 4.2)
    h.span((-hx - 0.06, hx + 0.06), (sign1, sign1 + 0.06), (zf - 0.02, zf + 0.1), LIMESTONE, "plaster", bevel=0.014, drop="n")
    h.span((-hx - 0.1, hx + 0.1), (sign1 + 0.06, sign1 + 0.13), (zf - 0.02, zf + 0.16), shade(LIMESTONE, 1.03), "plaster", bevel=0.018, drop="n")
    for lx in (-1.02, 1.02):
        gooseneck(h, lx, sign1 + 0.17, zf + 0.02, shade(MARKET, 1.2), 0.46)
    awning(h, (-hx + 0.16, hx - 0.16), 2.5, zf + 0.05, 0.98, 0.36, (shade(MARKET, 1.25), "f6eed8"), 13)
    balls_sign(h, 1.02, 3.72, front)
    # ---- the west wall's old painted sign, a tin sign on the east, rain pipes, an ivy at the back
    h.span((-hx - 0.014, -hx), (2.98, 4.28), (-1.62, 1.5), "7e9c86", "plaster", drop="etb")
    for a, b in ((3.04, 3.07), (4.19, 4.22)):
        h.span((-hx - 0.02, -hx - 0.014), (a, b), (-1.54, 1.42), "efe2c4", "plain", drop="etb")
    h.words("GOODS", (-hx - 0.014, 3.76, -0.06), 0.72, "f6ead0", 2.5, facing="west")
    h.words("Toys and treats", (-hx - 0.014, 3.27, -0.06), 0.27, "f6ead0", 2.5, facing="west")
    downpipe(h, back + 0.42, hx, 4.4, "east")
    downpipe(h, -2.78, back, 4.4, "north")
    # ---- by the shopfront: apples in a crate, a churn, and what grows along its foot
    crate(h, (-2.62, -2.12), (zf + 0.05, zf + 0.25), 0.0, 0.3, "d8412f")
    crate(h, (-2.06, -1.62), (zf + 0.05, zf + 0.25), 0.0, 0.2, "f2b33c")
    h.lathe((2.6, 0.0, zf + 0.16), [(0.1, 0.0), (0.105, 0.26), (0.05, 0.36), (0.065, 0.42), (0.065, 0.46), (0.0, 0.47)], "c3ccd0", "metal", sides=10)
    h.bush((2.6, 0.42, zf + 0.16), 0.16, "daisy", cards=4)
    h.vine([(-hx, 0.1, -1.75), (-hx, 0.9, -1.7), (-hx, 1.8, -1.55), (-hx, 2.6, -1.5)], ("ivy", "ivy", "bush2"), (0.6, 0.26), facing=-90, spread=0.2, out=0.014, gap=0.15, lift=0.012)
    h.vine([(-hx, 0.1, -1.1), (-hx, 0.7, -1.0), (-hx, 1.3, -0.92)], ("ivy",), (0.46, 0.22), facing=-90, spread=0.14, out=0.014, gap=0.16, lift=0.012)
    side = hx + 0.09
    h.tufts((back + 0.1, front - 0.2), side, along="z", way=1, kinds=("tuft", "hosta", "sprig"), gap=0.27)
    h.tufts((back + 0.1, front - 0.2), -side, along="z", way=-1, kinds=("tuft", "hosta", "lavender"), gap=0.27)
    h.vine([(bay[0] - 0.12, 0.1, back), (bay[0] - 0.2, 1.0, back), (bay[0] - 0.45, 1.9, back), (bay[0] - 0.35, 2.75, back), (bay[0] + 0.5, 2.8, back), (bay[1] - 0.2, 2.72, back)], ("ivy", "ivy", "bush2", "rose"), (0.55, 0.28), facing=180, spread=0.16,
           out=0.02, gap=0.16, lift=0.02)
    h.tufts((-hx, bay[0]), back - 0.08, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.24))
    for z, kind, r in ((-0.2, "hydrangea", 0.24), (1.35, "bush", 0.2)):
        h.bush((hx + 0.12, -0.03, z), r, kind, cards=4, half="w")
    # ---- the door
    h.part = DOOR
    w, t = 2 * c["half"], DOOR_THICK
    code = shade(MARKET, 1.18)
    with h.moved(d0, 0.0, wall - DOOR_THICK):
        h.span((0, w), (0, DOOR_TALL), (0, t), code, "trim", along=at(0, 1, 0))
        for a, b in ((0.0, 0.12), (w - 0.12, w)):
            h.span((a, b), (0, DOOR_TALL), (t, t + 0.018), shade(code, 1.12), "trim", bevel=0.006, drop="nb")
        for a, b in ((0.0, 0.2), (0.74, 0.88), (DOOR_TALL - 0.13, DOOR_TALL)):
            h.span((0.12, w - 0.12), (a, b), (t, t + 0.018), shade(code, 1.12), "trim", drop="new")
        h.span((0.16, w - 0.16), (0.24, 0.7), (t, t + 0.014), shade(code, 0.88), "trim", bevel=0.014, drop="n")
        with h.moved(w / 2, 0, t):
            h._pane((-w / 2 + 0.12, w / 2 - 0.12), (0.88, DOOR_TALL - 0.13), 0.004, "hall")
        h.span((w / 2 - 0.2, w / 2 + 0.2), (1.34, 1.56), (t + 0.01, t + 0.024), "fff6e0", "plain", bevel=0.006, drop="n")
        h.words("Open", (w / 2, 1.445, t + 0.024), 0.17, "c03a2c", 0.36)
        for sx in (-0.12, 0.12):
            h.rod((w / 2 + sx, 1.56, t + 0.016), (w / 2, 1.72, t + 0.016), 0.005, IRON, "metal", sides=3)
        h.span((0.12, w - 0.12), (0.98, 1.04), (t + 0.03, t + 0.05), BRASS, "metal", bevel=0.008)
        for a in (0.16, w - 0.16):
            h.span((a - 0.02, a + 0.02), (0.99, 1.03), (t, t + 0.03), BRASS, "metal", drop="ns")
        h.span((0.02, w - 0.02), (0.02, 0.17), (t + 0.018, t + 0.023), BRASS, "metal", drop="n")
    h.part = 0
    return h


# ================================================================ Mountain Clinic (medical)
VERDIGRIS = "74bdae"
CLINIC_BLUE = "3f7cc0"
CLINIC_WHITE = "f6f3ea"
FIELD = "fbf4ea"


def seams(h: House, run: tuple, n: int, line: list, thick: float, code: str, along: str = "x", high: float = 0.035, wide: float = 0.014) -> None:
    """The standing seams of a metal roof side made with House.slope: `n` ribs across `run`, down the same `line`."""
    put = (lambda a, o, u: at(a, u, o)) if along == "x" else (lambda a, o, u: at(o, u, a))
    bm = bmesh.new()
    for k in range(n):
        a = run[0] + (run[1] - run[0]) * (k + 0.5) / n
        rows = [[bm.verts.new(put(a + d, o, u + thick + up)) for d, up in ((-wide, -0.01), (-wide * 0.6, high), (wide * 0.6, high), (wide, -0.01))] for o, u in line]
        for p, q in zip(rows, rows[1:]):
            for j in range(3):
                f = bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
                f.normal_update()
                out = (p[j].co + p[j + 1].co) / 2 - (p[0].co + p[3].co) / 2
                if f.normal.dot(out + at(0, 0.001, 0)) < 0:
                    f.normal_flip()
        f = bm.faces.new(rows[-1])
        f.normal_update()
        if f.normal.dot(rows[-1][0].co - rows[0][0].co) < 0:
            f.normal_flip()
    h.add(bm, code, "metal", soft=30.0, along=put(0, 1, 0) - put(0, 0, 0))


def heart(h: House, x: float, y: float, size: float, z0: float, z1: float, code: str, bevel: float = 0.0, lit: bool = False) -> None:
    """A heart facing south, `size` wide, its middle at (x, y). `lit`: it shines at night."""
    pts = []
    for k in range(20):
        a = 2 * math.pi * (k + 0.5) / 20
        pts.append((x + size / 32 * 16 * math.sin(a) ** 3, y + size / 32 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a) + 2.5)))
    if lit:
        h.plate(pts, z0, z1, "ffffff", slot=GLOW, uv=lambda _f, _l: pane_uv("cat", 0.42, 0.21))
    else:
        h.plate(pts, z0, z1, code, "plain", bevel=bevel)


def mountain_clinic() -> House:
    """The medical house: white boards on a field-stone foot, a green metal roof that kicks out at its eaves, a steep gable over
    the door with the lit heart in it, a lantern on the ridge that shines over the town at night."""
    c = CONTRACT["mountain-clinic"]
    h = House("MountainClinic", seed=14)
    hx, back, front, wall = 2.6, -2.9, 2.0, c["wall"]
    foot, eave, apex, mid = 0.44, 3.0, 4.75, (-2.9 + 2.0) / 2
    bx, beave, bapex = 1.12, 3.1, 4.5                                    # the door's own gable, out to the door wall
    d0, d1 = -c["half"], c["half"]
    sky = "bfdde6"
    fronts = [(-1.86, 0.62, 1.12, 2.16, "lamp"), (1.86, 0.62, 1.12, 2.16, "plant")]
    sides = {"east": [(-1.75, 0.86, 1.05, 2.12, "cafe"), (0.8, 0.86, 1.05, 2.12, "books")], "west": [(-1.75, 0.86, 1.05, 2.12, "plant"), (0.8, 0.86, 1.05, 2.12, "cat")]}
    north = [(-1.7, 0.8, 1.05, 2.12, "cafe"), (-0.1, 0.8, 1.05, 2.12, "lamp")]
    lights = [(-0.86, 0.24, 0.8, 2.06, "plant"), (0.86, 0.24, 0.8, 2.06, "plant")]

    def holes(windows: list) -> list:
        return [(a - w / 2, a + w / 2, u0, u1) for a, w, u0, u1, _k in windows]
    # ---- the foot of round stones, a cap on it
    for run, place, facing in (((-hx - 0.05, -bx + 0.02), front + 0.05, "south"), ((bx - 0.02, hx + 0.05), front + 0.05, "south"), ((-hx - 0.05, 0.76), back - 0.05, "north"), ((1.76, hx + 0.05), back - 0.05, "north"),
                               ((-bx - 0.05, d0 - 0.1), wall + 0.04, "south"), ((d1 + 0.1, bx + 0.05), wall + 0.04, "south")):
        h.wall(run, (0.0, foot), (place, 0), FIELD, "stone", facing=facing)
        zs = (place - 0.06, place + 0.012) if facing == "south" else (place - 0.012, place + 0.06)
        h.span(run, (foot - 0.035, foot + 0.03), zs, "e9dfca", "plaster", bevel=0.012, drop="b")
    for facing, place, run in (("east", hx + 0.05, (back - 0.05, front + 0.05)), ("west", -hx - 0.05, (back - 0.05, front + 0.05)), ("east", bx + 0.05, (front, wall + 0.04)), ("west", -bx - 0.05, (front, wall + 0.04))):
        way = 1 if facing == "east" else -1
        h.wall((place, 0), (0.0, foot), run, FIELD, "stone", facing=facing)
        h.span(tuple(sorted((place - way * 0.06, place + way * 0.012))), (foot - 0.035, foot + 0.03), (run[0], run[1]), "e9dfca", "plaster", bevel=0.012, drop="b")
    # ---- the boarded walls
    h.wall((-hx, -bx), (foot, eave), (front, 0), CLINIC_WHITE, "siding", holes(fronts[:1]))
    h.wall((bx, hx), (foot, eave), (front, 0), CLINIC_WHITE, "siding", holes(fronts[1:]))
    door_top = 2.42
    h.wall((-bx, bx), (foot, beave), (wall, 0), CLINIC_WHITE, "siding", holes(lights) + [(d0 - 0.05, d1 + 0.05, foot, door_top)])
    h.wall((-bx, bx), (beave, beave + 0.001), (wall + 0.02, 0), sky, "scale", gable=bapex)
    door = (0.86, 1.66)                                                  # the back door
    h.wall((-hx, hx), (0.0, eave), (back, 0), CLINIC_WHITE, "siding", holes(north), facing="north", origin=foot)
    for facing, place, way in (("east", hx, 1), ("west", -hx, -1)):
        h.wall((place, 0), (foot, eave), (back, front), CLINIC_WHITE, "siding", holes(sides[facing]), facing=facing)
        h.wall((place + way * 0.02, 0), (eave, eave + 0.001), (back, front), sky, "scale", facing=facing, gable=apex)
        h.wall((way * bx, 0), (foot, beave), (front, wall), CLINIC_WHITE, "siding", facing=facing)
        for g, (u0, u1) in ((0.075, (eave - 0.1, eave + 0.06)), (0.11, (eave + 0.06, eave + 0.1))):
            h.span(tuple(sorted((place, place + way * g))), (u0, u1), (back - 0.04, front + 0.04), WHITE, bevel=0.014, drop="w" if way > 0 else "e")
        h.round_window(mid, place + way * 0.02, 3.78, 0.29, "lamp" if way > 0 else "hall", facing=facing)
    h.span((-bx - 0.05, bx + 0.05), (beave - 0.12, beave + 0.02), (wall, wall + 0.07), WHITE, bevel=0.014, drop="n")
    h.hall(0.0, c["half"], wall, c["hall"], 2.2, DOOR_THICK)
    for sx in (-1, 1):                                                   # corner boards
        for x, z, sz, top in ((sx * hx, front, 1, eave), (sx * hx, back, -1, eave), (sx * bx, wall, 1, beave - 0.1)):
            xs = tuple(sorted((x - sx * 0.1, x + sx * 0.035)))
            zs = tuple(sorted((z - sz * 0.1, z + sz * 0.035)))
            h.span(xs, (foot + 0.02, top), zs, WHITE, bevel=0.014, drop="tb")
    # ---- windows, blue shutters
    for a, w, u0, u1, kind in fronts:
        h.window(a, front, w, (u0, u1), kind, shutters=CLINIC_BLUE, head="cap", casing=0.085, box="geranium" if a > 0 else "")
    for facing, place in (("east", hx), ("west", -hx)):
        for a, w, u0, u1, kind in sides[facing]:
            h.window(a, place, w, (u0, u1), kind, facing=facing, shutters=CLINIC_BLUE, head="peak" if a > 0 else "cap", casing=0.09)
    for a, w, u0, u1, kind in north:
        h.window(a, back, w, (u0, u1), kind, facing="north", head="cap", casing=0.09)
    for a, w, u0, u1, kind in lights:
        h.window(a, wall, w, (u0, u1), kind, head="flat", casing=0.05, bars=(0, 2), sill=False)
    # ---- the back door, a small hood over it
    dm = sum(door) / 2
    with h._placed(dm, back, "north"):
        half = (door[1] - door[0]) / 2
        h.span((-half, half), (0.03, 2.05), (-0.01, 0.045), CLINIC_BLUE, "trim", drop="n", along=at(0, 1, 0))
        for (a, b), (u0, u1) in (((-0.28, -0.04), (0.25, 0.95)), ((0.04, 0.28), (0.25, 0.95))):
            h.span((a, b), (u0, u1), (0.045, 0.058), shade(CLINIC_BLUE, 1.12), "trim", bevel=0.01, drop="n")
        h._pane((-0.27, 0.27), (1.12, 1.88), 0.049, "cafe")
        h.span((-0.013, 0.013), (1.12, 1.88), (0.048, 0.064), shade(CLINIC_BLUE, 1.12), "trim", drop="ntb")
        h.ball((0.32, 1.02, 0.08), 0.03, BRASS, "metal", sides=6)
        for sx in (-1, 1):
            h.span(tuple(sorted((sx * half, sx * (half + 0.1)))), (0.03, 2.05), (0.0, 0.06), WHITE, bevel=0.012, drop="n")
        h.span((-half - 0.12, half + 0.12), (2.05, 2.17), (0.0, 0.07), WHITE, bevel=0.012, drop="n")
        h.span((-half - 0.05, half + 0.05), (0.0, 0.05), (0.0, 0.13), "e0d6c2", "plaster", bevel=0.01, drop="nb")
        for sx in (-0.42, 0.42):
            h.rod((sx, 1.95, 0.01), (sx, 2.24, 0.36), 0.026, WHITE, "trim", square=True)
    h.slab([(door[0] - 0.22, 2.24, back - 0.48), (door[1] + 0.22, 2.24, back - 0.48), (door[1] + 0.22, 2.46, back), (door[0] - 0.22, 2.46, back)], 0.05, VERDIGRIS, "metal", along=at(1, 0, 0))
    lantern_on(h, door[0] - 0.24, 1.86, back, "north", 0.9)
    # ---- the roofs: standing-seam metal, thick, kicked out at the eaves; the door's gable runs back into the main one
    main_line = [(0.0, apex + 0.03), (1.7, 3.58), (2.2, 3.25), (2.52, 3.075), (2.8, 2.95), (3.0, 2.885)]
    run = (-hx - 0.36, hx + 0.36)
    for way in (1, -1):
        line = [(mid + way * o, u) for o, u in main_line]
        h.slope(run, line, VERDIGRIS, "metal", 0.11, along="x", under="e8e2d2", lip=False, steps=2)
        seams(h, run, 13, line, 0.11, shade(VERDIGRIS, 0.9))
        for k in range(9):                                               # rafter tails
            x = -hx + 0.12 + k * (2 * hx - 0.24) / 8
            if way > 0 and abs(x) < bx + 0.35:
                continue
            h.rod((x, 2.985, mid + way * 2.55), (x, 2.865, mid + way * 2.93), 0.036, WHITE, "trim", square=True, wide=0.03)
    for facing, place in (("east", hx), ("west", -hx)):
        with h._placed(mid, place, facing):
            h.fascia(main_line, 0.125, 0.325, 0.39, WHITE, low=0.08)
            h.fascia(main_line[:4], 0.03, -0.02, 0.055, WHITE, low=0.13)    # a board along the wall's top, under the roof
    for place, way in ((front, 1), (back, -1)):
        h.span((-hx, hx), (eave - 0.1, eave + 0.16), tuple(sorted((place - way * 0.02, place + way * 0.045))), WHITE, drop="n" if way > 0 else "s")
    h.ridge((run[0], -0.5), mid, apex + 0.165, shade(VERDIGRIS, 0.86), along="x", wide=0.13, drop=0.085)
    h.ridge((0.5, run[1]), mid, apex + 0.165, shade(VERDIGRIS, 0.86), along="x", wide=0.13, drop=0.085)
    bay_line = [(0.0, bapex + 0.05), (0.7, 3.68), (1.0, 3.32), (1.24, 3.08), (1.44, 2.96)]
    brun = (0.1, wall + 0.36)
    for way in (1, -1):
        line = [(way * o, u) for o, u in bay_line]
        h.slope(brun, line, VERDIGRIS, "metal", 0.1, along="z", under="e8e2d2", lip=False, steps=1)
        seams(h, (0.9, wall + 0.34), 6, line, 0.1, shade(VERDIGRIS, 0.9), along="z")
    h.fascia(bay_line[:4], 0.03, wall - 0.02, wall + 0.06, WHITE, low=0.12)
    h.fascia(bay_line, 0.115, brun[1] - 0.03, brun[1] + 0.035, WHITE, low=0.08)
    h.ridge((0.3, brun[1] + 0.03), 0.0, bapex + 0.175, shade(VERDIGRIS, 0.86), along="z", wide=0.12, drop=0.09)
    z = brun[1] + 0.0
    h.rod((-0.42, 4.14, z), (0.42, 4.14, z), 0.032, WHITE, "trim", square=True, wide=0.026)
    h.lathe((0.0, 4.0, z), [(0.0, 0.0), (0.04, 0.04), (0.022, 0.09), (0.044, 0.14), (0.044, 0.24), (0.026, 0.28), (0.026, 0.5)], WHITE, sides=8)
    h.lathe((0.0, bapex + 0.14, z), [(0.055, 0.0), (0.055, 0.08), (0.028, 0.11), (0.07, 0.19), (0.045, 0.25), (0.0, 0.38)], WHITE, sides=8)
    # ---- the round sign in the gable: a lit heart with a green leaf on a blue disc
    sy, sz = 3.6, wall + 0.03
    h.lathe((0.0, sy, sz), [(0.44, 0.0), (0.44, 0.055), (0.41, 0.075), (0.36, 0.075)], WHITE, "trim", sides=24, axis="south")
    h.lathe((0.0, sy, sz + 0.06), [(0.375, 0.0), (0.375, 0.022)], CLINIC_BLUE, "plain", sides=24, axis="south")
    heart(h, 0.0, sy - 0.02, 0.56, sz + 0.075, sz + 0.09, WHITE, lit=True)
    heart(h, 0.0, sy - 0.015, 0.47, sz + 0.09, sz + 0.115, "ffffff", bevel=0.01)
    h.plate([(0.06, sy + 0.17), (0.12, sy + 0.27), (0.21, sy + 0.32), (0.3, sy + 0.31), (0.27, sy + 0.23), (0.19, sy + 0.17)], sz + 0.1, sz + 0.13, "7ccf5c", "plain", bevel=0.008)
    # ---- the name over the door, a round-topped metal hood on brackets, lanterns, a lit light over the door
    h.sign("Clinic", (0.0, 2.88, wall), 1.24, 0.34, CLINIC_BLUE, "ffffff", WHITE, deep=0.09, size=0.31)
    out, big, cy = 0.82, 1.57, 1.0
    turn = math.asin(0.96 / big)
    h.arch((0.0, cy), big - 0.05, big, wall, wall + out, VERDIGRIS, "metal", sides=8, start=math.pi / 2 - turn, end=math.pi / 2 + turn)
    h.arch((0.0, cy), big - 0.1, big - 0.05, wall, wall + out - 0.03, "eef0ea", "trim", sides=8, start=math.pi / 2 - turn, end=math.pi / 2 + turn)
    h.arch((0.0, cy), big - 0.13, big + 0.025, wall + out - 0.03, wall + out + 0.03, WHITE, "trim", sides=8, start=math.pi / 2 - turn - 0.01, end=math.pi / 2 + turn + 0.01)
    for k in range(5):
        a = turn * 0.8 * (k - 2) / 2
        h.rod((math.sin(a) * big, cy + math.cos(a) * big, wall), (math.sin(a) * big, cy + math.cos(a) * big, wall + out - 0.03), 0.018, shade(VERDIGRIS, 0.9), "metal", sides=4)
    by = cy + math.cos(turn) * big - 0.1
    for sx in (-0.86, 0.86):
        h.plate([(wall, by), (wall, by - 0.44), (wall + 0.05, by - 0.42), (wall + 0.1, by - 0.27), (wall + 0.27, by - 0.14), (wall + 0.6, by - 0.08), (wall + 0.7, by)], sx - 0.035, sx + 0.035, WHITE, facing="east", back=True)
        h.span((sx - 0.05, sx + 0.05), (by - 0.52, by + 0.02), (wall, wall + 0.05), WHITE, bevel=0.012, drop="n")
    h.lathe((0.0, cy + big - 0.17, wall + 0.42), [(0.0, 0.0), (0.09, 0.02), (0.11, 0.07)], "ffffff", slot=GLOW, sides=10, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.lathe((0.0, cy + big - 0.12, wall + 0.42), [(0.14, 0.0), (0.13, 0.03)], IRON, "metal", sides=10)
    h.lamp(0.0, cy + big - 0.24, wall + 0.42, 1.1)
    for a, b in ((d0 - 0.11, d0), (d1, d1 + 0.11)):
        h.span((a, b), (0.0, 2.42), (wall - 0.1, wall + 0.05), WHITE, bevel=0.012, drop="nb")
    h.span((d0 - 0.11, d1 + 0.11), (2.09, 2.16), (wall - 0.1, wall + 0.06), WHITE, bevel=0.012, drop="n")
    with h._placed(0.0, wall, "south"):
        h._pane((d0, d1), (2.16, 2.42), -0.03, "hall")
        for k in (-1, 0, 1):
            h.span((k * 0.27 - 0.012, k * 0.27 + 0.012), (2.16, 2.42), (-0.03, 0.0), WHITE, drop="ntb")
    h.span((d0 - 0.11, d1 + 0.11), (2.4, 2.47), (wall - 0.05, wall + 0.055), WHITE, bevel=0.012, drop="n")
    h.span((d0 - 0.12, d1 + 0.12), (0.0, 0.03), (wall + 0.002, c["footprint"][2] / 2 + 0.2), "d9d4c8", "plaster", drop="nb")
    # ---- the lantern on the ridge: arched lit windows on four sides, a bell-shaped metal hat
    q, y0 = 0.42, apex - 0.18
    h.span((-q - 0.07, q + 0.07), (y0 - 0.2, y0 + 0.42), (mid - q - 0.07, mid + q + 0.07), CLINIC_WHITE, "siding", drop="tb", origin=y0)
    h.span((-q - 0.12, q + 0.12), (y0 + 0.42, y0 + 0.5), (mid - q - 0.12, mid + q + 0.12), WHITE, bevel=0.018, drop="b")
    top = y0 + 1.2
    for facing, a, place in (("south", 0.0, mid + q), ("north", 0.0, mid - q), ("east", mid, q), ("west", mid, -q)):
        run_ = (-q, q) if facing in ("south", "north") else (mid - q, mid + q)
        r = 0.2
        if facing in ("south", "north"):
            h.wall(run_, (y0 + 0.5, top), (place, 0), CLINIC_WHITE, "trim", [(a - r, a + r, y0 + 0.56, y0 + 0.9 + r)], facing=facing, reveal=0.0)
        else:
            h.wall((place, 0), (y0 + 0.5, top), run_, CLINIC_WHITE, "trim", [(a - r, a + r, y0 + 0.56, y0 + 0.9 + r)], facing=facing, reveal=0.0)
        with h._placed(a, place, facing):
            h._pane((-r, r), (y0 + 0.56, y0 + 0.9), -0.03, "hall", True)
            h.span((-0.012, 0.012), (y0 + 0.56, y0 + 0.9 + r), (-0.03, 0.0), WHITE, drop="ntb")
            h.span((-r, r), (y0 + 0.888, y0 + 0.912), (-0.03, 0.0), WHITE, drop="new")
            h.arch((0, y0 + 0.9), r - 0.005, r + 0.09, -0.04, 0.025, WHITE, sides=6)
            for sx in (-1, 1):
                h.span(tuple(sorted((sx * (r - 0.005), sx * (r + 0.07)))), (y0 + 0.5, y0 + 0.9), (-0.04, 0.025), WHITE, drop="ntb")
    for sx in (-1, 1):
        for sz_ in (-1, 1):
            h.span(tuple(sorted((sx * (q - 0.07), sx * (q + 0.03)))), (y0 + 0.5, top), tuple(sorted((mid + sz_ * (q - 0.07), mid + sz_ * (q + 0.03)))), WHITE, bevel=0.014, drop="tb")
    for g, u0, u1 in ((0.07, top, top + 0.06), (0.14, top + 0.06, top + 0.12)):
        h.span((-q - g, q + g), (u0, u1), (mid - q - g, mid + q + g), WHITE, bevel=0.018)
    hat = [(0.86, top + 0.11), (0.7, top + 0.17), (0.44, top + 0.32), (0.26, top + 0.52), (0.13, top + 0.72), (0.1, top + 0.76)]
    h.lathe((0.0, 0.0, mid), hat, VERDIGRIS, "metal", sides=4, soft=40)
    h.lathe((0.0, top + 0.74, mid), [(0.09, 0.0), (0.09, 0.05), (0.04, 0.08), (0.075, 0.14), (0.04, 0.2), (0.03, 0.24)], BRASS, "metal", sides=8)
    # ---- a stone chimney at the back
    cx, cz = -1.55, -1.55
    h.span((cx - 0.3, cx + 0.3), (3.4, 5.2), (cz - 0.26, cz + 0.26), FIELD, "stone", drop="tb")
    for g, u0, u1, code in ((0.05, 5.16, 5.24, "d8ccb6"), (0.09, 5.24, 5.36, "e9dfca")):
        h.span((cx - 0.3 - g, cx + 0.3 + g), (u0, u1), (cz - 0.26 - g, cz + 0.26 + g), code, "plaster", bevel=0.02)
    for dx in (-0.13, 0.13):
        h.lathe((cx + dx, 5.36, cz), [(0.09, 0), (0.075, 0.2), (0.1, 0.22), (0.1, 0.28), (0.06, 0.28)], TERRACOTTA, "plaster", sides=8, soft=35)
    h.span((cx - 0.33, cx + 0.33), (3.96, 4.26), (cz - 0.29, cz + 0.29), "8e9aa2", "metal", bevel=0.01, drop="b")
    # ---- west of the door: the bench with a folded blanket, a fern; east: a bed of healing herbs with its sign
    bz = front + 0.12
    for k in range(3):
        h.span((-2.42, -1.42), (0.42, 0.45), (bz + 0.04 + 0.14 * k, bz + 0.165 + 0.14 * k), shade(WOOD, 1 + 0.06 * (k % 2)), "grain", bevel=0.008)
    for k in range(2):
        h.span((-2.42, -1.42), (0.58 + 0.15 * k, 0.7 + 0.15 * k), (bz + 0.0 - 0.015 * k, bz + 0.03 - 0.015 * k), WOOD, "grain", bevel=0.008)
    for lx in (-2.34, -1.5):
        h.span((lx - 0.03, lx + 0.03), (0.0, 0.42), (bz + 0.02, bz + 0.07), IRON, "metal", drop="b")
        h.span((lx - 0.03, lx + 0.03), (0.0, 0.42), (bz + 0.38, bz + 0.43), IRON, "metal", drop="b")
        h.rod((lx, 0.42, bz + 0.03), (lx, 0.88, bz - 0.02), 0.022, IRON, "metal", square=True)
        h.span((lx - 0.03, lx + 0.03), (0.62, 0.65), (bz + 0.0, bz + 0.42), IRON, "metal")
        h.rod((lx, 0.42, bz + 0.4), (lx, 0.63, bz + 0.4), 0.018, IRON, "metal", sides=5)
    for k, code in enumerate(("cf4a3c", "f6eedc", "cf4a3c", "f6eedc")):
        h.span((-2.3 + 0.08 * k, -2.22 + 0.08 * k), (0.45, 0.5), (bz + 0.06, bz + 0.42), code, "plaster", drop="bew")
    pot(h, -1.3, front + 0.62, 0.0, 1.15, TERRACOTTA, "fern", cards=6)
    h.span((1.36, 2.6), (0.0, 0.3), (front + 0.36, front + 0.9), FIELD, "block", bevel=0.015, drop="bt")
    h.span((1.33, 2.63), (0.28, 0.34), (front + 0.33, front + 0.93), "e9dfca", "plaster", bevel=0.014, drop="b")
    h.span((1.44, 2.52), (0.335, 0.345), (front + 0.44, front + 0.82), "5b4030", "plaster", drop="bnsew")
    for k, kind in enumerate(("lavender", "sprig", "daisy", "lavender", "hosta")):
        h.bush((1.56 + 0.21 * k, 0.32, front + 0.62), 0.17, kind, cards=4, top=False)
    h.rod((1.52, 0.3, front + 0.84), (1.52, 0.62, front + 0.84), 0.014, WOOD_DARK, "grain", square=True)
    h.rod((2.22, 0.3, front + 0.84), (2.22, 0.62, front + 0.84), 0.014, WOOD_DARK, "grain", square=True)
    h.span((1.44, 2.3), (0.5, 0.7), (front + 0.85, front + 0.88), "f6eedc", "grain", bevel=0.008)
    h.words("Healing herbs", (1.87, 0.6, front + 0.88), 0.14, "2f6b4f", 0.8)
    # ---- what grows along it
    side = hx + 0.1
    h.tufts((back + 0.05, front - 0.1), side, along="z", way=1, kinds=("tuft", "hosta", "sprig"), gap=0.27)
    h.tufts((back + 0.05, front - 0.1), -side, along="z", way=-1, kinds=("tuft", "hosta", "lavender"), gap=0.27)
    h.tufts((-hx, door[0] - 0.1), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.24))
    for z_, kind, r, way in ((-0.5, "hydrangea", 0.25, 1), (1.65, "bush", 0.2, 1), (-0.5, "hydrangea", 0.24, -1), (-2.6, "bush2", 0.2, -1), (1.6, "pink", 0.2, -1)):
        h.bush((way * (hx + 0.12), -0.03, z_), r, kind, cards=4, half="w" if way > 0 else "e")
    h.vine([(hx, 0.4, -2.45), (hx, 1.2, -2.5), (hx, 2.1, -2.5), (hx, 2.8, -2.35)], ("ivy", "ivy", "bush2"), (0.5, 0.26), facing=90, spread=0.12, out=0.03, gap=0.16, lift=0.012)
    h.vine([(-0.95, 0.4, back), (-0.92, 1.2, back), (-0.95, 2.0, back), (-0.7, 2.6, back), (0.1, 2.68, back)], ("rose", "ivy", "rose", "bush"), (0.5, 0.28), facing=180, spread=0.12, out=0.03, gap=0.15, lift=0.02)
    downpipe(h, -2.42, back, 2.7, "north", WHITE)
    # ---- the door: two glass leaves in one frame, the red heart across them
    h.part = DOOR
    w, t = 2 * c["half"], DOOR_THICK
    with h.moved(d0, 0.0, wall - DOOR_THICK):
        h.span((0, w), (0, DOOR_TALL), (0, t), CLINIC_BLUE, "trim", along=at(0, 1, 0))
        code = shade(CLINIC_BLUE, 1.12)
        for a, b in ((0.0, 0.1), (w / 2 - 0.05, w / 2 - 0.006), (w / 2 + 0.006, w / 2 + 0.05), (w - 0.1, w)):
            h.span((a, b), (0, DOOR_TALL), (t, t + 0.018), code, "trim", bevel=0.006, drop="nb")
        for u0, u1 in ((0.0, 0.3), (DOOR_TALL - 0.12, DOOR_TALL)):
            for a, b in ((0.1, w / 2 - 0.05), (w / 2 + 0.05, w - 0.1)):
                h.span((a, b), (u0, u1), (t, t + 0.018), code, "trim", drop="new")
        with h.moved(0.0, 0.0, t):
            h._pane((0.1, w / 2 - 0.05), (0.3, DOOR_TALL - 0.12), 0.004, "plant")
            h._pane((w / 2 + 0.05, w - 0.1), (0.3, DOOR_TALL - 0.12), 0.004, "lamp")
        heart(h, w / 2, 1.2, 0.34, t + 0.018, t + 0.034, "d8362c", bevel=0.006)
        h.span((w / 2 - 0.36, w / 2 + 0.36), (1.5, 1.64), (t + 0.018, t + 0.026), "f6f3ea", "plain", drop="n")
        h.words("Rest and heal", (w / 2, 1.57, t + 0.026), 0.115, "2f66a8", 0.66)
        for a in (w / 2 - 0.075, w / 2 + 0.075):
            h.span((a - 0.014, a + 0.014), (0.8, 1.02), (t + 0.03, t + 0.052), BRASS, "metal", bevel=0.006)
        h.span((0.02, w - 0.02), (0.02, 0.17), (t + 0.018, t + 0.023), BRASS, "metal", drop="n")
    h.part = 0
    return h


# ================================================================ the Greenhouse (the gym)
PANE_GREEN = "8fcfb4"
IRON_WHITE = "f7f6ee"
LEAF = "4f9a3e"


def bars(h: House, spots: list, line: list, wide: float, deep: float, code: str, along: str = "x", paint: str = "trim") -> None:
    """Glazing bars: a bent bar at each of `spots` on one axis, along `line` [(other axis, up)...], `wide` by `deep`."""
    put = (lambda a, o, u: at(a, u, o)) if along == "x" else (lambda a, o, u: at(o, u, a))
    bm = bmesh.new()
    n = len(line)
    outs = []
    for i in range(n):                                                   # which way "out" is at each point, square to the line
        (o0, u0), (o1, u1) = line[max(i - 1, 0)], line[min(i + 1, n - 1)]
        long = math.hypot(o1 - o0, u1 - u0) or 1.0
        outs.append(((u1 - u0) / long, -(o1 - o0) / long))
    for a in spots:
        rows = [[bm.verts.new(put(a + s * wide / 2, o + q[0] * t * deep / 2, u + q[1] * t * deep / 2)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for (o, u), q in zip(line, outs)]
        for p, q in zip(rows, rows[1:]):
            for j in range(4):
                bm.faces.new((p[j], p[(j + 1) % 4], q[(j + 1) % 4], q[j]))
        for r in (rows[0], rows[-1]):
            bm.faces.new(r)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    h.add(bm, code, paint, along=at(0, 1, 0))


def glass_light(p) -> tuple:
    """Where on the lit windows' sheet a pane's corner lies: the glow round a hanging lamp, one lamp every 2.6 m, fading up and
    down (house_import.gd lights the panes with it at night)."""
    along = (p.x - p.y) / 2.6 + 0.5
    along = abs((along * 0.5) % 1.0 * 2.0 - 1.0)
    return pane_uv("hall", 0.03 + 0.94 * along, min(max(0.5 - 0.5 * (p.z - 0.8) / 3.9, 0.015), 0.5))


def glazed(h: House, rows: list, by: tuple = (0.93, 1.05)) -> None:
    """Panes of old glass between two or more lines of Godot points, every one its own faint tint."""
    for p, q in zip(rows, rows[1:]):
        for a, b, c_, d in zip(p, p[1:], q[1:], q):
            if (Vector(a) - Vector(b)).length < 1e-4 and (Vector(c_) - Vector(d)).length < 1e-4:
                continue
            bm = bmesh.new()
            pts = [v for v, w in zip((a, b, c_, d), (b, c_, d, a)) if (Vector(v) - Vector(w)).length > 1e-4]
            bm.faces.new([bm.verts.new(at(*v)) for v in pts])
            bm.normal_update()
            h.add(bm, shade(PANE_GREEN, h.rng.uniform(*by)), "plain", slot=GLASS, uv=lambda _f, loop: glass_light(loop.vert.co))


def big_leaf(h: House, foot: tuple, turn: float, long: float, wide: float, rise: float, code: str) -> None:
    """One long arching leaf (a banana's), folded along its middle, seen from both sides."""
    c_, s_ = math.sin(math.radians(turn)), math.cos(math.radians(turn))
    line = [(0.0, 0.0, 0.06), (0.3, 0.72, 0.8), (0.62, 0.98, 1.0), (0.86, 0.86, 0.66), (1.0, 0.6, 0.0)]
    bm = bmesh.new()
    rows = []
    for t, up, w in line:
        x, y, z = foot[0] + c_ * long * t, foot[1] + rise * up, foot[2] + s_ * long * t
        if w == 0.0:
            rows.append([bm.verts.new(at(x, y, z))] * 3)
        else:
            rows.append([bm.verts.new(at(x - s_ * wide / 2 * w * k, y + 0.06 * abs(k) * w, z + c_ * wide / 2 * w * k)) for k in (-1, 0, 1)])
    for p, q in zip(rows, rows[1:]):
        for j in range(2):
            quad = list(dict.fromkeys((p[j], p[j + 1], q[j + 1], q[j])))
            bm.faces.new(quad)
    bm.normal_update()
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    under = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))["geom"]
    bmesh.ops.reverse_faces(bm, faces=[g for g in under if isinstance(g, bmesh.types.BMFace)])
    h.add(bm, code, "grain", soft=30.0)


def greenhouse() -> House:
    """The gym: a white iron palm house with a round-shouldered glass roof, a copper-green lantern along its ridge and a glass dome
    over its porch, full of plants, and lit from inside at night."""
    c = CONTRACT["greenhouse"]
    h = House("Greenhouse", seed=12)
    hx, back, front, wall = 3.86, -3.78, 1.2, c["wall"]
    mid, half = (back + front) / 2, (front - back) / 2
    base, eave = 0.74, 2.72
    vx = 1.22
    d0, d1 = -c["half"], c["half"]
    turns = [0, 14, 29, 45, 60, 73]
    curve = [(half * math.cos(math.radians(t)), eave + 1.72 * math.sin(math.radians(t))) for t in turns]
    lan, ltop = curve[-1][0], curve[-1][1] + 0.42                        # the ridge lantern's half width and its glass's top
    # ---- the brick base with its stone cap, inside and out
    for xs, zs in (((-hx, -vx + 0.02), (front - 0.18, front)), ((vx - 0.02, hx), (front - 0.18, front)), ((-hx, hx), (back, back + 0.18)), ((-hx, -hx + 0.18), (back + 0.18, front - 0.18)), ((hx - 0.18, hx), (back + 0.18, front - 0.18))):
        h.span(xs, (0.1, base), zs, BRICK, "brick", drop="tb", origin=0.1)
        h.span((xs[0] - 0.05 * (xs[0] < -vx), xs[1] + 0.05 * (xs[1] > vx)), (base, base + 0.09), (zs[0] - 0.05, zs[1] + 0.05), LIMESTONE, "plaster", bevel=0.016)
        h.span((xs[0] - 0.045 * (xs[0] < -vx), xs[1] + 0.045 * (xs[1] > vx)), (0.0, 0.16), (zs[0] - 0.045, zs[1] + 0.045), "f4ead6", "block", bevel=0.02, drop="b")
    # ---- the white iron frame: posts, glazing bars and round shoulders in one sweep, rails across
    gb = base + 0.09
    xs = [-hx + 0.05 + k * (2 * hx - 0.1) / 6 for k in range(7)]
    thin = [(a + b) / 2 for a, b in zip(xs, xs[1:])]
    for way in (1, -1):
        line = [(mid + way * (half - 0.07), gb), (mid + way * (half - 0.07), eave)] + [(mid + way * (o - 0.07), u) for o, u in curve[1:]]
        clear = [x for x in xs if way < 0 or abs(x) > vx + 0.1]
        over = [x for x in xs if x not in clear]
        bars(h, clear, line, 0.085, 0.085, IRON_WHITE)
        bars(h, over, line[1:], 0.085, 0.085, IRON_WHITE)
        bars(h, [x for x in thin if way < 0 or abs(x) > vx], line, 0.03, 0.04, IRON_WHITE)
        bars(h, [x for x in thin if way > 0 and abs(x) <= vx], line[1:], 0.03, 0.04, IRON_WHITE)
        z = mid + way * (half - 0.07)
        for u, g, d in ((eave - 0.02, 0.07, 0.08), (1.98, 0.022, 0.03)):
            for a, b in (((-hx, hx),) if way < 0 or u > 2.5 else ((-hx, -vx), (vx, hx))):
                h.span((a, b), (u - g, u + g), (z - d, z + d), IRON_WHITE, "trim", bevel=0.014 if g > 0.05 else 0.0)
        h.span((-hx - 0.05, hx + 0.05), (eave + 0.04, eave + 0.1), (z - 0.1, z + 0.12) if way > 0 else (z - 0.12, z + 0.1), VERDIGRIS, "metal", bevel=0.016)
        for o, u in (line[4], line[-1]):
            g = 0.02 if (o, u) == line[4] else 0.045
            h.span((-hx, hx), (u - g, u + g), (o - g, o + g), IRON_WHITE, "trim")
        # The panes.
        cells = sorted(xs + thin)
        cols = [x for x in cells]
        glass = [(z, gb), (z, 1.98), (z, eave)] + [(mid + way * (o - 0.07), u) for o, u in curve[1:]]
        for i, ((za, ua), (zb, ub)) in enumerate(zip(glass, glass[1:])):
            for a, b in zip(cols, cols[1:]):
                if way > 0 and i < 2 and abs((a + b) / 2) < vx:
                    continue
                glazed(h, [[(a, ua, za), (b, ua, za)], [(a, ub, zb), (b, ub, zb)]])
        # Round heads between the posts.
        for a, b in zip(xs, xs[1:]):
            m, r = (a + b) / 2, (b - a) / 2 - 0.05
            if way < 0 or abs(m) < vx:
                continue
            arc = [(m + r * math.cos(math.pi * k / 7), eave - 0.1 - r * 0.55 + r * 0.55 * math.sin(math.pi * k / 7)) for k in range(8)]
            for p, q in zip(arc, arc[1:]):
                h.rod((p[0], p[1], z), (q[0], q[1], z), 0.02, IRON_WHITE, "trim", sides=3)
    # The two ends: posts up to the curve, rails, panes, the sweep doubled outside.
    ends = [mid + (half - 0.07) * k / 3 for k in range(-3, 4)]

    def roof_at(z: float) -> float:
        d = abs(z - mid)
        for (o0, u0), (o1, u1) in zip(curve, curve[1:]):
            if o1 - 0.07 <= d <= o0 - 0.07 + 1e-6:
                return u0 + (u1 - u0) * ((o0 - 0.07) - d) / (o0 - o1)
        return curve[-1][1]
    for sx in (-1, 1):
        x = sx * (hx - 0.05)
        for z in ends[1:-1]:
            top = roof_at(z) if abs(z - mid) > lan else curve[-1][1]
            h.span((x - 0.03, x + 0.03), (gb, top), (z - 0.032, z + 0.032), IRON_WHITE, "trim", drop="tb")
        for u, g, d in ((eave - 0.02, 0.06, 0.06), (1.98, 0.022, 0.03)):
            h.span((x - d, x + d), (u - g, u + g), (back + 0.07, front - 0.07), IRON_WHITE, "trim", drop="ns")
        h.span((x - 0.035, x + 0.035), (curve[-1][1] - 0.04, curve[-1][1] + 0.04), (mid - lan, mid + lan), IRON_WHITE, "trim", drop="ns")
        fine = sorted({*ends, *[mid + s * (o - 0.07) for o, _u in curve for s in (-1, 1)]})
        glazed(h, [[(x, gb, z) for z in ends], [(x, 1.98, z) for z in ends], [(x, eave, z) for z in ends]])
        glazed(h, [[(x, eave, z) for z in fine], [(x, roof_at(z), z) for z in fine]], by=(0.99, 1.0))
        for a, b in zip(ends, ends[1:]):
            m, r = (a + b) / 2, (b - a) / 2 - 0.045
            arc = [(m + r * math.cos(math.pi * k / 6), eave - 0.1 - r * 0.7 + r * 0.7 * math.sin(math.pi * k / 6)) for k in range(7)]
            for p, q in zip(arc, arc[1:]):
                h.rod((x, p[1], p[0]), (x, q[1], q[0]), 0.02, IRON_WHITE, "trim", sides=3)
        # A round flower of iron in the gable.
        with h._placed(mid, x, "east" if sx > 0 else "west"):
            h.arch((0, 3.45), 0.36, 0.41, -0.02, 0.03, IRON_WHITE, sides=10, start=0.0, end=2 * math.pi)
            for k in range(6):
                a = math.pi * k / 3
                h.rod((0.05 * math.cos(a), 3.45 + 0.05 * math.sin(a), 0.0), (0.37 * math.cos(a), 3.45 + 0.37 * math.sin(a), 0.0), 0.013, IRON_WHITE, "trim", sides=4)
            h.lathe((0.0, 3.45, 0.0), [(0.08, 0.0), (0.08, 0.03), (0.0, 0.05)], VERDIGRIS, "metal", sides=8, axis="south")
    # ---- the lantern along the ridge: its own glass, a copper-green roof, a crest of iron leaves
    lx = hx - 0.55
    cu = curve[-1][1]
    lxs = [-lx + 2 * lx * k / 8 for k in range(9)]
    for way in (1, -1):
        z = mid + way * (lan - 0.07)
        glazed(h, [[(x, cu, z) for x in lxs], [(x, ltop, z) for x in lxs]])
        for x in lxs:
            h.span((x - 0.026, x + 0.026), (cu, ltop), (z - 0.026, z + 0.026), IRON_WHITE, "trim", drop="tb")
        h.span((-lx - 0.03, lx + 0.03), (ltop - 0.03, ltop + 0.05), (z - 0.05, z + 0.05), IRON_WHITE, "trim", drop="b")
        line = [(mid, ltop + 0.44), (mid + way * 0.42, ltop + 0.22), (mid + way * 0.78, ltop + 0.08), (mid + way * 0.96, ltop + 0.04)]
        h.slope((-lx - 0.16, lx + 0.16), line, VERDIGRIS, "metal", 0.05, along="x", under="eef0ea", lip=False, steps=1)
        seams(h, (-lx - 0.14, lx + 0.14), 11, line, 0.05, shade(VERDIGRIS, 0.88), high=0.028)
    for sx in (-1, 1):
        x = sx * lx
        glazed(h, [[(x, cu, mid - lan + 0.07), (x, cu, mid + lan - 0.07)], [(x, ltop, mid - lan + 0.07), (x, ltop, mid + lan - 0.07)]])
        h.span((x - 0.026, x + 0.026), (cu, ltop + 0.4), (mid - 0.026, mid + 0.026), IRON_WHITE, "trim", drop="tb")
        with h._placed(mid, x + sx * 0.1, "east" if sx > 0 else "west"):
            h.plate([(-0.72, ltop + 0.04), (0.72, ltop + 0.04), (0.4, ltop + 0.2), (0.0, ltop + 0.42), (-0.4, ltop + 0.2)], -0.04, 0.0, IRON_WHITE, back=True)
            h.fascia([(0.0, ltop + 0.44), (0.42, ltop + 0.22), (0.78, ltop + 0.08), (0.96, ltop + 0.04)], 0.06, 0.05, 0.09, IRON_WHITE, low=0.03)
        h.lathe((sx * (lx + 0.12), ltop + 0.47, mid), [(0.05, 0.0), (0.05, 0.06), (0.025, 0.09), (0.065, 0.17), (0.04, 0.23), (0.0, 0.36)], VERDIGRIS, "metal", sides=8)
    h.span((-lx - 0.14, lx + 0.14), (ltop + 0.47, ltop + 0.52), (mid - 0.045, mid + 0.045), shade(VERDIGRIS, 0.88), "metal", bevel=0.012)
    for k in range(13):
        x = -lx + 0.12 + k * (2 * lx - 0.24) / 12
        h.plate([(x - 0.055, ltop + 0.58), (x, ltop + 0.51), (x + 0.055, ltop + 0.58), (x, ltop + (0.74 if k % 2 == 0 else 0.68))], mid - 0.008, mid + 0.008, shade(VERDIGRIS, 0.9), "metal", back=True)
    # ---- the porch: brick foot, white piers, painted garden windows down its sides, a fan of glass over the door
    ptop = 2.98
    for way in (-1, 1):
        xs_ = tuple(sorted((way * vx, way * (vx - 0.16))))
        h.span(xs_, (0.1, base), (front - 0.02, wall - 0.05), BRICK, "brick", drop="tb", origin=0.1)
        h.span((xs_[0] - (0.045 if way < 0 else 0), xs_[1] + (0.045 if way > 0 else 0)), (0.0, 0.16), (front, wall + 0.03), "f4ead6", "block", bevel=0.02, drop="b")
        h.span((xs_[0] - (0.05 if way < 0 else 0), xs_[1] + (0.05 if way > 0 else 0)), (base, base + 0.09), (front, wall + 0.03), LIMESTONE, "plaster", bevel=0.016)
        h.wall((way * vx, 0), (gb, ptop), (front - 0.3, wall), IRON_WHITE, "trim", [(front + 0.2, front + 1.06, gb + 0.14, 2.42), (front + 1.24, wall - 0.2, gb + 0.14, 2.42)], facing="east" if way > 0 else "west")
        for a, b, kind in ((front + 0.2, front + 1.06, "plant"), (front + 1.24, wall - 0.2, "plant")):
            h.window((a + b) / 2, way * vx, b - a, (gb + 0.14, 2.42), kind, facing="east" if way > 0 else "west", frame=IRON_WHITE, casing=0.05, bars=(1, 2), sill=False, flip=way > 0)
        # Its front, either side of the door.
        a, b = sorted((way * (c["half"] + 0.13), way * vx))
        h.span((a, b), (0.1, base), (wall - 0.16, wall), BRICK, "brick", drop="tbn", origin=0.1)
        h.span((a, b + 0.0), (0.0, 0.16), (wall - 0.1, wall + 0.045), "f4ead6", "block", bevel=0.02, drop="bn")
        h.span((a - (0.05 if way < 0 else 0), b + (0.05 if way > 0 else 0)), (base, base + 0.09), (wall - 0.1, wall + 0.05), LIMESTONE, "plaster", bevel=0.016, drop="n")
        h.wall((a, b), (gb, ptop), (wall, 0), IRON_WHITE, "trim", [(a + 0.1, b - 0.1, gb + 0.14, 2.42)])
        h.window((a + b) / 2, wall, b - a - 0.2, (gb + 0.14, 2.42), "plant", frame=IRON_WHITE, casing=0.04, bars=(0, 2), sill=False, flip=way > 0)
        for z in (wall - 0.03,):
            h.span(tuple(sorted((way * (vx - 0.05), way * (vx + 0.05)))), (gb, ptop), (z - 0.05, z + 0.08), IRON_WHITE, bevel=0.016, drop="tb")
        a, b = sorted((way * c["half"], way * (c["half"] + 0.14)))
        h.span((a, b), (0.0, 2.2), (wall - 0.1, wall + 0.07), IRON_WHITE, bevel=0.014, drop="nb")
        h.span((a - 0.02, b + 0.02), (0.0, 0.24), (wall, wall + 0.09), IRON_WHITE, bevel=0.014, drop="nb")
        h.span((a - 0.02, b + 0.02), (2.08, 2.2), (wall, wall + 0.1), IRON_WHITE, bevel=0.014, drop="n")
    h.wall((-c["half"] - 0.13, c["half"] + 0.13), (2.14, ptop), (wall, 0), IRON_WHITE, "trim")
    h.span((d0 - 0.02, d1 + 0.02), (2.09, 2.16), (wall - 0.1, wall + 0.06), IRON_WHITE, bevel=0.012, drop="n")
    with h._placed(0.0, wall, "south"):
        r = c["half"] - 0.0
        fan = [(r * math.cos(math.pi * k / 12), 2.16 + r * 0.95 * math.sin(math.pi * k / 12)) for k in range(13)]
        h.plate(fan, 0.0, 0.01, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv("hall", 0.5 + l.vert.co.x / r * 0.42, 0.62 - (l.vert.co.z - 2.16) / r * 0.55))
        h.arch((0.0, 2.16), r - 0.02, r + 0.1, -0.04, 0.06, IRON_WHITE, sides=12)
        h.arch((0.0, 2.16), 0.19, 0.23, 0.0, 0.035, IRON_WHITE, sides=8)
        for k in range(1, 6):
            a = math.pi * k / 6
            h.rod((0.21 * math.cos(a), 2.16 + 0.21 * math.sin(a), 0.016), ((r - 0.01) * math.cos(a), 2.16 + (r - 0.01) * math.sin(a), 0.016), 0.013, IRON_WHITE, "trim", sides=4)
        h.plate([(-0.05, 2.16 + r - 0.02), (0.05, 2.16 + r - 0.02), (0.085, 2.16 + r + 0.15), (-0.085, 2.16 + r + 0.15)], 0.0, 0.1, VERDIGRIS, "plaster", bevel=0.012)
    h.hall(0.0, c["half"], wall, c["hall"], 2.14, DOOR_THICK)
    h.span((d0 - 0.16, d1 + 0.16), (0.0, 0.04), (wall + 0.002, c["footprint"][2] / 2), LIMESTONE, "plaster", bevel=0.01, drop="nb")
    # Its flat top: a cornice, the name in gold on green, the leader's plate, the glass dome.
    zs = (front - 0.36, wall)
    for g, u0, u1, code in ((0.05, ptop, ptop + 0.07, IRON_WHITE), (0.02, ptop + 0.07, ptop + 0.4, "e4efe4"), (0.09, ptop + 0.4, ptop + 0.47, IRON_WHITE), (0.15, ptop + 0.47, ptop + 0.54, VERDIGRIS)):
        h.span((-vx - g, vx + g), (u0, u1), (zs[0], zs[1] + g), code, "metal" if code == VERDIGRIS else "trim", bevel=0.016 if g != 0.02 else 0.0, drop="n")
    ty = ptop + 0.235
    h.span((-1.12, 1.12), (ty - 0.17, ty + 0.17), (wall + 0.02, wall + 0.06), GOLD, "trim", bevel=0.012, drop="n")
    h.span((-1.095, 1.095), (ty - 0.145, ty + 0.145), (wall + 0.06, wall + 0.066), "2c6e4c", "grain", drop="n")
    h.words("Garden Gym", (0.0, ty - 0.005, wall + 0.066), 0.29, GOLD, 1.9)
    pz, py = wall + 0.02, ptop + 0.54
    plaque = [(-0.62, py), (0.62, py), (0.62, py + 0.17)] + [(0.62 * math.cos(math.pi * k / 8), py + 0.17 + 0.16 * math.sin(math.pi * k / 8)) for k in range(1, 8)] + [(-0.62, py + 0.17)]
    h.plate(plaque, pz - 0.05, pz, IRON_WHITE, back=True, bevel=0.014)
    h.words("Leader: Hazel", (0.0, py + 0.145, pz), 0.17, "2c6e4c", 1.05)
    dz, dr = 2.36, 1.05
    dome = [(dr, py + 0.12), (dr, py + 0.32), (dr * 0.95, py + 0.62), (dr * 0.8, py + 0.92), (dr * 0.56, py + 1.17), (dr * 0.3, py + 1.34), (dr * 0.1, py + 1.44)]
    n = 12
    h.lathe((0.0, py, dz), [(dr + 0.1, 0.0), (dr + 0.1, 0.06), (dr + 0.04, 0.09), (dr + 0.04, 0.14)], IRON_WHITE, "trim", sides=n, soft=20)
    for k in range(n):
        a0, a1 = 2 * math.pi * (k + 0.5) / n, 2 * math.pi * (k + 1.5) / n
        rows = [[(math.cos(a) * r, u, dz + math.sin(a) * r) for a in (a0, a1)] for r, u in dome]
        glazed(h, rows)
        with h.turned(-math.degrees(a0), 0.0, dz):                       # the rib, out to the east, then turned round
            bars(h, [dz], dome, 0.034, 0.04, IRON_WHITE, along="z")
        for r, u, g in ((dome[1][0], dome[1][1], 0.022), (dome[3][0], dome[3][1], 0.014)):
            h.rod((math.cos(a0) * r, u, dz + math.sin(a0) * r), (math.cos(a1) * r, u, dz + math.sin(a1) * r), g, IRON_WHITE, "trim", sides=3)
    top = dome[-1][1]
    h.lathe((0.0, top - 0.06, dz), [(0.17, 0.0), (0.19, 0.05), (0.08, 0.1), (0.05, 0.16), (0.1, 0.24), (0.05, 0.32), (0.025, 0.36), (0.02, 0.86)], VERDIGRIS, "metal", sides=10)
    for dx, dz_ in ((0.24, 0.0), (-0.24, 0.0), (0.0, 0.24), (0.0, -0.24)):
        h.rod((0.0, top + 0.42, dz), (dx, top + 0.42, dz + dz_), 0.011, IRON, "metal", sides=3)
        h.ball((dx, top + 0.42, dz + dz_), 0.024, BRASS, "metal", sides=6)
    vane = [(-0.34, 0.0), (-0.16, 0.1), (0.06, 0.135), (0.26, 0.08), (0.4, 0.0), (0.26, -0.08), (0.06, -0.12), (-0.16, -0.09)]
    h.plate([(x, top + 0.68 + u) for x, u in vane], dz - 0.012, dz + 0.012, "5fa86a", "metal", back=True)
    h.rod((-0.42, top + 0.68, dz), (0.46, top + 0.68, dz), 0.012, shade(VERDIGRIS, 0.7), "metal", sides=4)
    # ---- inside: a paved floor, beds along the glass, palms, bananas and ferns, five hanging lamps
    inx = hx - 0.2
    h.span((-inx, inx), (0.0, 0.03), (back + 0.2, front - 0.2), "d9cdb4", "block", drop="nsewb", ends="plaster")
    for xs_, zs_ in (((-inx, inx), (back + 0.2, back + 1.0)), ((-inx, -vx - 0.25), (front - 0.95, front - 0.2)), ((vx + 0.25, inx), (front - 0.95, front - 0.2)), ((-1.5, 1.5), (mid - 0.42, mid + 0.42))):
        h.span(xs_, (0.03, 0.56), zs_, BRICK, "brick", drop="tb", origin=0.0)
        h.span(xs_, (0.56, 0.62), zs_, "5e4430", "plaster", drop="nsewb")
        h.span((xs_[0], xs_[1]), (0.56, 0.66), (zs_[1] - 0.08, zs_[1]) if zs_[0] < mid - 1 else (zs_[0], zs_[0] + 0.08), LIMESTONE, "plaster", bevel=0.012, drop="b")
    soil = 0.62
    for px, pz_, tall, size in ((-2.45, mid + 0.1, 1.75, 1.9), (0.0, mid, 2.0, 2.1), (2.5, mid - 0.3, 1.5, 1.8)):
        r0 = 0.03 if abs(px) > 1.5 else soil
        if abs(px) > 1.5:
            h.lathe((px, 0.03, pz_), [(0.26, 0.0), (0.34, 0.44), (0.38, 0.46), (0.38, 0.54), (0.3, 0.54)], TERRACOTTA, "plaster", sides=12, soft=35)
            r0 = 0.5
        trunk = [(0.12, 0.0), (0.085, tall * 0.18), (0.095, tall * 0.2), (0.072, tall * 0.5), (0.085, tall * 0.52), (0.06, tall)]
        h.lathe((px, r0, pz_), trunk, "a07b52", "grain", sides=8, soft=30)
        crown = r0 + tall
        for k in range(5):
            h.leaf("fern", (px, crown + 0.02 + 0.05 * (k % 2), pz_), size * h.rng.uniform(0.85, 1.05), size * 0.72, 36 * k + h.rng.uniform(-8, 8), h.rng.uniform(-8, 8))
        for k in range(5):
            big_leaf(h, (px, crown - 0.03, pz_), 360 / 5 * k + 12, size * 0.46, 0.17, 0.3, shade(LEAF, h.rng.uniform(0.85, 1.2)))
    for px, pz_, count, long in ((-3.0, back + 0.75, 5, 1.0), (1.5, back + 0.75, 5, 1.05), (3.0, front - 0.75, 6, 0.95), (-2.1, front - 0.75, 6, 0.95)):
        h.lathe((px, soil, pz_), [(0.08, 0.0), (0.06, 0.5), (0.03, 0.62)], "7fa04c", "grain", sides=7)
        for k in range(count):
            turn = 360 / count * k + h.rng.uniform(-15, 15)
            ez, ex = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            room = min((front - 0.2 - pz_) / ez if ez > 0.05 else 9.0, (back + 0.2 - pz_) / ez if ez < -0.05 else 9.0, (inx - abs(px)) / abs(ex) if ex * px > 0.05 else 9.0)
            big_leaf(h, (px, soil + 0.5, pz_), turn, min(long * h.rng.uniform(0.85, 1.05), room), 0.32, long * 0.85, shade("6bb04a", h.rng.uniform(0.85, 1.15)))
    for k in range(13):                                                  # the beds' own green, close to the glass
        x = -inx + 0.35 + k * (2 * inx - 0.7) / 12
        h.bush((x, soil - 0.03, back + 0.55 + h.rng.uniform(-0.15, 0.15)), h.rng.uniform(0.3, 0.44), h.rng.choice(("bush", "bush2", "fern", "hosta", "pink", "hydrangea")), cards=4)
    for x, kind, r in ((-3.35, "bush2", 0.42), (-2.7, "hydrangea", 0.36), (-1.66, "geranium", 0.36), (1.65, "pink", 0.36), (2.3, "bush", 0.42), (2.85, "daisy", 0.32), (3.4, "fern", 0.44), (-3.3, "fern", 0.5), (2.0, "sprig", 0.5)):
        h.bush((x, soil - 0.03, front - 0.58), r, kind, cards=4)
    for x, kind in ((-1.1, "hosta"), (-0.55, "lavender"), (0.6, "hosta"), (1.15, "geranium")):
        h.bush((x, soil - 0.03, mid), 0.3, kind, cards=4)
    for x, z in ((-2.6, -0.3), (0.0, mid + 0.9), (2.6, -0.3), (-1.3, mid - 1.0), (1.3, mid - 1.0)):
        u = eave + 1.72 * math.sin(math.acos(min(abs(z - mid) / half, 1.0)))
        h.rod((x, 2.62, z), (x, min(u, cu) - 0.05, z), 0.01, IRON, "metal", sides=3)
        h.lathe((x, 2.5, z), [(0.2, 0.0), (0.13, 0.07), (0.0, 0.15)], VERDIGRIS, "metal", sides=8)
        h.lathe((x, 2.36, z), [(0.0, 0.0), (0.09, 0.05), (0.09, 0.12), (0.05, 0.17)], "ffffff", slot=GLOW, sides=6, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
        h.lamp(x, 2.28, z, 2.2)
    h.bush((0.0, py + 0.02, dz), 0.5, "fern", cards=5)                    # a fern and a lamp in the dome
    h.lathe((0.0, py + 0.9, dz), [(0.0, 0.0), (0.11, 0.06), (0.11, 0.15), (0.05, 0.21)], "ffffff", slot=GLOW, sides=8, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.rod((0.0, py + 1.1, dz), (0.0, top - 0.04, dz), 0.012, IRON, "metal", sides=3)
    h.lamp(0.0, py + 0.8, dz, 1.6)
    # ---- by the door: lanterns, clipped trees in white boxes, a potting bench, pots, a watering can
    for x in (-vx + 0.02, vx - 0.02):
        lantern(h, x, 1.98, wall + 0.055, 1.05)
    for x in (-1.66, 1.66):
        h.span((x - 0.21, x + 0.21), (0.03, 0.42), (3.38, 3.8), IRON_WHITE, "trim", bevel=0.016, drop="t")
        for sx in (-0.19, 0.19):
            for sz_ in (3.4, 3.78):
                h.span((x + sx - 0.035, x + sx + 0.035), (0.0, 0.47), (sz_ - 0.035, sz_ + 0.035), IRON_WHITE, "trim", drop="b")
        h.span((x - 0.18, x + 0.18), (0.4, 0.405), (3.41, 3.77), "5e4430", "plaster", drop="nsewb")
        h.rod((x, 0.4, 3.59), (x, 0.95, 3.59), 0.028, WOOD_DARK, "grain", sides=6)
        h.bush((x, 0.86, 3.59), 0.3, "bush", cards=7)
        h.bush((x, 1.36, 3.59), 0.2, "bush", cards=6)
        h.tufts((x - 0.12, x + 0.14), 3.62, along="x", way=1, kinds=("daisy", "pink"), gap=0.14, size=(0.14, 0.2), foot=0.38)
    h.span((-3.5, -2.3), (0.72, 0.78), (1.42, 1.92), WOOD, "grain", bevel=0.012)
    h.span((-3.42, -2.38), (0.22, 0.27), (1.48, 1.86), shade(WOOD, 0.9), "grain")
    for x in (-3.42, -2.38):
        for z in (1.48, 1.86):
            h.span((x - 0.035, x + 0.035), (0.0, 0.72), (z - 0.035, z + 0.035), shade(WOOD, 0.85), "grain", drop="tb")
    pot(h, -3.28, 1.66, 0.78, 0.62, TERRACOTTA, "geranium")
    pot(h, -2.98, 1.7, 0.78, 0.5, "6f94ad", "sprig")
    pot(h, -3.2, 1.66, 0.27, 0.7, TERRACOTTA, "hosta")
    h.lathe((-2.55, 0.78, 1.66), [(0.1, 0.0), (0.11, 0.03), (0.095, 0.2), (0.07, 0.21)], VERDIGRIS, "metal", sides=10)
    h.rod((-2.46, 0.83, 1.66), (-2.27, 0.99, 1.7), 0.016, VERDIGRIS, "metal", sides=5)
    h.lathe((-2.265, 0.975, 1.7), [(0.02, 0.0), (0.045, 0.035)], VERDIGRIS, "metal", sides=6)
    line = [(-2.62, 0.98, 1.66), (-2.7, 1.08, 1.66), (-2.6, 1.12, 1.66), (-2.5, 0.98, 1.66)]
    for a, b in zip(line, line[1:]):
        h.rod(a, b, 0.012, VERDIGRIS, "metal", sides=4)
    for x, z, n_ in ((2.55, 1.7, 3), (2.98, 1.62, 3), (2.85, 2.05, 2)):
        for k in range(n_):
            h.lathe((x + 0.012 * (k % 2), 0.13 * k, z), [(0.13, 0.0), (0.17, 0.2), (0.19, 0.2), (0.185, 0.27)], shade(TERRACOTTA, 0.92 + 0.05 * (k % 3)), "plaster", sides=9, soft=35)
    h.bush((2.98, 0.5, 1.62), 0.2, "strand", cards=4, top=False)
    h.bush((2.85, 0.34, 2.05), 0.22, "geranium", cards=5)
    barrel(h, 3.55, 1.6, 0.0, 0.26, 0.62)
    h.lathe((3.55, 0.56, 1.6), [(0.21, 0.0), (0.0, 0.005)], "5e8fa0", "plain", sides=8)
    downpipe(h, hx - 0.16, front, eave - 0.02, "south", VERDIGRIS)
    # ---- roses up the porch and along the front, borders along the brick
    for x, way in ((-1.34, -1), (1.34, 1)):
        h.vine([(x, 0.1, front + 0.1), (x + 0.05 * way, 1.0, front + 0.08), (x, 1.9, front + 0.08), (x + 0.15 * way, 2.6, front + 0.1), (x + 0.75 * way, 2.78, front + 0.12), (x + 1.5 * way, 2.82, front + 0.12)], ("rose", "rose", "ivy", "bush", "pink"), (0.46, 0.26),
               spread=0.1, out=0.03, gap=0.12)
    h.vine([(-hx, 0.1, 0.9), (-hx, 0.9, 0.85), (-hx, 1.8, 0.8), (-hx, 2.6, 0.55)], ("ivy", "ivy", "bush2"), (0.5, 0.26), facing=-90, spread=0.13, out=0.03, gap=0.15, lift=0.015)
    h.vine([(hx, 0.1, -3.4), (hx, 0.9, -3.3), (hx, 1.9, -3.4), (hx, 2.7, -3.0)], ("ivy", "ivy", "bush2"), (0.52, 0.26), facing=90, spread=0.13, out=0.03, gap=0.15, lift=0.015)
    side = hx + 0.12
    for way in (-1, 1):
        h.tufts((back + 0.05, front - 0.05), way * side, along="z", way=way, kinds=("tuft", "hosta", "lavender", "tuft"), gap=0.26)
        for z in (-3.0, -2.0, -0.9, 0.1):
            h.bush((way * (hx + 0.1), -0.03, z + h.rng.uniform(-0.2, 0.2)), h.rng.uniform(0.2, 0.27), h.rng.choice(("hydrangea", "bush", "pink", "daisy")), cards=4, half="w" if way > 0 else "e")
    h.tufts((-hx, hx), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta", "sprig"), gap=0.3)
    for a, b in ((-hx, -vx - 0.3), (vx + 0.3, hx)):
        h.tufts((a, b), front + 0.14, along="x", way=1, kinds=("tuft", "hosta", "lavender"), gap=0.24)
    for way in (-1, 1):
        h.tufts((front + 0.3, wall - 0.5), way * (vx + 0.1), along="z", way=way, kinds=("tuft", "hosta", "daisy"), gap=0.26, size=(0.2, 0.3))
    # ---- the door: two white leaves with garden glass, a green foot, a leaf across them
    h.part = DOOR
    w, t = 2 * c["half"], DOOR_THICK
    with h.moved(d0, 0.0, wall - DOOR_THICK):
        h.span((0, w), (0, DOOR_TALL), (0, t), IRON_WHITE, "trim", along=at(0, 1, 0))
        green = "3b8a60"
        for a, b in ((0.0, 0.1), (w / 2 - 0.09, w / 2 - 0.006), (w / 2 + 0.006, w / 2 + 0.09), (w - 0.1, w)):
            h.span((a, b), (0, DOOR_TALL), (t, t + 0.018), IRON_WHITE, "trim", bevel=0.006, drop="nb")
        for a, b in ((0.1, w / 2 - 0.09), (w / 2 + 0.09, w - 0.1)):
            for u0, u1 in ((0.0, 0.16), (0.62, 0.74), (DOOR_TALL - 0.12, DOOR_TALL)):
                h.span((a, b), (u0, u1), (t, t + 0.018), IRON_WHITE, "trim", drop="new")
            h.span((a + 0.03, b - 0.03), (0.19, 0.59), (t, t + 0.014), green, "trim", bevel=0.012, drop="n")
            h.span((a, b), (0.16, 0.62), (t, t + 0.003), shade(green, 0.8), "trim", drop="newtb")
            h.span((a, b), (1.38, 1.41), (t + 0.004, t + 0.016), IRON_WHITE, "trim", drop="new")
        with h.moved(0.0, 0.0, t):
            h._pane((0.1, w / 2 - 0.09), (0.74, DOOR_TALL - 0.12), 0.004, "plant")
            h._pane((w / 2 + 0.09, w - 0.1), (0.74, DOOR_TALL - 0.12), 0.004, "plant", flip=True)
        m, u = w / 2, 1.42
        for way in (-1, 1):
            h.plate([(m, u - 0.2), (m + way * 0.16, u - 0.08), (m + way * 0.2, u + 0.06), (m + way * 0.12, u + 0.19), (m, u + 0.27)] if way > 0 else [(m, u + 0.27), (m - 0.12, u + 0.19), (m - 0.2, u + 0.06), (m - 0.16, u - 0.08), (m, u - 0.2)],
                    t + 0.018, t + 0.03 + 0.004 * way, shade("6fbf57", 1.0 + 0.08 * way), "plain")
        h.rod((m, u - 0.32, t + 0.034), (m, u + 0.2, t + 0.034), 0.01, "3f8a3a", "plain", sides=4)
        for a in (m - 0.05, m + 0.05):
            h.span((a - 0.014, a + 0.014), (0.86, 1.06), (t + 0.03, t + 0.052), BRASS, "metal", bevel=0.006)
        h.span((0.02, w - 0.02), (0.02, 0.13), (t + 0.018, t + 0.023), BRASS, "metal", drop="n")
    h.part = 0
    return h


BUILDERS = {"depot-store": depot_store, "greenhouse": greenhouse, "mountain-clinic": mountain_clinic, "porch-house": porch_house}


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
        c = CONTRACT[name]
        h.hold(c["footprint"][0] / 2 + 0.05, c["footprint"][2] / 2 + 0.05)
        lo, hi = h.bounds()
        print("HOUSE-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        fx, fz = c["footprint"][0] / 2 + 0.06, c["footprint"][2] / 2 + 0.06
        stray = {tuple(round(v, 2) for v in (q.x, q.z, -q.y)) for q in h.points if 0.12 < q.z < 1.7 and (abs(q.x) > fx or abs(q.y) > fz)}
        if stray:
            wrong.append("%s stands outside its footprint at %s" % (name, sorted(stray)[:6]))
        total = h.export(a.out, name, (c["door_x"] - c["half"], 0.0, c["wall"] - DOOR_THICK), samples=8 if a.quick else 64, size=512 if a.quick else 1024)
        if not BUDGET[0] <= total <= BUDGET[1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, BUDGET))
    if wrong:
        raise SystemExit("build_hearth_houses: " + "; ".join(wrong))


if __name__ == "__main__":
    main()
