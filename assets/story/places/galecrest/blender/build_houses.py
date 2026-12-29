"""Builds Galecrest's four enterable buildings out of house_kit's painted
parts, as assets/story/places/galecrest/models/<building>-outside.glb with their baked soft shade and night light:
a music town's main street, brick and stone, striped awnings, bulbs and neon.

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/galecrest/blender/build_houses.py [--only home,shop] [--quick]

Each keeps its building's contract (assets/story/buildings/<building>/building.json): all of it inside the footprint, the
door facing +z at the door's x, and a "Door" mesh of the size and at the hinge in DOORS, a dark hall behind it to swing into.
"""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from street_kit import BULB, IRON, ROOT, STEEL, Street, arc  # noqa: E402
from house_kit import DOOR, GLOW, WHITE, at, fresh, pane_uv, shade  # noqa: E402
from build_hearth_houses import lantern, pot  # noqa: E402

OUT = os.path.join(ROOT, "assets", "story", "places", "galecrest", "models")
BUDGET = (3000, 14000)
## The footprint (x, z) of building.json, and how far a lip may pass it (test_galecrest_models.gd FOOTPRINT_SLACK).
FOOTPRINT = {"home": (5.93, 4.46), "shop": (6.5, 4.5), "medical": (5.4, 5.99), "gym": (8.198, 7.949)}
SLACK = 0.028
## Each door: its hinge (x, up, south), its width and its height.
DOORS = {"home": ((0.22, 0.15, 0.98), 0.96, 2.08), "shop": ((0.99, 0.0, 1.687), 1.02, 2.33),
         "medical": ((-0.53, 0.0, 2.93), 1.06, 2.28), "gym": ((-0.56, 0.0, 3.525), 1.12, 2.28)}
THICK = 0.06

WEST_BLUE = "3a6cb4"
EAST_RED = "d2442f"
CREAM = "f3e8cf"
STONE = "e9dcc0"
BRASS = "e6b04a"
INK = "22222a"
WOOD = "a06c42"
WOOD_DARK = "6f4a30"
PINK = "ff2f92"
CYAN = "1cc0ff"
MINT = "2fe8a4"
GOLD = "ffb52e"
RED = "ff3524"


def leaf_door(h: Street, name: str, code: str, dark: str, pane: str, bars: tuple = (1, 1), low: float = 1.0, pull: str = "knob") -> None:
    """The door: a leaf with stiles, a panel and a pane, its handle on the east side. Its size and hinge are DOORS'."""
    (hx, hy, hz), w, tall = DOORS[name]
    was, h.part = h.part, DOOR
    with h.moved(hx, hy, hz):
        h.span((0, w), (0, tall), (-THICK, 0), code, "trim", along=at(0, 1, 0))
        t = 0.016
        for a, b in ((0.0, 0.13), (w - 0.13, w)):
            h.span((a, b), (0, tall), (0, t), code, "trim", bevel=0.005, drop="nb")
        for a, b in ((0.0, 0.2), (low - 0.14, low), (tall - 0.14, tall)):
            h.span((0.13, w - 0.13), (a, b), (0, t), code, "trim", drop="new")
        h.span((0.165, w - 0.165), (0.24, low - 0.18), (0, 0.012), dark, "trim", bevel=0.01, drop="n")
        with h.moved(w / 2, 0, 0):
            h._pane((-w / 2 + 0.13, w / 2 - 0.13), (low, tall - 0.14), 0.003, pane)
            for k in range(bars[0]):
                x = -w / 2 + 0.13 + (w - 0.26) * (k + 1) / (bars[0] + 1)
                h.span((x - 0.013, x + 0.013), (low, tall - 0.14), (0.003, t), code, drop="ntb")
            for k in range(bars[1]):
                y = low + (tall - 0.14 - low) * (k + 1) / (bars[1] + 1)
                h.span((-w / 2 + 0.13, w / 2 - 0.13), (y - 0.013, y + 0.013), (0.003, t), code, drop="new")
        h.span((0.02, w - 0.02), (0.02, 0.16), (t, t + 0.005), BRASS, "metal", drop="n")
        if pull == "knob":
            h.span((w - 0.1, w - 0.03), (0.84, 1.1), (t, t + 0.006), BRASS, "metal", drop="n")
            h.lathe((w - 0.065, 0.96, t), [(0.012, 0), (0.012, 0.02), (0.032, 0.032), (0.032, 0.046), (0.0, 0.054)], BRASS, "metal", sides=8, axis="south")
        elif pull == "bar":
            h.tube([(w - 0.075, 0.72, t), (w - 0.075, 0.74, 0.05), (w - 0.075, 1.36, 0.05), (w - 0.075, 1.38, t)], 0.014, "e8edf2", sides=6, paint="metal")
        elif pull == "note":                                         # a brass music note
            h.ball((w - 0.1, 0.9, 0.042), 0.045, BRASS, "metal", sides=8, squash=(1.25, 0.9, 0.55))
            h.span((w - 0.056, w - 0.038), (0.9, 1.22), (0.028, 0.05), BRASS, "metal")
            h.plate([(w - 0.056, 1.14), (w - 0.005, 1.08), (w - 0.012, 1.15), (w - 0.04, 1.22), (w - 0.056, 1.22)], 0.028, 0.05, BRASS, "metal", back=True)
    h.part = was


def street_window(h: Street, a: float, place: float, wide: float, y: tuple, kind: str, facing: str = "south", frame: str = WEST_BLUE, stone: str = STONE, bars: tuple = (1, 1),
                  sash: str = "", box: str = "", key: bool = True, flip: bool = False, head: bool = True) -> None:
    """A window in a brick wall: a painted frame set back in it, a flared stone lintel and a stone sill."""
    h.window(a, place, wide, y, kind, facing=facing, frame=frame, sash=sash or CREAM, bars=bars, casing=0.055, sill=False, deep=0.085, flip=flip)
    if head:
        h.lintel(a, place, wide + 0.08, y[1] + 0.06, stone, facing, key=key)
    with h._placed(a, place, facing):
        h.span((-wide / 2 - 0.13, wide / 2 + 0.13), (y[0] - 0.1, y[0] - 0.015), (-0.03, 0.1), stone, "plaster", bevel=0.014, drop="n")
        if box:
            h.flower_box(0.0, y[0] - 0.06, wide + 0.16, "4a5f86" if frame == WEST_BLUE else frame, box, out=0.05)


def quoins(h: Street, corner: list, y: tuple, code: str = STONE, long: float = 0.36, short: float = 0.24, tall: float = 0.36) -> None:
    """Corner stones, long and short in turn. `corner`: three plan points, the middle one the wall's corner, the others 1 m
    off along its two walls, in the order street_kit.sweep walks."""
    a, c, b = corner
    u, k = y[0], 0
    while u + tall * 0.6 < y[1]:
        i, j = (long, short) if k % 2 else (short, long)
        t = min(u + tall, y[1])
        h.sweep([(c[0] + (a[0] - c[0]) * i, c[1] + (a[1] - c[1]) * i), c, (c[0] + (b[0] - c[0]) * j, c[1] + (b[1] - c[1]) * j)],
                [(0.0, u), (0.035, u + 0.02), (0.035, t - 0.02), (0.0, t)], shade(code, h.rng.uniform(0.94, 1.04)), "plaster", origin=u)
        u += tall + 0.035
        k += 1


def dentils(h: Street, run: tuple, y: tuple, z: tuple, n: int, code: str, half: float = 0.045) -> None:
    for k in range(n):
        x = run[0] + (run[1] - run[0]) * (k + 0.5) / n
        h.span((x - half, x + half), y, z, code, drop="nt")


# ====================================================================== home: the Inn
def home() -> Street:
    """A brick corner hotel on the West side: a blue oriel tower on its street corner under a slate bell, a deep
    bracketed cornice, a water tank on the roof, a neon blade sign, a fire escape with its cat."""
    h = Street("Inn", seed=21)
    brick, brick2 = "e2bdb4", "d3a8a0"
    x0, x1, back, front = -2.7, 2.15, -1.98, 1.0
    foot, belt, top = 0.42, 2.86, 5.2
    dx, d0, d1 = 0.7, 0.2, 1.2
    door_top = 2.5
    # ---- the walls, on a foot of cut stone
    h.sweep([(d1 + 0.16, front), (x1, front), (x1, back), (x0, back), (x0, front), (d0 - 0.16, front)], [(0.06, 0.0), (0.06, foot - 0.05), (0.035, foot), (0.0, foot + 0.01)], "f6eddd", "block", caps=True)
    south = [(-1.72, 0.82, 0.98, 2.2, "lamp"), (-0.52, 0.82, 0.98, 2.2, "cafe"), (-1.64, 0.66, 3.42, 4.6, "books"), (-0.6, 0.66, 3.42, 4.6, "plant"), (0.44, 0.66, 3.42, 4.6, "lamp")]
    west = [(-1.25, 0.72, 1.05, 2.15, "plant"), (0.2, 0.72, 1.05, 2.15, "books")]
    east = [(-1.1, 0.72, 3.3, 4.5, "cat"), (-1.1, 0.72, 1.05, 2.15, "cafe")]
    north = [(-1.85, 0.7, 3.42, 4.6, "lamp"), (-0.3, 0.7, 3.42, 4.6, "books"), (1.25, 0.7, 3.42, 4.6, "plant"), (-1.85, 0.7, 1.05, 2.15, "cafe"), (1.25, 0.7, 1.05, 2.15, "lamp")]

    def holes(windows: list) -> list:
        return [(round(a - w / 2, 3), round(a + w / 2, 3), y0, y1) for a, w, y0, y1, _k in windows]
    h.wall((x0, x1), (foot, top), (front, 0), brick, "brick", holes(south) + [(d0 - 0.02, d1 + 0.02, foot, door_top)])
    h.wall((x0, x1), (foot, top), (back, 0), brick2, "brick", holes(north), facing="north")
    h.wall((x1, 0), (foot, top), (back, front), brick, "brick", holes(east), facing="east")
    h.wall((x0, 0), (foot, top), (back, front), brick, "brick", holes(west), facing="west")
    h.hall(dx, 0.5, front, 1.08, 2.32, 0.08)
    for place, facing, windows in ((front, "south", south), (x0, "west", west), (x1, "east", east), (back, "north", north)):
        for a, w, y0, y1, kind in windows:
            street_window(h, a, place, w, (y0, y1), kind, facing, bars=(1, 1), box="geranium" if facing == "south" and y0 > 3 and a < 0 else "", key=facing != "north")
    # Corner stones, long and short in turn.
    quoins(h, [(x0, front - 1), (x0, front), (x0 + 1, front)], (foot + 0.03, top - 0.42))
    quoins(h, [(x0 + 1, back), (x0, back), (x0, back + 1)], (foot + 0.03, top - 0.42))
    quoins(h, [(x1, back + 1), (x1, back), (x1 - 1, back)], (foot + 0.03, top - 0.42))
    # ---- the belt between the floors, and the cornice with its brackets
    ring = [(x0, back), (x0, front), (x1, front), (x1, back)]
    h.sweep(ring, [(0.0, belt), (0.05, belt), (0.05, belt + 0.1), (0.1, belt + 0.14), (0.1, belt + 0.2), (0.0, belt + 0.23)], STONE, "trim", closed=True)
    h.sweep(ring, [(0.0, top - 0.16), (0.045, top - 0.16), (0.045, top)], CREAM, "trim", closed=True)
    h.sweep(ring, [(0.045, top), (0.045, top + 0.3), (0.2, top + 0.34), (0.22, top + 0.42), (0.24, top + 0.44), (0.24, top + 0.52), (0.0, top + 0.6), (-0.1, top + 0.6)], CREAM, "trim", closed=True)
    h.sweep(ring, [(-0.1, top + 0.6), (-0.1, top + 0.2)], shade(CREAM, 0.8), "plaster", closed=True)
    for k in range(9):
        x = x0 + 0.12 + k * 0.42
        h.bracket(x, top + 0.34, front + 0.045, 0.19, 0.34, 0.085, WEST_BLUE)
    for z in (back + 0.15, -1.35, -0.72, -0.09, 0.54, front - 0.12):
        h.bracket(z, top + 0.34, x0 - 0.045, 0.19, 0.34, 0.085, WEST_BLUE, "west")
    for z in (back + 0.15, -1.35, -0.72, -0.2):
        h.bracket(z, top + 0.34, x1 + 0.045, 0.19, 0.34, 0.085, WEST_BLUE, "east")
    # ---- the flat roof: tar, a hatch, the chimney
    h.span((x0 + 0.1, x1 - 0.1), (top + 0.1, top + 0.22), (back + 0.1, front - 0.1), "6b6f78", "plaster", drop="bnsew")
    h.span((0.6, 1.5), (top + 0.22, top + 0.85), (-1.7, -0.9), "a9584a", "plaster", bevel=0.02, drop="b")
    h.span((0.52, 1.58), (top + 0.85, top + 0.93), (-1.78, -0.82), "5b6170", "metal", bevel=0.02)
    cx, cz = -2.3, -1.6
    h.span((cx - 0.26, cx + 0.26), (top + 0.2, top + 1.35), (cz - 0.26, cz + 0.26), "ffffff", "brick", drop="tb")
    for g, y0, y1, c, paint in ((0.04, 1.08, 1.17, "f2d9cc", "brick"), (0.08, 1.17, 1.33, "ffffff", "brick"), (0.05, 1.33, 1.4, STONE, "plaster")):
        h.span((cx - 0.26 - g, cx + 0.26 + g), (top + y0, top + y1), (cz - 0.26 - g, cz + 0.26 + g), c, paint, bevel=0.014)
    for s in (-0.12, 0.12):
        h.lathe((cx + s, top + 1.4, cz), [(0.09, 0), (0.075, 0.2), (0.1, 0.22), (0.1, 0.27), (0.06, 0.27)], "cf7a50", "plaster", sides=8, soft=35)
    # ---- the water tank on its legs, INN painted on it
    tx, tz, ty = -0.95, -0.75, top + 0.2
    for sx in (-1, 1):
        for sz in (-1, 1):
            h.rod((tx + sx * 0.58, ty, tz + sz * 0.58), (tx + sx * 0.46, ty + 1.1, tz + sz * 0.46), 0.05, WOOD_DARK, "grain", square=True)
        h.rod((tx + sx * 0.57, ty + 0.12, tz + 0.57), (tx - sx * 0.47, ty + 1.02, tz + 0.47), 0.022, IRON, "metal", sides=4)
        h.rod((tx + sx * 0.57, ty + 0.12, tz - 0.57), (tx + sx * 0.47, ty + 1.02, tz + 0.47), 0.022, IRON, "metal", sides=4)
    h.lathe((tx, ty + 1.08, tz), [(0.8, 0), (0.8, 0.09)], WOOD_DARK, "grain", sides=16)
    body = arc(tx, tz, 0.72, 180, -180, 20)
    h.sweep([(x, z) for x, z in reversed(body)][:-1], [(0.02, ty + 1.17), (0.0, ty + 1.8), (-0.03, ty + 2.42)], "c98f5c", "batten", closed=True)
    for y in (1.24, 1.37, 2.28):
        h.sweep([(x, z) for x, z in reversed(body)][:-1], [(0.028, ty + y), (0.034, ty + y + 0.045), (0.0, ty + y + 0.045)], IRON, "metal", closed=True)
    h.lathe((tx, ty + 2.4, tz), [(0.86, 0), (0.86, 0.04), (0.5, 0.33), (0.09, 0.62), (0.09, 0.7), (0.0, 0.76)], "5d6b8c", "metal", sides=16, soft=30)
    h.tube([(tx + 0.5, ty + 2.68, tz + 0.52), (tx + 0.62, ty + 2.4, tz + 0.66), (tx + 0.6, ty, tz + 0.75)], 0.018, IRON, sides=4, paint="metal")
    for letter, turn in (("I", -28), ("N", 2), ("N", 43)):             # one by one round the staves
        with h.turned(turn, tx, tz):
            h.words(letter, (tx, ty + 1.84, tz + 0.735), 0.66, "fff3d6")
    # ---- the oriel tower on the street corner
    ox, oz, r = 1.86, 0.62, 0.86
    ap = r                                                             # to a side's middle; its corners are a little further
    corner = ap / math.cos(math.radians(22.5))
    path = arc(ox, oz, corner, -112.5, 157.5, 6)
    lo, hi = 3.02, 5.42
    cone = arc(ox, oz, corner, -112.5, 157.5, 18)
    h.sweep(cone, [(-0.9, lo - 0.54), (-0.43, lo - 0.54), (-0.38, lo - 0.5), (-0.38, lo - 0.42), (-0.24, lo - 0.27), (-0.02, lo - 0.14)], CREAM, "plaster", soft=40, caps=False)
    h.sweep(cone, [(-0.02, lo - 0.14), (0.05, lo - 0.12), (0.05, lo), (-0.1, lo)], CREAM, "trim", caps=False)
    h.sweep(path, [(0.02, lo), (0.07, lo + 0.03), (0.07, lo + 0.09), (0.0, lo + 0.12)], CREAM, "trim")
    for k, turn in enumerate((-90, -45, 0, 45, 90, 135)):
        wide = 2 * ap * math.tan(math.radians(22.5))
        with h.turned(turn, ox, oz):
            z = oz + ap
            seen = turn in (-45, 0, 45, 90)
            y0, y1 = lo + 0.62, hi - 0.42
            h.wall((ox - wide / 2, ox + wide / 2), (lo + 0.1, hi), (z, 0), WEST_BLUE, "trim", [(ox - 0.21, ox + 0.21, y0, y1)] if seen else [])
            if not seen:
                h.span((ox - 0.24, ox + 0.24), (lo + 0.2, hi - 0.16), (z, z + 0.022), "4a7cc4", "trim", bevel=0.014, drop="n")
            else:
                h.window(ox, z, 0.42, (y0, y1), ("lamp", "plant", "cat", "books")[k - 1], frame=CREAM, sash=CREAM, bars=(0, 1), casing=0.05, sill=False)
                h.span((ox - 0.29, ox + 0.29), (y0 - 0.07, y0), (z, z + 0.06), CREAM, bevel=0.012, drop="n")
                h.span((ox - 0.24, ox + 0.24), (lo + 0.2, y0 - 0.14), (z, z + 0.022), "4a7cc4", "trim", bevel=0.014, drop="n")
                h.span((ox - 0.24, ox + 0.24), (y1 + 0.12, y1 + 0.26), (z, z + 0.022), "4a7cc4", "trim", bevel=0.014, drop="n")
        a = math.radians(turn - 22.5)
        px, pz = ox + math.sin(a) * corner, oz + math.cos(a) * corner
        if turn > -90:
            h.pole((px, lo + 0.1, pz), 0.05, hi - lo - 0.1, CREAM, sides=6)
    h.sweep(path, [(0.0, hi - 0.06), (0.05, hi - 0.06), (0.05, hi + 0.06), (0.17, hi + 0.12), (0.19, hi + 0.2), (0.0, hi + 0.24)], CREAM, "trim")
    # Its bell-shaped roof in fish scales, and a brass finial.
    bell = [(corner + 0.17, 0.0), (corner + 0.02, 0.16), (corner - 0.2, 0.42), (corner - 0.36, 0.8), (corner - 0.56, 1.22), (0.11, 1.74), (0.07, 1.8)]
    full = arc(ox, oz, 1.0, -157.5, 202.5, 8)[:-1]
    h.sweep(full, [((b - 1.0) * math.cos(math.radians(22.5)), hi + 0.2 + u) for b, u in bell], "6d7396", "scale", closed=True, soft=30, origin=hi + 0.2)
    for x, z in full:                                                  # lead on its ridges
        way = (x - ox, z - oz)
        line = [(ox + way[0] * (b + 0.008), hi + 0.2 + u + 0.008, oz + way[1] * (b + 0.008)) for b, u in bell[:-1]]
        h.tube(line, 0.022, "59607c", sides=4, paint="metal")
    h.lathe((ox, hi + 1.96, oz), [(0.1, 0), (0.12, 0.06), (0.05, 0.12), (0.1, 0.22), (0.1, 0.28), (0.03, 0.36), (0.02, 0.7), (0.0, 0.74)], BRASS, "metal", sides=8)
    # ---- the doorway: cream piers, a head, the striped awning, a step
    for a, b in ((d0 - 0.17, d0), (d1, d1 + 0.17)):
        h.span((a, b), (0.0, door_top), (front - 0.08, front + 0.07), CREAM, bevel=0.012, drop="nb")
        h.span((a - 0.02, b + 0.02), (0.0, 0.24), (front, front + 0.095), CREAM, bevel=0.012, drop="nb")
    h.span((d0, d1), (2.24, 2.34), (front - 0.09, front + 0.05), CREAM, bevel=0.012, drop="n")
    h.span((d0 - 0.17, d1 + 0.17), (door_top - 0.04, door_top + 0.12), (front - 0.08, front + 0.08), CREAM, bevel=0.014, drop="n")
    with h._placed(dx, front, "south"):
        h._pane((-0.5, 0.5), (2.34, door_top - 0.04), -0.03, "hall")
    h.span((d0 - 0.2, d1 + 0.2), (0.0, 0.14), (front + 0.0, front + 0.42), "e6dac2", "block", bevel=0.022, drop="bn")
    h.span((d0 - 0.34, d1 + 0.34), (0.0, 0.07), (front + 0.42, front + 0.72), "dccfb6", "block", bevel=0.02, drop="bn")
    h.span((dx - 0.4, dx + 0.4), (0.14, 0.155), (front + 0.06, front + 0.38), "8a3b34", "plaster", drop="b", bevel=0.007)
    h.awning((dx - 0.8, dx + 0.8), (2.44, 2.9), (front + 0.03, front + 1.0), (WEST_BLUE, "f6f1e4"), 8)
    h.sign("THE INN", (0.42, 3.15, front + 0.0), 1.16, 0.3, "2b4b86", "ffe9b0", BRASS, deep=0.06)
    for x in (d0 - 0.25, d1 + 0.33):
        lantern(h, x, 1.88, front, 1.15)
    h.span((-0.12, 0.02), (1.36, 1.56), (front, front + 0.018), BRASS, "metal", bevel=0.006, drop="n")
    # ---- the neon blade sign on the west corner
    bx, bz0, bz1, by0, by1 = -2.42, front + 0.16, front + 0.78, 3.05, 5.0
    zc = (bz0 + bz1) / 2
    half = (bz1 - bz0) / 2
    line = [(zc - half, by0 + 0.2), (zc, by0), (zc + half, by0 + 0.2), (zc + half, by1)] + [(zc + half * math.cos(math.pi * k / 6), by1 + half * math.sin(math.pi * k / 6)) for k in range(1, 6)] + [(zc - half, by1)]
    for side in (-1, 1):
        h.plate(line, bx, bx + side * 0.075, "24418a", "plaster", facing="east", bevel=0.016)
        inner = [(zc + (z - zc) * 0.86, (by0 + by1) / 2 + (y - (by0 + by1) / 2) * 0.955) for z, y in line]
        with h.neon(PINK):
            h.tube([(bx + side * 0.085, y, z) for z, y in inner], 0.014, "ff86b8", closed=True, sides=5)
        with h.neon("ffc861"):
            for k, letter in enumerate("INN"):
                h.words(letter, (bx + side * 0.079, by1 - 0.18 - k * 0.58, zc), 0.52, "fff2d0", 0.42, facing="east" if side > 0 else "west")
    h.bulbs([(bx, y, z + (0.012 if z > zc else -0.012)) for z, y in line[2:-1]], 0.03)
    h.bulbs([(bx, by0 + 0.2 + (by1 - by0 - 0.2) * k / 6, bz1 + 0.006) for k in range(1, 6)], 0.03)
    for y in (by0 + 0.35, by1 - 0.05):
        h.rod((bx, y, front), (bx, y, bz0 + 0.02), 0.025, IRON, "metal")
        h.span((bx - 0.07, bx + 0.07), (y - 0.07, y + 0.07), (front, front + 0.025), IRON, "metal", drop="n")
    # ---- the painted wall on the west side
    with h._placed(-0.5, x0, "west"):
        h.span((-1.12, 1.12), (3.25, 4.86), (0.0, 0.012), "3d64a6", "plaster", drop="nsewtb".replace("s", ""))
        for y0, y1 in ((3.31, 3.34), (4.77, 4.8)):
            h.span((-1.06, 1.06), (y0, y1), (0.012, 0.016), "f3d489", "plaster", drop="nsewtb".replace("s", ""))
        moon = [(-0.66 + 0.3 * math.cos(a), 4.35 + 0.3 * math.sin(a)) for a in [math.radians(60 + 240 * k / 9) for k in range(10)]]
        moon += [(-0.56 + 0.2 * math.cos(a), 4.35 + 0.2 * math.sin(a)) for a in [math.radians(285 - 210 * k / 7) for k in range(8)]]
        h.plate(moon, 0.012, 0.017, "f8dc8e", "plaster")
        for sx, sy, s in ((-0.2, 4.6, 0.08), (0.86, 4.56, 0.07), (-0.94, 3.98, 0.05), (0.9, 3.5, 0.05)):
            h.plate([(sx + (s if k % 2 == 0 else s * 0.42) * math.sin(math.pi * k / 5), sy + (s if k % 2 == 0 else s * 0.42) * math.cos(math.pi * k / 5)) for k in range(10)], 0.012, 0.017, "f8dc8e", "plaster")
        h.words("Sleep", (0.28, 4.3, 0.013), 0.5, "fbf0d8", 1.1)
        h.words("well!", (0.2, 3.74, 0.013), 0.5, "fbf0d8", 1.1)
    # ---- the iron fire escape on the east side, a cat asleep beside a flower pot
    fx0, fx1, fz0, fz1, fy = x1 + 0.03, 2.9, -1.86, -0.38, 3.0
    for k in range(5):
        a = fx0 + (fx1 - fx0) * k / 4
        h.span((a - 0.03, a + 0.03), (fy, fy + 0.035), (fz0, fz1), IRON, "metal", drop="b")
    for z in (fz0, fz1):
        h.span((fx0, fx1), (fy - 0.05, fy + 0.035), (z - 0.025, z + 0.025), IRON, "metal")
        h.rod((x1, fy - 0.6, z), (fx1 - 0.06, fy - 0.03, z), 0.022, IRON, "metal", sides=4)
    rails = [(fx0, fz0), (fx1, fz0), (fx1, fz1), (fx0, fz1)]
    for y, rr in ((0.8, 0.024), (0.42, 0.014)):
        h.tube([(x, fy + y, z) for x, z in rails], rr, IRON, sides=5, paint="metal")
    for k in range(9):
        z = fz0 + (fz1 - fz0) * k / 8
        h.rod((fx1, fy, z), (fx1, fy + 0.8, z), 0.011 if 0 < k < 8 else 0.024, IRON, "metal", sides=4)
    for z in (fz1 - 0.02, fz1 - 0.4):                                  # the ladder down, and one up to the roof
        h.rod((fx1 - 0.1, 0.9, z), (fx1 - 0.1, fy + 0.02, z), 0.02, IRON, "metal", sides=4)
    for k in range(7):
        h.rod((fx1 - 0.1, 1.05 + k * 0.29, fz1 - 0.02), (fx1 - 0.1, 1.05 + k * 0.29, fz1 - 0.4), 0.014, IRON, "metal", sides=4)
    cat = (2.62, fy + 0.035, -0.75)
    fur = "e8923c"
    h.ball((cat[0], cat[1] + 0.1, cat[2]), 0.15, fur, "plaster", sides=10, squash=(1.0, 0.72, 1.5))
    h.ball((cat[0] + 0.03, cat[1] + 0.14, cat[2] + 0.2), 0.095, fur, "plaster", sides=8)
    for s in (-1, 1):
        h.lathe((cat[0] + 0.03 + s * 0.05, cat[1] + 0.2, cat[2] + 0.2), [(0.032, 0), (0.0, 0.07)], fur, "plaster", sides=4)
    h.tube([(cat[0] + 0.02, cat[1] + 0.06, cat[2] - 0.2), (cat[0] + 0.14, cat[1] + 0.05, cat[2] - 0.14), (cat[0] + 0.17, cat[1] + 0.05, cat[2] + 0.04), (cat[0] + 0.13, cat[1] + 0.05, cat[2] + 0.16)], 0.028, "c96f27", sides=5, paint="plaster")
    pot(h, 2.55, -1.55, fy + 0.035, 0.7, "cf7a50", "geranium")
    pot(h, 2.76, -1.2, fy + 0.035, 0.5, "6f94ad", "daisy")
    # ---- signs of life: a bench, a brass luggage cart, clipped trees, flowers along the foot
    for y, z in ((0.44, front + 0.3), (0.44, front + 0.42), (0.44, front + 0.54)):
        h.span((-1.86, -0.62), (y, y + 0.035), (z - 0.05, z + 0.05), WEST_BLUE, "grain", bevel=0.008)
    for y in (0.6, 0.74):
        h.span((-1.86, -0.62), (y, y + 0.1), (front + 0.2, front + 0.23), WEST_BLUE, "grain", bevel=0.008)
    for x in (-1.76, -0.72):
        h.tube([(x, 0.0, front + 0.6), (x, 0.42, front + 0.55), (x, 0.43, front + 0.22), (x, 0.0, front + 0.16)], 0.022, IRON, sides=5, paint="metal")
        h.tube([(x, 0.43, front + 0.24), (x, 0.86, front + 0.18)], 0.022, IRON, sides=5, paint="metal")
        h.tube([(x, 0.42, front + 0.55), (x, 0.64, front + 0.54), (x, 0.65, front + 0.22)], 0.018, IRON, sides=5, paint="metal")
    lx, lz = 1.98, front + 0.62
    h.span((lx - 0.34, lx + 0.34), (0.13, 0.17), (lz - 0.23, lz + 0.23), "8a3b34", "plaster", bevel=0.01)
    h.tube([(lx - 0.35, 0.15, lz + 0.24), (lx + 0.35, 0.15, lz + 0.24), (lx + 0.35, 0.15, lz - 0.24), (lx - 0.35, 0.15, lz - 0.24)], 0.02, BRASS, closed=True, paint="metal")
    for s in (-1, 1):
        h.tube([(lx - 0.32, 0.15, lz + s * 0.21)] + [(lx - 0.32 * math.cos(math.pi * k / 6), 1.12 + 0.26 * math.sin(math.pi * k / 6), lz + s * 0.21) for k in range(7)] + [(lx + 0.32, 0.15, lz + s * 0.21)], 0.017, BRASS, paint="metal")
        for sx in (-0.27, 0.27):
            h.lathe((lx + sx, 0.065, lz + s * 0.17), [(0.062, -0.02), (0.062, 0.02)], INK, "plain", sides=8, axis="south")
    h.rod((lx, 1.38, lz - 0.21), (lx, 1.38, lz + 0.21), 0.017, BRASS, "metal")
    for (a, b, y0, y1, z0, z1, c) in ((-0.28, 0.2, 0.17, 0.45, -0.17, 0.17, "7c4a86"), (-0.2, 0.26, 0.45, 0.68, -0.15, 0.13, "d98a3c"), (-0.1, 0.16, 0.68, 0.84, -0.1, 0.1, "3f9a8c")):
        h.span((lx + a, lx + b), (y0, y1), (lz + z0, lz + z1), c, "plaster", bevel=0.022)
        for s in (0.22, 0.78):
            m = lx + a + (b - a) * s
            h.span((m - 0.018, m + 0.018), (y0, y1 + 0.004), (lz + z0 - 0.004, lz + z1 + 0.004), shade(c, 0.6), "grain")
        h.tube([(lx + (a + b) / 2 - 0.05, y1 - 0.01, lz), (lx + (a + b) / 2 - 0.04, y1 + 0.035, lz), (lx + (a + b) / 2 + 0.04, y1 + 0.035, lz), (lx + (a + b) / 2 + 0.05, y1 - 0.01, lz)], 0.01, shade(c, 0.6), sides=4)
    for x, z in ((-0.2, front + 0.35), (1.5, front + 0.26)):
        h.lathe((x, 0.0, z), [(0.13, 0), (0.15, 0.03), (0.17, 0.3), (0.19, 0.31), (0.19, 0.36), (0.15, 0.36)], "2f4f92", "plaster", sides=10, soft=35)
        h.rod((x, 0.34, z), (x, 0.72, z), 0.018, WOOD_DARK, "grain")
        h.bush((x, 0.6, z), 0.2, "bush", cards=6)
        h.leaf("geranium", (x, 0.4, z + 0.06), 0.34, 0.2, 0, -10)
    side = 0.1
    h.tufts((back, front - 0.2), x0 - side - 0.02, along="z", way=-1, kinds=("tuft", "hosta", "lavender"), gap=0.24, size=(0.16, 0.28))
    h.tufts((x0, x1), back - side, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.3, size=(0.14, 0.24))
    h.tufts((back, 0.4), x1 + side + 0.03, along="z", way=1, kinds=("tuft", "hosta", "sprig"), gap=0.26, size=(0.16, 0.28))
    h.tufts((x0 + 0.05, d0 - 0.4), front + side, along="x", way=1, kinds=("tuft", "hosta", "lavender"), gap=0.22, size=(0.14, 0.24))
    h.bush((x1 + 0.3, -0.03, 0.35), 0.26, "hydrangea", cards=5, half="w")
    h.bush((x0 - 0.12, -0.03, 0.75), 0.16, "bush2", cards=4, half="e")
    h.vine([(0.55, 0.1, back - 0.02), (0.5, 1.2, back - 0.02), (0.6, 2.4, back - 0.02), (0.45, 3.4, back - 0.02), (0.6, 4.3, back - 0.02)], ("ivy", "ivy", "bush2"), (0.56, 0.26), facing=180, spread=0.2, out=0.015, gap=0.16, lift=0.008)
    h.tube([(x1 - 0.42, top + 0.05, back - 0.06), (x1 - 0.42, 0.12, back - 0.06), (x1 - 0.42, 0.06, back - 0.16)], 0.04, "7d8790", sides=6, paint="metal")
    leaf_door(h, "home", "2f56a0", "274a8c", "hall", bars=(1, 1), low=1.02)
    return h


# ====================================================================== shop: Records & Radio
def shop() -> Street:
    """A record store with a radio studio over it, on the West side: a blue cast-iron shopfront full of records under a
    striped awning, a giant record in its round parapet, the station's mast sending from the roof, a painted side wall."""
    h = Street("RecordsAndRadio", seed=34)
    brick, brick2 = "ffe6cc", "f0d2bd"
    x0, x1, back, front = -3.0, 3.0, -2.05, 1.687
    roof, sh = 4.72, 5.5                                               # the roof, and the front's shoulders
    dx, d0, d1 = 1.5, 0.97, 2.03
    w0, w1, sill, head = -2.7, 0.56, 0.66, 2.5                         # the big window
    # ---- walls
    h.sweep([(3.15, front - 0.24), (x1, front - 0.24), (x1, back), (x0, back), (x0, front - 0.24), (-3.15, front - 0.24)][1:-1], [(0.06, 0.0), (0.06, 0.32), (0.035, 0.37), (0.0, 0.38)], "f3e9d8", "block")
    upper = [(-1.95, 0.72, 4.02, 4.52, "plant"), (1.95, 0.72, 4.02, 4.52, "lamp")]
    studio = (-0.62, 0.62, 3.98, 4.74)
    h.wall((-3.15, 3.15), (2.95, sh), (front, 0), brick, "brick", [(a - w / 2, a + w / 2, y0, y1 + w / 2) for a, w, y0, y1, _k in upper] + [studio], origin=0.38, reveal=0.085)
    for (a, b, y0) in ((-3.15, w0 - 0.2, 0.0), (d1 + 0.16, 3.15, 0.0)):
        h.wall((a, b), (0.38, 2.95), (front, 0), brick, "brick", origin=0.38)
        h.span((a - 0.03 if a < 0 else a, b if a < 0 else b + 0.03), (0.0, 0.4), (front - 0.27, front + 0.05), "f3e9d8", "block", bevel=0.02, drop="nb")
    for way in (-1, 1):                                                # the false front's sides and back
        h.wall((way * 3.15, 0), (0.38, sh), (front - 0.24, front), brick, "brick", facing="east" if way > 0 else "west", origin=0.38)
    h.wall((-3.15, 3.15), (roof - 0.2, sh), (front - 0.24, 0), brick2, "brick", facing="north", origin=0.38)
    for way in (-1, 1):
        h.wall(tuple(sorted((way * 3.15, way * x1))), (0.0, roof - 0.2), (front - 0.24, 0), brick2, "brick", facing="north", origin=0.38)
    east = [(-1.25, 0.72, 3.0, 3.75, "books"), (0.35, 0.72, 3.0, 3.75, "lamp")]
    north = [(-1.6, 0.86, 2.9, 3.7, "books"), (0.2, 0.86, 2.9, 3.7, "plant"), (1.9, 0.86, 2.9, 3.7, "lamp"), (-1.6, 0.86, 1.05, 2.05, "shop")]

    def holes(windows: list) -> list:
        return [(round(a - w / 2, 3), round(a + w / 2, 3), y0, y1) for a, w, y0, y1, _k in windows]
    h.wall((x1, 0), (0.38, roof + 0.3), (back, front - 0.24), brick, "brick", [(a - w / 2, a + w / 2, y0, y1 + 0.001) for a, w, y0, y1, _k in east], facing="east", origin=0.38)
    h.wall((x0, 0), (0.38, roof + 0.3), (back, front - 0.24), brick, "brick", facing="west", origin=0.38)
    h.wall((x0, x1), (0.38, roof + 0.3), (back, 0), brick2, "brick", holes(north), facing="north", origin=0.38)
    for a, w, y0, y1, kind in upper:
        h.window(a, front, w, (y0, y1), kind, frame=WEST_BLUE, sash=CREAM, head="arch", bars=(1, 1), casing=0.055, sill=False, deep=0.085)
        h.arch((a, y1), w / 2, w / 2 + 0.23, front - 0.085, front + 0.02, shade(STONE, 0.72), "plaster", sides=10)
        h.arch((a, y1), w / 2 + 0.06, w / 2 + 0.24, front, front + 0.05, STONE, "plaster", sides=7, blocks=0.05)
        h.span((a - w / 2 - 0.14, a + w / 2 + 0.14), (y0 - 0.1, y0 - 0.015), (front - 0.03, front + 0.11), STONE, "plaster", bevel=0.014, drop="n")
    for a, w, y0, y1, kind in east:
        street_window(h, a, x1, w, (y0, y1), kind, "east")
    for a, w, y0, y1, kind in north:
        street_window(h, a, back, w, (y0, y1), kind, "north", key=False)
    # ---- the studio window over the sign, its ON AIR box lit red
    h.window(0.0, front, 1.24, (3.98, 4.74), "hall", frame=WEST_BLUE, sash=CREAM, bars=(2, 0), casing=0.055, sill=False, deep=0.085)
    h.span((-0.8, 0.8), (3.88, 3.965), (front - 0.03, front + 0.11), STONE, "plaster", bevel=0.014, drop="n")
    h.span((-0.52, 0.52), (4.8, 5.04), (front, front + 0.13), "26262e", "metal", bevel=0.02, drop="n")
    with h.neon(RED):
        h.words("ON AIR", (0.0, 4.92, front + 0.132), 0.21, "ff7a68", 0.86)
        h.tube([(-0.48, 4.84, front + 0.135), (0.48, 4.84, front + 0.135), (0.48, 5.0, front + 0.135), (-0.48, 5.0, front + 0.135)], 0.01, "ff7a68", closed=True, sides=4)
    # ---- the cornice, the round parapet and the giant record in it
    h.sweep([(-3.15, front - 0.24), (-3.15, front), (3.15, front), (3.15, front - 0.24)], [(0.0, 5.2), (0.05, 5.21), (0.05, 5.28), (0.1, 5.33), (0.1, 5.42), (0.0, 5.45)], CREAM, "trim")
    dentils(h, (-3.05, 3.05), (5.12, 5.2), (front, front + 0.055), 17, CREAM)
    cy, r = 6.14, 1.12
    low = math.asin((sh - cy) / r)
    ring = [(r * math.cos(low + (math.pi - 2 * low) * k / 22), cy + r * math.sin(low + (math.pi - 2 * low) * k / 22)) for k in range(23)]
    h.plate(ring, front - 0.24, front, brick, "brick", back=True)
    h.arch((0.0, cy), r - 0.015, r + 0.13, front - 0.3, front + 0.07, CREAM, "trim", sides=22, start=low + 0.02, end=math.pi - low - 0.02)
    for way in (-1, 1):
        a, b = sorted((way * (r * math.cos(low) + 0.04), way * 3.2))
        h.span((a, b), (sh, sh + 0.13), (front - 0.3, front + 0.07), CREAM, bevel=0.02)
        h.span(tuple(sorted((way * 2.86, way * 3.22))), (sh + 0.13, sh + 0.24), (front - 0.3, front + 0.07), CREAM, bevel=0.02, drop="b")
        h.lathe((way * 3.04, sh + 0.24, front - 0.115), [(0.13, 0), (0.05, 0.05), (0.15, 0.2), (0.1, 0.32), (0.0, 0.36)], "f7a838", "metal", sides=10)
    z = front + 0.1
    h.lathe((0.0, cy, z), [(0.98, -0.1), (0.98, 0.05), (0.955, 0.07), (0.92, 0.07), (0.9, 0.055), (0.76, 0.055), (0.74, 0.07), (0.72, 0.055), (0.58, 0.055), (0.56, 0.07), (0.54, 0.055), (0.43, 0.055)], "2c2c36", "metal", sides=28, axis="south", soft=20)
    h.lathe((0.0, cy, z + 0.02), [(0.42, 0.0), (0.42, 0.055), (0.4, 0.06)], "f0b83e", "plaster", sides=24, axis="south", soft=20)
    h.disc(0.0, cy, z + 0.082, 0.3, "d2442f", 20)
    h.note(-0.12, cy - 0.12, z + 0.084, 0.3, "fff3d6", pair=True)
    for rr, hue, day in ((1.03, CYAN, "7fdcff"), (0.47, PINK, "ff86b8")):
        with h.neon(hue):
            h.tube([(rr * math.cos(2 * math.pi * k / 26), cy + rr * math.sin(2 * math.pi * k / 26), z + 0.075 if rr < 1 else z + 0.03) for k in range(26)], 0.02, day, closed=True, sides=4)
    # ---- the name over the awning: neon letters on a black board, bulbs all round
    sy, sw, sth = 3.42, 4.6, 0.6
    h.span((-sw / 2, sw / 2), (sy - sth / 2, sy + sth / 2), (front, front + 0.13), BRASS, "metal", bevel=0.02, drop="n")
    h.span((-sw / 2 + 0.09, sw / 2 - 0.09), (sy - sth / 2 + 0.09, sy + sth / 2 - 0.09), (front + 0.12, front + 0.134), "1d2036", "plaster", drop="nsewtb".replace("s", ""))
    with h.neon(PINK):
        h.words("RECORDS & RADIO", (0.0, sy - 0.005, front + 0.137), 0.43, "ffa3c6", sw - 0.42)
    h.bulbs([(-sw / 2 + 0.045 + (sw - 0.09) * k / 17, sy + s * (sth / 2 - 0.045), front + 0.13) for s in (-1, 1) for k in range(18)] + [(s * (sw / 2 - 0.045), sy, front + 0.13) for s in (-1, 1)], 0.03)
    # ---- the blue shopfront: a panelled foot, slim iron columns, a beam; the awning
    h.span((w0 - 0.2, w0), (0.0, 2.95), (front - 0.3, front + 0.06), WEST_BLUE, bevel=0.014, drop="nb")
    h.span((w1, d0 - 0.13), (0.0, 2.95), (front - 0.06, front + 0.06), WEST_BLUE, bevel=0.014, drop="nb")
    h.span((d1 + 0.01, d1 + 0.17), (0.0, 2.95), (front - 0.08, front + 0.06), WEST_BLUE, bevel=0.014, drop="nb")
    h.span((d0 - 0.13, d0 - 0.01), (0.0, 2.95), (front - 0.08, front + 0.03), WEST_BLUE, bevel=0.012, drop="nb")
    for a, b in ((w0 - 0.2, w0), (w1, d0 - 0.13), (d1 + 0.01, d1 + 0.17)):
        h.span((a - 0.02, b + 0.02), (0.0, 0.34), (front, front + 0.085), "2f5a9c", bevel=0.014, drop="nb")
        h.span((a - 0.025, b + 0.025), (2.42, 2.54), (front, front + 0.09), CREAM, bevel=0.016, drop="n")
        h.span(((a + b) / 2 - 0.035, (a + b) / 2 + 0.035), (0.5, 2.3), (front + 0.06, front + 0.074), "5b8bd0", bevel=0.006, drop="n")
    h.span((w0 - 0.2, d1 + 0.17), (2.6, 2.95), (front - 0.08, front + 0.05), WEST_BLUE, bevel=0.012, drop="n")
    h.span((w0, w1), (0.0, sill), (front - 0.06, front + 0.02), WEST_BLUE, drop="nb")
    for k in range(4):
        a = w0 + 0.07 + k * (w1 - w0 - 0.02) / 4
        h.span((a, a + (w1 - w0) / 4 - 0.13), (0.16, sill - 0.13), (front + 0.02, front + 0.036), "4a7cc4", bevel=0.012, drop="n")
    h.span((w0 - 0.02, w1 + 0.02), (sill - 0.06, sill + 0.02), (front - 0.08, front + 0.13), CREAM, bevel=0.018, drop="n")
    h.span((w0, w1), (head, 2.62), (front - 0.08, front + 0.02), WEST_BLUE, drop="nt")
    # The window's own little room: a lit back wall, a floor, records in racks, a turntable, a wooden radio.
    zb = front - 0.52
    n = 3
    for k in range(n):
        a, b = w0 + (w1 - w0) * k / n, w0 + (w1 - w0) * (k + 1) / n
        with h._placed((a + b) / 2, zb, "south"):
            h._pane(((a - b) / 2, (b - a) / 2), (sill, head), 0.0, ("books", "hall", "books")[k], flip=k == 2)
    h.span((w0, w1), (sill - 0.05, sill), (zb, front - 0.06), "b98a5c", "grain", drop="nsewb")
    h.span((w0, w1), (head, head + 0.02), (zb, front - 0.06), "f1e6d0", "plaster", drop="nsewt")
    for x, way in ((w0, 1), (w1, -1)):
        h.wall((x, 0), (sill, head), (zb, front - 0.05), "e9d9bd", "plaster", facing="east" if way > 0 else "west")
    h.lamp(-1.9, head - 0.12, front - 0.2, 0.7)
    h.lamp(-0.25, head - 0.12, front - 0.2, 0.7)
    for x in (-1.9, -1.07, -0.25):
        h.lathe((x, head - 0.1, front - 0.24), [(0.075, 0), (0.05, 0.05), (0.02, 0.1)], BRASS, "metal", sides=8, soft=30)
    sleeves = ["e2543a", "2fa7c4", "f0bb45", "7a58c8", "35a86c", "f1e8d6", "f0609c", "3b62b0"]
    k = 0
    for row, (y, z, count) in enumerate(((sill + 0.02, front - 0.2, 6), (sill + 0.62, front - 0.36, 7))):
        h.span((w0 + 0.02, w1 - 0.02), (y - 0.02, y + 0.03), (z - 0.07, z + 0.05), WOOD, "grain", drop="b")
        for i in range(count):
            x = w0 + 0.27 + i * (w1 - w0 - 0.54) / (count - 1)
            if row == 0 and i in (2, 5):
                continue
            c = sleeves[k % len(sleeves)]
            with h.moved(x, y + 0.03, z), h.tilted(9, (0, 0, 0)):
                h.span((-0.2, 0.2), (0.0, 0.4), (-0.018, 0.0), c, "plaster", drop="nb")
                kind = k % 4
                ink = "26262e" if kind != 1 else "f8efd9"
                if kind == 0:
                    h.disc(0.0, 0.2, 0.003, 0.15, ink, 12)
                    h.disc(0.0, 0.2, 0.005, 0.055, "f4dfa8", 8)
                elif kind == 1:
                    h.note(-0.07, 0.11, 0.003, 0.22, ink, pair=True)
                elif kind == 2:
                    for s in range(3):
                        h.flat([(-0.2, 0.06 + s * 0.11), (0.2, 0.12 + s * 0.11), (0.2, 0.17 + s * 0.11), (-0.2, 0.11 + s * 0.11)], 0.003, "f8efd9")
                else:
                    h.flat([(0.15 * (1 if j % 2 == 0 else 0.42) * math.sin(math.pi * j / 5), 0.2 + 0.15 * (1 if j % 2 == 0 else 0.42) * math.cos(math.pi * j / 5)) for j in range(10)], 0.003, "f8efd9")
            k += 1
    tx, tz = w0 + 0.27 + 2 * (w1 - w0 - 0.54) / 5, front - 0.23        # the turntable
    h.span((tx - 0.24, tx + 0.24), (sill, sill + 0.13), (tz - 0.17, tz + 0.17), WOOD_DARK, "grain", bevel=0.015, drop="b")
    h.lathe((tx - 0.03, sill + 0.13, tz), [(0.155, 0), (0.155, 0.02), (0.06, 0.022)], "24242c", "metal", sides=14, soft=30)
    h.lathe((tx - 0.03, sill + 0.15, tz), [(0.055, 0), (0.055, 0.006)], "e2543a", "plaster", sides=8)
    h.tube([(tx + 0.18, sill + 0.13, tz - 0.12), (tx + 0.18, sill + 0.2, tz - 0.12), (tx + 0.06, sill + 0.17, tz + 0.05)], 0.011, "e8edf2", sides=4, paint="metal")
    rx, rz = w1 - 0.27, front - 0.24                                   # the round-topped radio
    dome = [(-0.17, 0.0), (0.17, 0.0), (0.17, 0.24)] + [(0.17 * math.cos(math.pi * j / 8), 0.24 + 0.17 * math.sin(math.pi * j / 8)) for j in range(1, 8)] + [(-0.17, 0.24)]
    h.plate([(rx + a, sill + u) for a, u in dome], rz - 0.12, rz + 0.1, "a4622f", "grain", bevel=0.015)
    h.plate([(rx + a * 0.68, sill + 0.17 + (u - 0.0) * 0.52) for a, u in dome], rz + 0.1, rz + 0.106, "e8c98a", "plaster")
    for s in (-0.06, 0.0, 0.06):
        h.span((rx + s - 0.008, rx + s + 0.008), (sill + 0.18, sill + 0.38), (rz + 0.106, rz + 0.114), "7a4420", drop="nb")
    with h.neon(GOLD):
        h.disc(rx, sill + 0.1, rz + 0.103, 0.045, "ffe7a8", 10)
    for x in (w0 + (w1 - w0) / 3, w0 + 2 * (w1 - w0) / 3):              # slim glazing bars, a painted lintel light
        h.span((x - 0.022, x + 0.022), (sill, head), (front - 0.05, front - 0.005), WEST_BLUE, drop="ntb")
    h.span((w0, w1), (2.2, 2.245), (front - 0.05, front - 0.005), WEST_BLUE, drop="new")
    h.awning((w0 - 0.24, d1 + 0.2), (2.66, 3.02), (front + 0.04, front + 0.54), (WEST_BLUE, "f6f1e4"), 17, drop=0.2)
    # ---- the doorway
    h.hall(dx, 0.53, front, 1.14, 2.36, 0.085)
    h.span((d0 - 0.01, d1 + 0.01), (2.35, 2.44), (front - 0.08, front + 0.03), WEST_BLUE, bevel=0.01, drop="n")
    with h._placed(dx, front, "south"):
        h._pane((-0.53, 0.53), (2.44, 2.62), -0.04, "hall")
    h.span((d0 - 0.2, d1 + 0.2), (0.0, 0.05), (front + 0.0, front + 0.56), "eadfc8", "block", bevel=0.016, drop="bn")
    h.span((dx - 0.4, dx + 0.4), (0.05, 0.062), (front + 0.08, front + 0.42), "2b4b86", "plaster", drop="b")
    h.words("Come on in", (dx, 0.0625, front + 0.25), 0.15, "f6e3b0", 0.7, facing="up")
    leaf_door(h, "shop", "2f7a68", "27685a", "shop", bars=(0, 1), low=0.95, pull="note")
    for x in ((w1 + d0 - 0.13) / 2, d1 + 0.09):
        h.globe(x, 2.08, front + 0.16, 0.085)
        h.rod((x, 1.94, front + 0.06), (x, 1.94, front + 0.16), 0.016, BRASS, "metal")
    # ---- the brass guitar in lights on the east pier
    gx, gy, gz = 2.68, 2.02, front
    side = [(0.0, 0.11), (0.05, 0.21), (0.14, 0.285), (0.26, 0.31), (0.38, 0.285), (0.48, 0.225), (0.56, 0.2), (0.64, 0.215), (0.73, 0.235), (0.82, 0.22), (0.89, 0.16), (0.93, 0.07)]
    body = [(x, y) for y, x in side] + [(-x, y) for y, x in reversed(side)]
    h.plate([(gx + x, gy + y) for x, y in body], gz + 0.03, gz + 0.13, "e0923a", "grain", bevel=0.022)
    h.plate([(gx + x * 0.78, gy + 0.05 + y * 0.88) for x, y in body], gz + 0.13, gz + 0.136, "f4bd62", "grain")
    h.disc(gx, gy + 0.55, gz + 0.139, 0.09, "2a1c16", 12)
    h.span((gx - 0.12, gx + 0.12), (gy + 0.22, gy + 0.27), (gz + 0.13, gz + 0.16), "4a2c1c", "grain", bevel=0.006, drop="n")
    h.span((gx - 0.045, gx + 0.045), (gy + 0.66, gy + 1.72), (gz + 0.03, gz + 0.16), "6f4326", "grain", drop="n")
    for k in range(6):
        h.span((gx - 0.047, gx + 0.047), (gy + 0.86 + k * 0.14, gy + 0.873 + k * 0.14), (gz + 0.16, gz + 0.166), BRASS, "metal", drop="n")
    h.plate([(gx - 0.05, gy + 1.7), (gx + 0.05, gy + 1.7), (gx + 0.1, gy + 1.78), (gx + 0.085, gy + 2.08), (gx - 0.085, gy + 2.08), (gx - 0.1, gy + 1.78)], gz + 0.03, gz + 0.15, "b8762f", "grain", bevel=0.012)
    for k in range(3):
        for s in (-1, 1):
            h.ball((gx + s * 0.13, gy + 1.82 + k * 0.095, gz + 0.09), 0.026, BRASS, "metal", sides=6)
    for s in (-0.025, 0.0, 0.025):
        h.span((gx + s - 0.003, gx + s + 0.003), (gy + 0.25, gy + 1.75), (gz + 0.166, gz + 0.17), "fff6dc", "metal", drop="ntb")
    with h.neon(GOLD):
        h.tube([(gx + x * 1.13 + (0.03 if x > 0 else -0.03), gy - 0.06 + y * 1.1, gz + 0.09) for x, y in body[12:] + body[:12]], 0.015, "ffd06a", sides=4)
    # ---- the roof: tar, coping, the mast's hut, horns that play the station to the street
    h.sweep([(x1, front - 0.24), (x1, back), (x0, back), (x0, front - 0.24)], [(0.0, roof + 0.24), (0.05, roof + 0.25), (0.05, roof + 0.33), (-0.18, roof + 0.33), (-0.18, roof)], CREAM, "trim")
    h.span((x0 + 0.1, x1 - 0.1), (roof - 0.1, roof), (back + 0.1, front - 0.2), "696d76", "plaster", drop="bnsew")
    h.span((0.9, 1.9), (roof, roof + 0.55), (-1.5, -0.7), "8e98a4", "louvre", bevel=0.02, drop="b")
    h.span((0.84, 1.96), (roof + 0.55, roof + 0.62), (-1.56, -0.64), "a7b0ba", "metal", bevel=0.02)
    for way in (-1, 1):
        hx = way * 2.2
        h.rod((hx, sh + 0.1, front - 0.12), (hx, sh + 0.42, front - 0.12), 0.03, IRON, "metal")
        h.lathe((hx, sh + 0.47, front - 0.3), [(0.09, 0.0), (0.1, 0.12), (0.055, 0.17), (0.09, 0.3), (0.17, 0.42), (0.27, 0.5), (0.28, 0.52), (0.25, 0.51), (0.1, 0.36), (0.0, 0.3)], "5f8fd0" if way < 0 else "e4604c", "metal", sides=12, axis="south", soft=40)
    mx, mz = -1.6, -0.85
    h.span((mx - 0.5, mx + 0.5), (roof, roof + 0.16), (mz - 0.5, mz + 0.5), "b9b4aa", "plaster", bevel=0.03, drop="b")
    h.lattice((mx, roof + 0.16, mz), 5.0, 0.34, 0.06, [EAST_RED, "f6f1e4"], r=0.032, rungs=6)
    h.pole((mx, roof + 5.16, mz), 0.024, 0.75, EAST_RED, "metal", sides=5)
    ty = roof + 5.95
    with h.neon(RED):
        h.ball((mx, ty, mz), 0.09, "ff9a8c", sides=8)
    with h.neon(CYAN):
        for rr in (0.3, 0.52, 0.74):
            for way in (0, math.pi):
                h.tube([(mx + rr * math.cos(way + math.radians(-38 + 76 * k / 6)), ty + rr * math.sin(way + math.radians(-38 + 76 * k / 6)), mz) for k in range(7)], 0.022, "7fdcff", sides=4)
    for sx, sz in ((-1.25, 0.9), (1.4, 0.9), (0.0, -1.05)):
        h.rod((mx, roof + 3.4, mz), (mx + sx, roof + 0.02, mz + sz), 0.008, IRON, "metal", sides=3)
    # ---- the painted wall on the west side: a sunrise, a wave of music
    with h._placed(-0.32, x0, "west"):
        a0, a1, b0, b1 = -1.5, 1.5, 0.75, 4.25
        h.flat([(a0, b0), (a1, b0), (a1, b1), (a0, b1)], 0.01, "2c4f94")
        sx, sy = 0.35, b0
        for k in range(9):
            t0, t1 = math.pi * (k + 0.14) / 9, math.pi * (k + 0.86) / 9
            def edge(t: float) -> tuple:
                c, s = math.cos(t), math.sin(t)
                d = min((a1 - sx) / c if c > 1e-6 else 1e9, (a0 - sx) / c if c < -1e-6 else 1e9, 2.75 / max(s, 1e-6), 2.75)
                return (sx + c * d, sy + s * d)
            h.flat([(sx, sy), edge(t0), edge(t1)], 0.013, "e8703c" if k % 2 else "f0a23c")
        h.flat([(sx + 0.72 * math.cos(math.pi * k / 14), sy + 0.72 * math.sin(math.pi * k / 14)) for k in range(15)], 0.016, "ffd765")
        for row in range(5):
            y = 2.62 + row * 0.13
            pts = [(a0 + 0.02 + (a1 - a0 - 0.04) * k / 12, y + 0.16 * math.sin(k / 12 * 2 * math.pi + 0.3)) for k in range(13)]
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                h.flat([(xa, ya), (xb, yb), (xb, yb + 0.028), (xa, ya + 0.028)], 0.019, "fbf1da")
        for x, y, s, c, pair in ((-1.18, 2.78, 0.62, "ff7fb0", False), (-0.55, 2.95, 0.6, "8fe3ff", True), (0.35, 2.42, 0.66, "fff3d6", False), (0.88, 2.5, 0.58, "ffd765", True)):
            h.note(x, y, 0.024, s, c, pair)
        h.words("MUSIC LIVES HERE", (0.0, 3.95, 0.012), 0.36, "fbf1da", a1 - a0 - 0.3)
        for x in (a0, a1 - 0.05):
            h.flat([(x, b0), (x + 0.05, b0), (x + 0.05, b1), (x, b1)], 0.02, "fbf1da")
        for y in (b0, b1 - 0.05):
            h.flat([(a0, y), (a1, y), (a1, y + 0.05), (a0, y + 0.05)], 0.0205, "fbf1da")
    # ---- the east side: posters, a pipe; the back: a goods door, crates
    with h._placed(0.0, x1, "east"):
        for x, c, ink in ((-0.35, "f3d489", "b03a2c"), (0.55, "a7dbe6", "24418a")):
            h.span((x - 0.36, x + 0.36), (1.0, 1.96), (0.0, 0.035), WOOD_DARK, "grain", bevel=0.01, drop="n")
            h.flat([(x - 0.31, 1.05), (x + 0.31, 1.05), (x + 0.31, 1.91), (x - 0.31, 1.91)], 0.037, c)
            h.words("TONIGHT" if ink[0] == "b" else "DANCE!", (x, 1.78, 0.034), 0.13, ink, 0.54)
            h.note(x - 0.14, 1.24, 0.041, 0.42, ink, pair=ink[0] != "b")
            h.words("7 o'clock", (x, 1.12, 0.034), 0.09, ink, 0.5)
    h.tube([(x1 + 0.07, roof + 0.1, -1.86), (x1 + 0.07, 0.12, -1.86), (x1 + 0.16, 0.06, -1.86)], 0.042, "7d8790", sides=6, paint="metal")
    with h._placed(0.75, back, "north"):
        h.span((-0.68, 0.68), (0.0, 2.2), (0.0, 0.05), CREAM, bevel=0.014, drop="nb")
        for s in (-1, 1):
            a, b = sorted((s * 0.02, s * 0.56))
            h.span((a, b), (0.02, 2.08), (0.05, 0.085), "2f5a9c", "trim", bevel=0.01, drop="nb", along=at(0, 1, 0))
            h.span((a + 0.09, b - 0.09), (0.25, 0.9), (0.085, 0.097), "4a7cc4", bevel=0.01, drop="n")
            h.span((a + 0.09, b - 0.09), (1.1, 1.85), (0.085, 0.097), "4a7cc4", bevel=0.01, drop="n")
            h.ball((s * 0.08, 1.0, 0.11), 0.03, BRASS, "metal", sides=6)
        lantern(h, 0.0, 2.42, 0.0, 1.0)
    for x, y, w, turn in ((2.35, 0.0, 0.5, 0), (2.42, 0.36, 0.44, 8)):
        h.span((x - w / 2, x + w / 2), (y, y + 0.36), (back - 0.2 - 0.0, back - 0.02), WOOD, "grain", bevel=0.012)
    h.tufts((x0, x1), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.36, size=(0.14, 0.24))
    h.tufts((back, front - 0.3), x0 - 0.1, along="z", way=-1, kinds=("tuft", "lavender", "hosta"), gap=0.26, size=(0.16, 0.26))
    h.tufts((-1.7, front - 0.3), x1 + 0.1, along="z", way=1, kinds=("tuft", "hosta"), gap=0.3, size=(0.14, 0.24))
    pot(h, 2.72, front + 0.32, 0.0, 1.0, "2f4f92", "pink", cards=5)
    pot(h, -2.92, front + 0.3, 0.0, 0.9, "2f4f92", "daisy", cards=5)
    return h


# ====================================================================== medical: the Medical Center
def medical() -> Street:
    """A streamlined clinic on the East side: cream walls with round corners, windows of glass blocks that run round
    them, a deep eyebrow over them, three speed lines, a stepped tower with a neon heart over the door."""
    h = Street("MedicalCenter", seed=55)
    cream, cream2, mint, mint2, chrome = "f6ebd2", "fdf6e4", "9fe4cc", "4fae93", "dfe6ec"
    hx, back, front, rc = 2.38, -2.84, 2.1, 0.85
    tw, tz = 0.94, 2.93
    top = 4.25
    foot = 0.5
    west = [(-hx, front - rc)] + arc(-hx + rc, front - rc, rc, -90, 0, 8)[1:]
    east = arc(hx - rc, front - rc, rc, 0, 90, 8)
    ring = [(-hx, back)] + west + east + [(hx, back)]
    # ---- the walls: flat sides with windows, round corners in one piece
    south_low = [(-tw, front), (tw, front)]
    band = (1.02, 2.28)                                                # the glass blocks
    sides = [(-2.1, 0.95, 1.12, 2.18, "books"), (-0.75, 0.95, 1.12, 2.18, "plant"), (0.45, 0.72, 1.12, 2.18, "lamp")]
    backs = [(-1.5, 0.9, 1.12, 2.18, "cafe"), (1.55, 0.9, 1.12, 2.18, "plant"), (-1.5, 0.9, 2.95, 3.5, "books"), (0.0, 0.9, 2.95, 3.5, "lamp"), (1.55, 0.9, 2.95, 3.5, "books")]

    def holes(windows: list) -> list:
        return [(round(a - w / 2, 3), round(a + w / 2, 3), y0, y1) for a, w, y0, y1, _k in windows]
    h.wall((hx, 0), (foot, top), (back, front - rc), cream, "plain", holes(sides), facing="east", origin=foot)
    h.wall((-hx, 0), (foot, top), (back, front - rc), cream, "plain", holes(sides), facing="west", origin=foot)
    h.wall((-hx, hx), (foot, top), (back, 0), cream, "plain", holes(backs), facing="north", origin=foot)
    turn_w = west + [(-tw, front)]
    turn_e = [(tw, front)] + east
    for path in (turn_w, turn_e):
        h.sweep(path, [(0.0, foot), (0.0, band[0])], cream, "plain", origin=foot, soft=60)
        h.sweep(path, [(0.0, band[1]), (0.0, top)], cream, "plain", origin=foot, soft=60)
    h.sweep(ring, [(0.05, 0.0), (0.05, foot - 0.06), (0.03, foot - 0.02), (0.0, foot)], "67b8a0", "plaster", closed=True)
    h.sweep(ring, [(0.03, foot), (0.045, foot + 0.02), (0.03, foot + 0.05), (0.0, foot + 0.05)], chrome, "metal", closed=True)
    # ---- the glass blocks, green light behind them at night
    tones = (("9fdcd8", "2cc894"), ("86cfd2", "3fdcae"), ("b4e8e0", "1ea97c"))
    k = 0
    for path in (turn_w, turn_e):
        fine = [path[0]]
        for a, b in zip(path, path[1:]):                               # blocks about 0.21 m wide
            m = max(round(math.dist(a, b) / 0.21), 1)
            fine += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(1, m + 1)]
        rows = 6
        step = (band[1] - band[0]) / rows
        for j in range(rows):
            for t, (day, night) in enumerate(tones):
                for i in range(len(fine) - 1):
                    if (i * 2 + j * 5 + i * j) % 3 != t:
                        continue
                    a, b = fine[i], fine[i + 1]
                    way = (-(b[1] - a[1]), b[0] - a[0])
                    long = math.hypot(*way)
                    o = (way[0] / long * -0.05, way[1] / long * -0.05)
                    with h.neon(night, 0.12):
                        h.slab_wall((a[0] + o[0], a[1] + o[1]), (b[0] + o[0], b[1] + o[1]), (band[0] + j * step, band[0] + (j + 1) * step), day)
        for j in range(1, rows):
            y = band[0] + j * step
            h.sweep(path, [(-0.05, y - 0.012), (-0.028, y - 0.009), (-0.028, y + 0.009), (-0.05, y + 0.012)], "eef7f4", "plain", caps=False, soft=60)
        for i in range(1, len(fine) - 1):                              # the joints between them
            way = (-(fine[i + 1][1] - fine[i - 1][1]), fine[i + 1][0] - fine[i - 1][0])
            long = math.hypot(*way)
            h.pole((fine[i][0] - way[0] / long * 0.042, band[0], fine[i][1] - way[1] / long * 0.042), 0.015, band[1] - band[0], "eef7f4", "plain", sides=4)
        for (y0, y1) in ((band[0] - 0.09, band[0] + 0.01), (band[1] - 0.01, band[1] + 0.06)):
            h.sweep(path, [(-0.06, y0), (0.06, y0), (0.07, y0 + 0.015), (0.07, y1 - 0.015), (0.06, y1), (-0.06, y1)], mint2, "trim", soft=60)
        ends = (path[0], path[-1])
        for x, z in ends:
            h.span((x - 0.05, x + 0.05), band, (z - 0.05, z + 0.05), mint2, bevel=0.012, drop="tb")
        # ---- the eyebrow over them, a chrome lip, a green tube under it
        h.sweep(path, [(0.0, 2.42), (0.25, 2.44), (0.29, 2.47), (0.29, 2.56), (0.25, 2.6), (0.0, 2.64)], cream2, "trim", soft=60)
        h.sweep(path, [(0.29, 2.485), (0.312, 2.5), (0.312, 2.53), (0.29, 2.545)], chrome, "metal", soft=60)
        with h.neon(MINT, 0.45):
            pts = []
            for i, (x, z) in enumerate(path):
                a, b = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
                way = (-(b[1] - a[1]), b[0] - a[0])
                long = math.hypot(*way)
                pts.append((x + way[0] / long * 0.2, 2.41, z + way[1] / long * 0.2))
            h.tube(pts, 0.018, "8ff0cc", sides=4)
    # ---- three speed lines, a mint band, the coping
    run = turn_w[:1] and [(-hx, back + 1.2)] + turn_w
    run2 = turn_e + [(hx, back + 1.2)]
    for path in (run, run2):
        for y in (2.86, 3.02, 3.18):
            h.sweep(path, [(0.0, y - 0.035), (0.035, y - 0.02), (0.035, y + 0.02), (0.0, y + 0.035)], "e8604a" if y == 3.02 else mint2, "trim", soft=60)
    h.sweep(ring, [(0.0, 3.62), (0.05, 3.64), (0.05, 3.98), (0.0, 4.0)], mint, "trim", closed=True, soft=60)
    h.sweep(ring, [(0.0, top - 0.06), (0.09, top - 0.02), (0.11, top + 0.02), (0.11, top + 0.12), (0.07, top + 0.16), (-0.12, top + 0.16), (-0.12, top + 0.04)], cream2, "trim", closed=True, soft=60)
    for y in (3.72, 3.9):
        h.sweep(ring, [(0.05, y - 0.012), (0.062, y), (0.05, y + 0.012)], chrome, "metal", closed=True, soft=60)
    # ---- windows on the sides: low and wide, a long sill and a long head
    for facing, place in (("east", hx), ("west", -hx)):
        for a, w, y0, y1, kind in sides:
            h.window(a, place, w, (y0, y1), kind, facing=facing, frame=mint2, sash=cream2, bars=(0, 2), casing=0.05, sill=False)
        with h._placed(-0.77, place, facing):
            h.span((-1.95, 1.7), (1.0, 1.08), (0.0, 0.11), cream2, bevel=0.016, drop="n") if facing == "west" else h.span((-1.7, 1.95), (1.0, 1.08), (0.0, 0.11), cream2, bevel=0.016, drop="n")
            h.span((-1.95, 1.7) if facing == "west" else (-1.7, 1.95), (2.27, 2.35), (0.0, 0.16), cream2, bevel=0.016, drop="n")
    for a, w, y0, y1, kind in backs:
        h.window(a, back, w, (y0, y1), kind, facing="north", frame=mint2, sash=cream2, bars=(0, 2) if y0 < 2 else (1, 0), casing=0.05)
    # ---- the tower over the door, stepping up to its heart
    h.wall((-tw, tw), (0.0, 5.62), (tz, 0), cream2, "plain", [(-0.6, 0.6, 0.0, 2.42), (-0.42, 0.42, 3.02, 4.28)], origin=0.0, reveal=0.07)
    for s in (-1, 1):
        h.wall((s * tw, 0), (0.0, 5.62), (front - 0.6, tz), cream2, "plain", facing="east" if s > 0 else "west", origin=0.0)
    h.wall((-tw, tw), (top, 5.62), (front - 0.6, 0), cream2, "plain", facing="north", origin=0.0)
    for s in (-1, 1):                                                  # its stepped shoulders
        for x1, y1, z0, z1 in ((1.16, 4.98, front - 0.5, 2.66), (1.4, 4.62, front - 0.4, 2.36)):
            h.span(tuple(sorted((s * (tw - 0.02), s * x1))), (2.64, y1), (z0, z1), cream2, "plain", bevel=0.03, drop="b" + ("w" if s > 0 else "e"))
            h.span(tuple(sorted((s * (tw - 0.02), s * (x1 + 0.025)))), (y1 - 0.02, y1 + 0.06), (z0 - 0.02, z1 + 0.025), mint2, bevel=0.018)
    for w, y0, y1, d in ((tw + 0.03, 5.6, 5.72, 0.03), (0.7, 5.72, 5.98, -0.08), (0.42, 5.98, 6.26, -0.2)):
        h.span((-w, w), (y0, y1), (front - 0.6 - min(d, 0.03), tz + min(d, 0.02)), mint2 if y0 == 5.6 else cream2, "trim" if y0 == 5.6 else "plaster", bevel=0.022, drop="b")
        if y0 > 5.6:
            h.span((-w - 0.02, w + 0.02), (y1 - 0.03, y1 + 0.03), (front - 0.58 - d, tz + d + 0.02), mint2, bevel=0.014)
    h.lathe((0.0, 6.29, front + 0.05), [(0.1, 0), (0.05, 0.05), (0.03, 0.2), (0.022, 0.62), (0.0, 0.66)], chrome, "metal", sides=8)
    with h.neon(MINT, 0.45):
        h.ball((0.0, 6.98, front + 0.05), 0.075, "8ff0cc", sides=8)
        for s in (-1, 1):                                              # tubes up its edges
            h.tube([(s * 0.86, 3.0, tz + 0.03), (s * 0.86, 5.3, tz + 0.03), (s * 0.78, 5.45, tz + 0.03), (s * 0.3, 5.45, tz + 0.03)], 0.017, "8ff0cc", sides=4)
            h.tube([(s * 0.67, 0.35, tz + 0.03), (s * 0.67, 2.42, tz + 0.03)], 0.016, "8ff0cc", sides=4)
    # the glass-block column
    for i in range(4):
        for j in range(6):
            day, night = tones[(i * 2 + j * 5 + i * j) % 3]
            with h.neon(night, 0.12):
                h.slab_wall((-0.42 + i * 0.21, tz - 0.06), (-0.21 + i * 0.21, tz - 0.06), (3.02 + j * 0.21, 3.23 + j * 0.21), day)
    for i in range(1, 4):
        h.span((-0.42 + i * 0.21 - 0.011, -0.42 + i * 0.21 + 0.011), (3.02, 4.28), (tz - 0.06, tz - 0.035), "eef7f4", "plain", drop="ntb")
    for j in range(1, 6):
        h.span((-0.42, 0.42), (3.02 + j * 0.21 - 0.011, 3.02 + j * 0.21 + 0.011), (tz - 0.06, tz - 0.035), "eef7f4", "plain", drop="new")
    for a, b, c, d in ((-0.47, -0.42, 2.97, 4.33), (0.42, 0.47, 2.97, 4.33), (-0.42, 0.42, 2.97, 3.02), (-0.42, 0.42, 4.28, 4.33)):
        h.span((a, b), (c, d), (tz - 0.03, tz + 0.035), mint2, bevel=0.01, drop="n")
    # the heart, outlined in neon
    heart = []
    for k in range(24):
        t = 2 * math.pi * k / 24
        heart.append((0.36 * math.sin(t) ** 3, 0.31 * math.cos(t) - 0.115 * math.cos(2 * t) - 0.045 * math.cos(3 * t) - 0.02 * math.cos(4 * t)))
    hy = 4.86
    h.lathe((0.0, hy, tz), [(0.52, 0.0), (0.52, 0.03), (0.49, 0.045)], "dff6ee", "plaster", sides=24, axis="south", soft=20)
    with h.neon("1ea865", 0.1):
        h.plate([(x * 1.0, hy + y + 0.02) for x, y in heart], tz + 0.045, tz + 0.08, "2fc07a", "plain", bevel=0.02)
    with h.neon(MINT, 0.45):
        h.tube([(x * 1.2, hy + y * 1.2 + 0.02, tz + 0.062) for x, y in heart], 0.018, "8ff0cc", closed=True, sides=4)
    # ---- the name over the door
    h.span((-tw - 0.03, tw + 0.03), (2.5, 2.92), (tz - 0.03, tz + 0.045), chrome, "metal", bevel=0.014, drop="n")
    h.span((-tw + 0.02, tw - 0.02), (2.545, 2.875), (tz + 0.04, tz + 0.05), EAST_RED, "plaster", drop="nsewtb".replace("s", ""))
    with h.neon("ffd9a0"):
        h.words("Medical Center", (0.0, 2.7, tz + 0.052), 0.29, "fff8ea", 1.7)
    for s in (-1, 1):
        h.sweep([(s * tw, front), (s * tw, tz)][::1 if s < 0 else -1], [(0.0, 2.5), (0.03, 2.51), (0.03, 2.91), (0.0, 2.92)], EAST_RED, "plaster")
    # ---- the doorway
    h.hall(0.0, 0.55, tz, 1.18, 2.32, 0.085)
    for s in (-1, 1):
        h.span(tuple(sorted((s * 0.55, s * 0.62))), (0.0, 2.42), (tz - 0.08, tz + 0.025), mint2, bevel=0.012, drop="nb")
        h.globe(s * 0.8, 2.12, tz + 0.012, 0.075, foot=0.04)
        h.span(tuple(sorted((s * 0.67, s * (tw + 0.01)))), (0.0, foot - 0.08), (tz - 0.02, tz + 0.03), "67b8a0", "plaster", bevel=0.014, drop="nb")
        h.sweep([(s * tw, front), (s * tw, tz)][::1 if s < 0 else -1], [(0.03, 0.0), (0.03, foot - 0.08), (0.0, foot - 0.06)], "67b8a0", "plaster")
    h.span((-0.62, 0.62), (2.3, 2.42), (tz - 0.08, tz + 0.025), mint2, bevel=0.012, drop="n")
    leaf_door(h, "medical", "f4faf6", "8fd8be", "hall", bars=(0, 2), low=0.92, pull="bar")
    h.part = DOOR
    with h.moved(0.0, 0.0, tz):                                        # a small heart on the door
        h.flat([(-0.0 + x * 0.42, 0.52 + y * 0.42) for x, y in heart], 0.0145, "2fa870")
    h.part = 0
    # ---- the ramp and its chrome rail on the east, planters on the west and in front of the blocks
    ramp = [(tw + 0.02, 0.0), (2.62, 0.0), (2.62, 0.02), (tw + 0.02, 0.13)]
    h.plate(ramp, 2.42, 2.98, "e4dccb", "plaster", back=True)
    for z in (2.95,):
        h.tube([(tw + 0.1, 0.1, z), (tw + 0.1, 0.92, z), (2.5, 0.82, z), (2.58, 0.76, z), (2.58, 0.02, z)], 0.022, chrome, sides=6, paint="metal")
        h.tube([(tw + 0.1, 0.52, z), (2.58, 0.42, z)], 0.015, chrome, sides=5, paint="metal")
        h.rod((1.8, 0.05, z), (1.8, 0.87, z), 0.018, chrome, "metal")
    bed = [(-2.52, 2.5), (-2.42, 2.78), (-2.3, 2.86), (-1.2, 2.86), (-1.08, 2.78), (-1.04, 2.5)]
    h.sweep(bed, [(0.0, 0.0), (0.03, 0.02), (0.03, 0.3), (0.05, 0.32), (0.05, 0.38), (-0.06, 0.38), (-0.06, 0.3)], cream2, "plain", soft=60)
    h.span((-2.5, -1.08), (0.0, 0.32), (2.12, 2.8), "5a4636", "plaster", drop="bnsew")
    for x, z, kind, rr in ((-2.2, 2.62, "bush", 0.21), (-1.78, 2.64, "hydrangea", 0.23), (-1.36, 2.62, "bush", 0.21)):
        h.bush((x, 0.28, z), rr, kind, cards=6)
    h.tufts((-2.45, -1.1), 2.74, along="x", way=1, kinds=("lavender", "pink", "tuft"), gap=0.22, size=(0.18, 0.26), foot=0.34)
    for a, z in ((1.25, 2.26), (1.75, 2.28), (2.2, 2.16)):
        h.bush((a, -0.02, z), 0.17, "bush2" if a != 1.75 else "hydrangea", cards=5)
    # ---- the roof, seen from above: grey-green tar with seams, the green cross on its white disc, a skylight, vents
    roof = top + 0.09
    inner = [(x * 0.96, z * 0.96 if z < 0 else z - 0.1) for x, z in ring]
    h.flat_up(inner, roof, "6f7b75", "plaster")
    for k in range(5):
        x = -1.9 + k * 0.95
        h.span((x - 0.02, x + 0.02), (roof, roof + 0.012), (back + 0.2, 1.0), "5c6862", "plain", drop="bnsew")
    h.lathe((-1.1, roof, 0.55), [(0.78, 0), (0.78, 0.022)], "eef0e6", "plaster", sides=24)
    for a, b in ((0.52, 0.16), (0.16, 0.52)):
        h.span((-1.1 - a, -1.1 + a), (roof + 0.022, roof + 0.034), (0.55 - b, 0.55 + b), "2fae6e", "plaster", drop="bnsew")
    h.span((-1.75, -0.85), (roof, roof + 0.24), (-2.1, -1.2), mint2, "plaster", bevel=0.02, drop="b")
    h.span((-1.68, -0.92), (roof + 0.24, roof + 0.3), (-2.03, -1.27), mint, "metal", bevel=0.02, drop="b")
    h.span((0.35, 1.75), (roof, roof + 0.2), (-0.7, 0.3), chrome, "metal", bevel=0.016, drop="b")
    for k in range(3):
        a = 0.42 + k * 0.43
        h.glass_up((a, a + 0.38), roof + 0.206, (-0.63, 0.23))
    h.span((0.7, 1.7), (roof, roof + 0.62), (-2.35, -1.6), "a9b3bb", "louvre", bevel=0.02, drop="b")
    h.lathe((1.2, roof + 0.62, -1.97), [(0.3, 0), (0.3, 0.05), (0.26, 0.06), (0.08, 0.05)], "7f8a94", "metal", sides=12)
    for x, z in ((-0.35, -2.2), (-1.95, -0.6)):
        h.lathe((x, roof, z), [(0.07, 0), (0.07, 0.36), (0.12, 0.38), (0.12, 0.46), (0.0, 0.52)], "a9b3bb", "metal", sides=8, soft=30)
    # ---- the back: a door for the staff, a lamp, a pipe, ivy
    with h._placed(0.05, back, "north"):
        h.span((-0.5, 0.5), (0.0, 2.16), (0.0, 0.05), cream2, bevel=0.012, drop="nb")
        h.span((-0.41, 0.41), (0.02, 2.06), (0.05, 0.08), mint2, "trim", bevel=0.01, drop="nb", along=at(0, 1, 0))
        h.span((-0.28, 0.28), (0.25, 0.95), (0.08, 0.092), mint, bevel=0.012, drop="n")
        h.ball((0.31, 1.0, 0.1), 0.028, chrome, "metal", sides=6)
        lantern(h, 0.0, 2.42, 0.0, 0.8)
    h.span((-0.55, 0.45), (0.0, 0.07), (back - 0.1, back), "dcd5c4", "block", drop="bs")
    h.tube([(hx - 0.28, top, back - 0.06), (hx - 0.28, 0.12, back - 0.06), (hx - 0.28, 0.06, back - 0.1)], 0.04, chrome, sides=6, paint="metal")
    h.vine([(-hx + 0.25, 0.1, back - 0.02), (-hx + 0.2, 1.4, back - 0.02), (-hx + 0.32, 2.6, back - 0.02), (-hx + 0.6, 3.1, back - 0.02)], ("ivy", "ivy", "rose"), (0.5, 0.24), facing=180, spread=0.14, out=0.015, gap=0.16, lift=0.008)
    for s in (-1, 1):
        h.tufts((back, front - rc), s * (hx + 0.12), along="z", way=s, kinds=("tuft", "hosta", "sprig", "lavender"), gap=0.25, size=(0.16, 0.28))
    h.tufts((-hx, -0.7), back - 0.08, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.3, size=(0.14, 0.24))
    h.tufts((0.7, hx), back - 0.08, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.3, size=(0.14, 0.24))
    return h


# ====================================================================== gym: the Thunder Dome
def gym() -> Street:
    """The leader's little race arena on the East side: a sixteen-sided steel drum on stone, ribs that climb over a
    banked dome to a gold glass crown with a neon bolt on top, a starting gantry over the door, four floodlight masts."""
    h = Street("ThunderDome", seed=77)
    grey, grey2, navy, navy2, storm = "e4e8ee", "b9c1cc", "3a5a92", "30497a", "ffcf2e"
    cz, ap, n = -0.68, 2.97, 16
    half = 180.0 / n
    corner = ap / math.cos(math.radians(half))
    ring = arc(0.0, cz, corner, -half, 360.0 - half, n)[:-1]
    wide = 2 * ap * math.tan(math.radians(half))
    foot, wall, ex, front = 0.55, 3.42, 1.42, 3.525
    # ---- the drum: a stone foot, steel panels, tall windows and race numbers in turn, a chequered band
    h.sweep(ring, [(0.1, 0.0), (0.1, foot - 0.07), (0.06, foot), (0.0, foot + 0.02)], "ece5d6", "block", closed=True)
    numbers = {3: ("7", EAST_RED), 5: ("12", WEST_BLUE), 9: ("3", WEST_BLUE), 11: ("27", EAST_RED), 13: ("8", WEST_BLUE)}
    for k in range(n):
        turn = 360.0 * k / n
        if k in (0, 1, n - 1):
            if k:
                with h.turned(turn, 0.0, cz):
                    h.wall((-wide / 2, wide / 2), (foot, wall), (cz + ap, 0), grey, "batten", origin=foot)
            continue
        with h.turned(turn, 0.0, cz):
            z = cz + ap
            glass = k % 2 == 0
            h.wall((-wide / 2, wide / 2), (foot, wall), (z, 0), grey, "batten", [(-0.29, 0.29, 0.98, 2.2)] if glass else [], origin=foot)
            if glass:
                h.window(0.0, z, 0.58, (0.98, 2.2), "works", frame=navy, sash="2a3650", bars=(1, 3), casing=0.06, sill=False)
                h.span((-0.4, 0.4), (0.88, 0.965), (z - 0.02, z + 0.09), storm, bevel=0.014, drop="n")
            elif k in numbers:
                text, code = numbers[k]
                h.disc(0.0, 1.62, z + 0.03, 0.42, code, 20)
                h.disc(0.0, 1.62, z + 0.034, 0.35, "fbf6ea", 20)
                h.words(text, (0.0, 1.61, z + 0.031), 0.44, "24242c", 0.5)
    h.sweep(ring, [(0.0, 2.46), (0.035, 2.48), (0.035, 3.1), (0.0, 3.12)], "efe8d8", "plain", closed=True)
    for k in range(n):
        if k in (0, 1, n - 1):
            continue
        with h.turned(360.0 * k / n, 0.0, cz):
            z = cz + ap + 0.038
            w = wide / 4
            for i in range(4):
                for j in range(2):
                    if (i + j) % 2 == 0:
                        h.flat([(-wide / 2 + i * w, 2.5 + j * 0.29), (-wide / 2 + (i + 1) * w, 2.5 + j * 0.29), (-wide / 2 + (i + 1) * w, 2.79 + j * 0.29), (-wide / 2 + i * w, 2.79 + j * 0.29)], z, "24242c", "plain")
    # ---- the rim, its cyan tube, and the banked dome in two blues
    h.sweep(ring, [(0.0, wall - 0.12), (0.08, wall - 0.1), (0.16, wall), (0.2, wall + 0.02), (0.2, wall + 0.16), (0.12, wall + 0.2)], "efe8d8", "trim", closed=True)
    with h.neon(CYAN):
        h.tube([(x * 1.045, wall - 0.13, cz + (z - cz) * 1.045) for x, z in ring], 0.026, "7fdcff", closed=True, sides=4)
    dome = [(0.12, wall + 0.2), (-0.02, wall + 0.56), (-0.3, wall + 0.92), (-0.74, wall + 1.24), (-1.24, wall + 1.48), (-1.72, wall + 1.62)]
    h.sweep(ring, dome, "", "metal", closed=True, codes=(navy, navy2), soft=40)
    crown = wall + 1.62
    for k in range(n):                                                 # a standing seam up the middle of every panel
        with h.turned(360.0 * k / n, 0.0, cz):
            line = [(0.0, u + 0.012, cz + ap + o * math.cos(math.radians(half))) for o, u in dome]
            h.tube(line, 0.022, "5f7fb8", sides=3, paint="metal")
    for k in range(0, n, 2):                                           # eight ribs, from the ground to the crown
        turn = 360.0 * (k + 0.5) / n
        if k == 0 or k == n - 2:
            pass
        with h.turned(turn, 0.0, cz):
            z = cz + corner
            out = [(0.17, 0.0), (0.17, wall - 0.5), (0.3, wall - 0.12), (0.3, wall + 0.24)] + [(o + 0.1, u + 0.12) for o, u in dome[1:]]
            back = [(o - 0.03, u - 0.03) for o, u in reversed(dome)] + [(0.0, wall), (0.0, 0.0)]
            low = out[1:] if abs(((turn + 180) % 360) - 180) < 30 else out
            if low is not out:                                         # over the entrance it starts at the rim
                h.plate([(z + o, u) for o, u in [(0.0, wall - 0.05), (0.3, wall + 0.0)] + out[3:] + back[:-1]], -0.055, 0.055, grey, "metal", facing="east", back=True)
            else:
                h.plate([(z + o, u) for o, u in out + back], -0.055, 0.055, grey, "metal", facing="east", back=True)
                h.span((-0.11, 0.11), (0.0, 0.3), (z - 0.02, z + 0.24), grey2, "plaster", bevel=0.02, drop="b")
    # ---- the gold glass crown, its pink tube, its cap, and the bolt
    rc = 1.24
    small = arc(0.0, cz, rc / math.cos(math.radians(half)), -half, 360 - half, n)[:-1]
    h.sweep(small, [(0.1, crown - 0.06), (0.1, crown + 0.06), (0.0, crown + 0.1)], "f7a838", "metal", closed=True)
    with h.neon(PINK):
        h.tube([(x * 1.105, crown + 0.03, cz + (z - cz) * 1.105) for x, z in small], 0.024, "ff86b8", closed=True, sides=4)
    ww = 2 * rc * math.tan(math.radians(half))
    for k in range(n):
        with h.turned(360.0 * k / n, 0.0, cz):
            h._pane((-ww / 2, ww / 2), (crown + 0.08, crown + 0.72), cz + rc - 0.02, "hall")
            h.span((ww / 2 - 0.03, ww / 2 + 0.03), (crown + 0.06, crown + 0.74), (cz + rc - 0.04, cz + rc + 0.03), "f7a838", "metal", drop="ntb")
    h.sweep(small, [(0.0, crown + 0.4 - 0.02), (0.012, crown + 0.4), (0.0, crown + 0.42)], "f7a838", "metal", closed=True)
    h.sweep(small, [(-0.05, crown + 0.7), (0.12, crown + 0.72), (0.15, crown + 0.76), (0.15, crown + 0.84), (0.05, crown + 0.9)], "f7a838", "metal", closed=True)
    h.lathe((0.0, crown + 0.86, cz), [(1.3, 0.0), (1.15, 0.16), (0.82, 0.32), (0.4, 0.42), (0.16, 0.45)], navy, "metal", sides=16, soft=40)
    top = crown + 1.3
    h.lathe((0.0, top - 0.02, cz), [(0.2, 0.0), (0.16, 0.08), (0.07, 0.12), (0.05, 0.3)], "f7a838", "metal", sides=8)
    bolt = [(0.16, 1.62), (-0.36, 0.72), (-0.05, 0.76), (-0.2, 0.0), (0.38, 0.98), (0.07, 0.93), (0.34, 1.62)]
    with h.neon("ffc212"):
        h.plate([(x * 0.95, top + 0.22 + y * 0.95) for x, y in bolt], cz - 0.05, cz + 0.05, "ffcb1f", "plain", back=True)
    # ---- the starting gate: a dark block out to the door, two chequered pylons, a yellow frame
    z0 = cz + ap * 0.9
    block, roof = "3b4356", 3.2
    h.wall((-ex, ex), (0.0, roof), (front, 0), block, "metal", [(-0.6, 0.6, 0.0, 2.42)], reveal=0.07)
    for s in (-1, 1):
        h.wall((s * ex, 0), (0.0, roof), (z0, front), block, "batten", facing="east" if s > 0 else "west", origin=0.0)
        a, b = sorted((s * 0.86, s * (ex + 0.04)))
        h.span((a, b), (0.0, 0.42), (front - 0.3, front + 0.1), grey2, "plaster", bevel=0.02, drop="nb")
        h.span((a, b), (0.42, 3.36), (front - 0.3, front + 0.07), "2a3350", "plain", bevel=0.014, drop="nb")
        w = (b - a - 0.04) / 4
        for y0 in (0.5, 2.72):
            h.flat([(a + 0.02, y0), (b - 0.02, y0), (b - 0.02, y0 + 3 * w), (a + 0.02, y0 + 3 * w)], front + 0.0715, "f4eee0", "plain")
        for i in range(4):
            for j in range(3):
                if (i + j) % 2 == 0:
                    h.flat([(a + 0.02 + i * w, 2.72 + j * w), (a + 0.02 + (i + 1) * w, 2.72 + j * w), (a + 0.02 + (i + 1) * w, 2.72 + (j + 1) * w), (a + 0.02 + i * w, 2.72 + (j + 1) * w)], front + 0.073, "24242c", "plain")
                    h.flat([(a + 0.02 + i * w, 0.5 + j * w), (a + 0.02 + (i + 1) * w, 0.5 + j * w), (a + 0.02 + (i + 1) * w, 0.5 + (j + 1) * w), (a + 0.02 + i * w, 0.5 + (j + 1) * w)], front + 0.073, "24242c", "plain")
        h.span((a - 0.03, b + 0.03), (3.36, 3.46), (front - 0.34, front + 0.11), storm, bevel=0.018)
        mx = (a + b) / 2                                               # a bolt of neon on each
        with h.neon("ffc212"):
            h.plate([(mx + s * x * 0.62, 1.12 + y * 0.9) for x, y in bolt], front + 0.07, front + 0.11, "ffcb1f", "plain", back=False)
        h.span((s * 0.61 - 0.045, s * 0.61 + 0.045), (0.0, 2.46), (front - 0.08, front + 0.05), storm, bevel=0.012, drop="nb")
        h.span(tuple(sorted((s * 0.67, s * 0.84))), (0.0, 0.5), (front, front + 0.04), "2b3242", "metal", drop="nb")
    h.span((-0.655, 0.655), (2.3, 2.48), (front - 0.08, front + 0.05), storm, bevel=0.012, drop="n")
    h.span((-ex, ex), (roof, roof + 0.1), (z0, front + 0.04), "566079", "metal", bevel=0.014, drop="b")
    h.span((-0.8, 0.8), (2.56, 3.14), (front, front + 0.05), "20253a", "plaster", bevel=0.012, drop="n")
    with h.neon(PINK):
        h.words("GYM", (0.0, 2.85, front + 0.052), 0.52, "ff8cbc", 1.3)
        h.tube([(-0.76, 2.6, front + 0.055), (0.76, 2.6, front + 0.055), (0.76, 3.1, front + 0.055), (-0.76, 3.1, front + 0.055)], 0.013, "ff86b8", closed=True, sides=4)
    # ---- the scoreboard on its gantry, five start lights over it
    sz = front - 0.28
    for s in (-1, 1):
        for x in (s * 1.16,):
            h.span((x - 0.05, x + 0.05), (3.3, 4.62), (sz - 0.13, sz - 0.03), storm, "metal", bevel=0.01, drop="b")
        h.rod((s * 1.16, 3.4, sz - 0.08), (s * 0.95, 3.32, sz - 0.9), 0.03, storm, "metal", sides=4)
    h.span((-1.38, 1.38), (3.6, 4.5), (sz - 0.03, sz + 0.13), grey2, "metal", bevel=0.025)
    h.span((-1.29, 1.29), (3.69, 4.41), (sz + 0.12, sz + 0.134), "171b2b", "plaster", drop="nsewtb".replace("s", ""))
    with h.neon("ffc212"):
        h.words("WREN", (-0.7, 4.07, sz + 0.138), 0.44, "ffd23c", 1.02)
    h.words("vs", (0.06, 4.05, sz + 0.138), 0.26, "f7f3e9", 0.3)
    with h.neon(CYAN):
        h.words("YOU", (0.75, 4.07, sz + 0.138), 0.44, "74d6ff", 0.9)
    h.span((-0.92, 0.92), (4.54, 4.86), (sz - 0.02, sz + 0.12), "24242c", "metal", bevel=0.02)
    for k in range(5):
        x = -0.68 + k * 0.34
        h.lathe((x, 4.7, sz + 0.12), [(0.125, 0.0), (0.125, 0.09), (0.105, 0.09), (0.105, 0.02)], "3a3a44", "metal", sides=10, axis="south", soft=30)
        with h.neon(RED if k < 4 else "2be070", 0.7):
            h.lathe((x, 4.7, sz + 0.13), [(0.1, 0.0), (0.07, 0.04), (0.0, 0.055)], "e8483a" if k < 4 else "4fd488", "plain", sides=10, axis="south")
    # ---- the doorway
    h.hall(0.0, 0.58, front, 1.24, 2.34, 0.085)
    leaf_door(h, "gym", "46526c", "ffcf2e", "works", bars=(0, 1), low=1.0, pull="bar")
    # ---- four floodlight masts, their heads full of round lamps, flags on lines to the crown
    for sx, sz2 in ((-1, 3.42), (1, 3.42), (-1, -3.46), (1, -3.46)):
        x = sx * 3.62
        h.span((x - 0.26, x + 0.26), (0.0, 0.34), (sz2 - 0.26, sz2 + 0.26), "cfc8ba", "plaster", bevel=0.03, drop="b")
        h.lattice((x, 0.34, sz2), 8.3, 0.17, 0.1, [STEEL, "a7b0bb"], r=0.03, rungs=6)
        turn = -sx * 14.0
        with h.turned(turn, x, sz2):
            h.span((x - 0.4, x + 0.4), (8.62, 9.52), (sz2 - 0.08, sz2 + 0.1), "3a4152", "metal", bevel=0.025)
            h.span((x - 0.44, x + 0.44), (9.52, 9.58), (sz2 - 0.12, sz2 + 0.24), "3a4152", "metal")
            with h.neon("fff0c0", 0.25):
                for i in range(3):
                    for j in range(3):
                        h.lathe((x - 0.25 + i * 0.25, 8.8 + j * 0.27, sz2 + 0.1), [(0.105, 0.0), (0.085, 0.035), (0.0, 0.045)], "fffaea", "plain", sides=8, axis="south")
        if sz2 > 0:
            a, b = (x, 7.4, sz2), (sx * 1.1, crown + 0.8, cz + 0.8)
            line = [(a[0] + (b[0] - a[0]) * t / 8, a[1] + (b[1] - a[1]) * t / 8 - 0.5 * math.sin(math.pi * t / 8), a[2] + (b[2] - a[2]) * t / 8) for t in range(9)]
            h.tube(line, 0.012, IRON, sides=3)
            for t in range(1, 8):
                px, py, pz = line[t]
                h.plate([(px - 0.13, py), (px + 0.13, py), (px, py - 0.32)], pz - 0.006, pz + 0.006, (storm, "24242c", "f7f3e9", EAST_RED)[t % 4], "plaster", back=True)
    # ---- the pit yard: tyre stacks, cones, a tool chest, a fuel can
    for s in (-1, 1):
        for k in range(3):
            h.lathe((s * 2.2 + 0.02 * (k - 1), 0.012 + k * 0.235, 2.95), [(0.2, 0.0), (0.33, 0.0), (0.37, 0.05), (0.37, 0.18), (0.33, 0.225), (0.2, 0.225)], "3c3c46" if k != 1 else "f1ece0", "plaster", sides=14, soft=40)
        h.lathe((s * 2.2, 0.0, 2.95), [(0.21, 0.0), (0.21, 0.62)], "17171c", "plain", sides=10)
    for x, z in ((-1.78, 3.55), (1.82, 3.62)):
        h.span((x - 0.14, x + 0.14), (0.0, 0.03), (z - 0.14, z + 0.14), "e8622c", "plaster", drop="b")
        h.lathe((x, 0.03, z), [(0.105, 0.0), (0.077, 0.13), (0.056, 0.23), (0.022, 0.4), (0.0, 0.41)], "f2702f", "plaster", sides=10, soft=60)
        h.lathe((x, 0.03, z), [(0.081, 0.13), (0.06, 0.23)], "fbf6ea", "plain", sides=10)
    h.span((2.72, 3.22), (0.05, 0.66), (2.5, 2.86), EAST_RED, "metal", bevel=0.02)
    for k in range(4):
        h.span((2.75, 3.19), (0.1 + k * 0.14, 0.215 + k * 0.14), (2.86, 2.872), "e0604a", "metal", drop="n")
        h.span((2.9, 3.04), (0.165 + k * 0.14, 0.185 + k * 0.14), (2.872, 2.89), "e8edf2", "metal", drop="n")
    for s in (-1, 1):
        h.tufts((-2.0, 0.4), s * (ap + 0.2), along="z", way=s, kinds=("tuft", "tuft", "hosta"), gap=0.34, size=(0.14, 0.24))
    return h


BUILDERS = {"home": home, "shop": shop, "medical": medical, "gym": gym}


def check(h: Street, name: str) -> list:
    """What breaks the contract: a point outside the footprint, or in the door's way as it swings."""
    wrong = []
    fx, fz = FOOTPRINT[name][0] / 2 + SLACK, FOOTPRINT[name][1] / 2 + SLACK
    stray = {tuple(round(v, 2) for v in (q.x, q.z, -q.y)) for q in h.points if abs(q.x) > fx or abs(q.y) > fz}
    if stray:
        wrong.append("%s stands outside its footprint at %s" % (name, sorted(stray)[:8]))
    (hx, hy, hz), w, tall = DOORS[name]
    starts = 0
    for n, owner in zip(h.faces, h.owners):
        for q in h.points[starts:starts + n]:
            if owner != DOOR and hx + 0.03 < q.x < hx + w - 0.03 and hy + 0.05 < q.z < hy + tall - 0.05 and hz - w + 0.1 < -q.y < hz + 0.02:
                wrong.append("%s has something in its doorway at %s" % (name, tuple(round(v, 2) for v in (q.x, q.z, -q.y))))
        starts += n
    return wrong[:6]


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", default=OUT)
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
        h.hold(FOOTPRINT[name][0] / 2 + 0.02, FOOTPRINT[name][1] / 2 + 0.02, low=-9.0, high=99.0)
        for q in h.points:                                             # nothing far under the ground (the test's SINK)
            q.z = max(q.z, -0.05)
        lo, hi = h.bounds()
        print("HOUSE-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        wrong += check(h, name)
        total = h.export(a.out, name + "-outside", DOORS[name][0], samples=8 if a.quick else 64, size=512 if a.quick else 1024)
        if not BUDGET[0] <= total <= BUDGET[1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, BUDGET))
    if wrong:
        raise SystemExit("build_houses: " + "; ".join(wrong))


if __name__ == "__main__":
    main()
