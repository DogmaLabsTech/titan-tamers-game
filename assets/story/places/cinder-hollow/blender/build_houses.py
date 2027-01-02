"""Builds Cinder Hollow's four enterable buildings out of house_kit's painted
parts, as assets/story/places/cinder-hollow/buildings/<name>/outside.glb with outside-light.png and outside-night.png:
the Forge Town Shop, the Forge Gym, the Stage Inn (home) and Mapledale House (medical).

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/cinder-hollow/blender/build_houses.py --out assets/story/places/cinder-hollow/buildings \\
      [--only shop,gym] [--quick]
then blender/no_shadows.py (their panes, "<body>-light", cast no shadow) and Godot's --import.

Each keeps its building's contract (<name>/building.json): its footprint, which nothing leaves at any height,
the door facing +z, and a "Door" mesh of the same size whose origin is the hinge (the doorway's west side, on the inside
face of the shut door). The town in one line: planned brick streets, pale limestone, black iron, copper green and fire.
"""

import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "story", "blender"))
import bpy  # noqa: E402, F401  first: as a package it brings bmesh
import bmesh  # noqa: E402
from mathutils import Matrix  # noqa: E402
from build_hearth_houses import bracket, lantern, pot  # noqa: E402
from house_kit import BEAM, DOOR, EMBER, GLOW, LEAVES_SLOT, House, WHITE, at, colour, fresh, pane_uv, shade  # noqa: E402
from house_paint import BANDS, SIZE, TEXEL  # noqa: E402

# Each body's name (the tests know them), half the doorway's width and the door's height; the rest is building.json's.
HOUSES = {
    "shop": {"body": "ShopOutside", "half": 0.53, "tall": 2.0},
    "gym": {"body": "Gym", "half": 0.66, "tall": 2.35},
    "home": {"body": "Cottage", "half": 0.48, "tall": 2.03},
    "medical": {"body": "Body", "half": 0.54, "tall": 2.08},
}
DOOR_THICK = 0.07
## How far behind the wall's face the hinge line stands (the shut door's inside face).
DOOR_SET = 0.14
BUDGET = (3000, 14000)

# The town's colours, as tints: the brick and stone bands bring their own.
BRICK = "d6a69e"            # mill brick
BRICK_DEEP = "ad8480"       # its piers and shaded parts
SOOT = "7d6a6c"             # the foundry's lower walls
ARCH = "b04a36"             # rubbed brick round an arch
STONE = "f3ead6"            # on the block band
LIMESTONE = "e2d3b4"        # sills, bands, copings
CREAM = "f6ecd4"
MAPLE = "b23a26"
GOLD = "f4c566"
BRASS = "e0a942"
TEAL = "3f7f8a"
TEAL_DEEP = "2f6570"
COPPER = "6db09a"
IRON = "33363d"
STEEL = "5c636d"
SLATE = "5d5763"
WOOD = "9a6a44"
WOOD_DARK = "68472f"
COAL_BLACK = "2a2829"


def contract(name: str) -> dict:
    with open(os.path.join(HERE, "..", "buildings", name, "building.json")) as f:
        info = json.load(f)
    c = dict(HOUSES[name])
    c["footprint"], (c["door_x"], c["wall"]) = info["footprint"], info["door"]
    c["hall"] = min(2 * c["half"] + 0.05, c["wall"] + c["footprint"][2] / 2 - 0.3)
    c["x0"], c["x1"] = c["door_x"] - c["half"], c["door_x"] + c["half"]
    return c


# ---------------------------------------------------------------- shared parts
def wall(h: House, *a, **how) -> None:
    """House.wall with its openings left bare: here the windows' casings and the door's posts line them."""
    h.wall(*a, reveal=0.0, **how)


def course(h: House, x: tuple, z: tuple, y: tuple, out: float, code: str, paint: str = "plaster", sides: str = "nsew", bevel: float = 0.012, inside: float = 0.03) -> None:
    """A band of stone or brick round a box of walls, standing `out` from them."""
    (x0, x1), (z0, z1) = x, z
    met = "".join(s for s in "ns" if s in sides)                            # where another band closes this one's end
    z0s, z1s = (z0 + inside if "n" in met else z0, z1 - inside if "s" in met else z1) if inside > 0.05 else (z0, z1)
    if "s" in sides:
        h.span((x0 - out, x1 + out), y, (z1 - inside, z1 + out), code, paint, bevel=bevel, drop="n")
    if "n" in sides:
        h.span((x0 - out, x1 + out), y, (z0 - out, z0 + inside), code, paint, bevel=bevel, drop="s")
    if "e" in sides:
        h.span((x1 - inside, x1 + out), y, (z0s, z1s), code, paint, bevel=bevel, drop="w" + met)
    if "w" in sides:
        h.span((x0 - out, x0 + inside), y, (z0s, z1s), code, paint, bevel=bevel, drop="e" + met)


def holes(windows: list, facing: str) -> list:
    """The openings of `windows` [(facing, middle, wide, low, high, kind, arch)...] in the wall that looks `facing`."""
    return [(a - w / 2, a + w / 2, y0, y1 + (w / 2 if arch else 0.0)) for f, a, w, y0, y1, _k, arch in windows if f == facing]


def stone_window(h: House, facing: str, a: float, place: float, wide: float, y: tuple, kind: str, arch: bool = False, brick: float = 0.135, frame: str = CREAM, bars: tuple = (1, 1),
                 stone: str = LIMESTONE, sash: str = "", ring: str = ARCH, shutters: str = "", key: bool = True, box: str = "", box_out: float = 0.0, lintel: bool = True, flip: bool = False) -> None:
    """A window set in brick or stone: a thin painted frame, a stone sill, and over it a stone lintel with a keystone or an
    arch of rubbed bricks."""
    w, (y0, y1) = wide / 2, y
    h.window(a, place, wide, y, kind, facing=facing, frame=frame, bars=bars, head="arch" if arch else "flat", sill=False, casing=0.055, sash=sash, shutters=shutters, flip=flip)
    with h._placed(a, place, facing):
        h.span((-w - 0.14, w + 0.14), (y0 - 0.12, y0 + 0.004), (-0.07, 0.085), stone, "plaster", bevel=0.014, drop="n")
        if arch:
            wall_ring = w * 1.44 + 0.03
            brick_arch(h, y1, w + 0.045, wall_ring + 0.045, ring, long=brick)
            if key:
                h.plate([(-0.055, y1 + w + 0.03), (0.055, y1 + w + 0.03), (0.09, y1 + wall_ring + 0.09), (-0.09, y1 + wall_ring + 0.09)], 0, 0.085, stone, "plaster")
            for way in (-1, 1):                                           # the stones it springs from
                h.span(tuple(sorted((way * (w + 0.045), way * (wall_ring + 0.06)))), (y1 - 0.11, y1 + 0.01), (0, 0.06), stone, "plaster", drop="n")
        elif lintel:
            h.span((-w - 0.17, w + 0.17), (y1 + 0.055, y1 + 0.235), (0, 0.045), stone, "plaster", bevel=0.012, drop="n")
            if key:
                h.plate([(-0.06, y1 + 0.045), (0.06, y1 + 0.045), (0.095, y1 + 0.275), (-0.095, y1 + 0.275)], 0, 0.075, stone, "plaster", bevel=0.012)
        if box:
            h.flower_box(0.0, y0 - 0.1, wide + 0.06, WOOD_DARK, box, out=box_out)


def brick_arch(h: House, up: float, r_in: float, r_out: float, code: str, start: float = 0.0, end: float = math.pi, long: float = 0.135) -> None:
    """A round arch of bricks on edge round (0, up) of a south wall, on a bed of mortar."""
    n = max(int(round((end - start) * (r_in + 0.08) / long)), 7) | 1
    spot = lambda r, a, z: at(r * math.cos(a), up + r * math.sin(a), z)  # noqa: E731
    bm = bmesh.new()
    for k in range(n):
        a0, a1 = start + (end - start) * k / n, start + (end - start) * (k + 1) / n
        bm.faces.new([bm.verts.new(spot(r, a, 0.02)) for r, a in ((r_in - 0.01, a0), (r_out - 0.008, a0), (r_out - 0.008, a1), (r_in - 0.01, a1))])
    h.add(bm, "c7a78c", "plaster")
    gap = 0.006 / r_in
    for k in range(n):
        a0, a1 = start + (end - start) * k / n + gap, start + (end - start) * (k + 1) / n - gap
        bm = bmesh.new()
        ring = ((r_in, a0), (r_out, a0), (r_out, a1), (r_in, a1))
        near, far = [bm.verts.new(spot(r, a, 0.05)) for r, a in ring], [bm.verts.new(spot(r, a, 0.0)) for r, a in ring]
        bm.faces.new(near)
        for i in range(4):
            bm.faces.new((far[i], far[(i + 1) % 4], near[(i + 1) % 4], near[i]))
        h.add(bm, shade(code, h.rng.uniform(0.86, 1.1)), "plaster")


def drum(h: House, x: float, z: float, profile: list, code: str, paint: str = "brick", sides: int = 14) -> None:
    """A round wall of `profile` [(radius, up)...]: whole bricks run round it, their courses level."""
    top, tall = BANDS[paint]
    high = tall / TEXEL
    marks = []
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        cuts = [y0, *[k * high for k in range(math.floor(y0 / high) + 1, math.ceil(y1 / high)) if y0 + 0.01 < k * high < y1 - 0.01]]
        marks += [(r0 + (r1 - r0) * (c - y0) / (y1 - y0), c) for c in cuts]
    marks.append(profile[-1])
    wide = max(r for r, _ in profile)
    around = round(2 * math.pi * wide * TEXEL / SIZE * 26) / 26
    for (r0, y0), (r1, y1) in zip(marks, marks[1:]):
        bm = bmesh.new()
        rings = [[bm.verts.new(at(x + r * math.sin(2 * math.pi * k / sides), y, z + r * math.cos(2 * math.pi * k / sides))) for k in range(sides)] for r, y in ((r0, y0), (r1, y1))]
        spot = {v: (k, y) for ring, y in zip(rings, (y0, y1)) for k, v in enumerate(ring)}
        for k in range(sides):
            j = (k + 1) % sides
            bm.faces.new((rings[0][k], rings[0][j], rings[1][j], rings[1][k]))
        row = math.floor((y0 + y1) / 2 / high)
        slide = (row * 7 % 26) / 26

        def lay(f, loop, spot=spot, row=row, slide=slide, rings=rings) -> tuple:
            k, y = spot[loop.vert]
            if k == 0 and any(spot[v][0] == sides - 1 for v in f.verts):
                k = sides
            down = 1.0 - min(max(y / high - row, 0.0), 1.0)
            return (k / sides * around + slide, 1.0 - (top + down * tall) / SIZE)
        h.add(bm, code, paint, uv=lay, soft=60.0)


def lamplight(h: House, x: float, y: float, z: float, r: float, strong: str = "5a2c08") -> None:
    """The light in the air round a lantern on a south wall, seen at night only; `z` just before its glass."""
    ember(h, (x, y, z), (r, r), "000000", strong, sides=10, slot=BEAM, middle=shade(strong, 0.36))


def pool(h: House, x: float, y: float, z: float, r: tuple, strong: str = "6a3408") -> None:
    """Lamplight lying on a step or a porch floor, seen at night only."""
    bm = bmesh.new()
    n = 12
    mid = bm.verts.new(at(x, y, z))
    rings = [[bm.verts.new(at(x + r[0] * s * math.sin(2 * math.pi * k / n), y, z + r[1] * s * math.cos(2 * math.pi * k / n))) for k in range(n)] for s in (0.55, 1.0)]
    for k in range(n):
        j = (k + 1) % n
        bm.faces.new((mid, rings[0][k], rings[0][j]))
        bm.faces.new((rings[0][k], rings[1][k], rings[1][j], rings[0][j]))
    inner = colour(shade(strong, 0.55))

    def tint(p) -> tuple:
        d = math.hypot((p.x - x) / r[0], (-p.y - z) / r[1])
        return colour(strong) if d < 0.1 else (inner if d < 0.8 else (0.0, 0.0, 0.0))
    h.add(bm, strong, slot=BEAM, uv=lambda _f, _l: (0.5, 0.5), colours=tint)


def ember(h: House, centre: tuple, r: tuple, rim: str, heart: str, sides: int = 14, slot: int = EMBER, middle: str = "", up: tuple = (0.0, 0.0)) -> None:
    """A round of fire facing south: `heart` in its middle, `rim` round it. On BEAM it is light laid over what is behind."""
    x, y, z = centre
    bm = bmesh.new()
    mid = bm.verts.new(at(x + up[0], y + up[1], z))
    rings = [[bm.verts.new(at(x + up[0] * (1 - s) + r[0] * s * math.sin(2 * math.pi * k / sides), y + up[1] * (1 - s) + r[1] * s * math.cos(2 * math.pi * k / sides), z)) for k in range(sides)] for s in (0.5, 1.0)]
    level = {mid: heart, **{v: middle or heart for v in rings[0]}, **{v: rim for v in rings[1]}}
    for k in range(sides):
        j = (k + 1) % sides
        bm.faces.new((mid, rings[0][k], rings[0][j]))
        bm.faces.new((rings[0][k], rings[1][k], rings[1][j], rings[0][j]))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(at(0, 0, 1)) < 0:
            f.normal_flip()
    by_spot = {tuple(round(q, 5) for q in v.co): colour(c) for v, c in level.items()}
    h.add(bm, heart, slot=slot, uv=lambda _f, _l: (0.5, 0.5), colours=lambda p: by_spot[tuple(round(q, 5) for q in p)])


def _spin(degrees: float, x: float, up: float) -> Matrix:
    """A turn in a south wall's plane round (x, up)."""
    p = at(x, up, 0.0)
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(degrees), 4, "Y") @ Matrix.Translation(-p)


def quoin(h: House, x: float, z: float, way_x: int, way_z: int, y: tuple, long: tuple, out: float, code: str, bevel: float = 0.014) -> None:
    """A corner stone, `long` m along each wall; the sides inside the walls are left out."""
    h.span(tuple(sorted((x + way_x * out, x - way_x * long[0]))), y, tuple(sorted((z + way_z * out, z - way_z * long[1]))), code, "plaster", bevel=bevel,
           drop=("w" if way_x > 0 else "e") + ("n" if way_z > 0 else "s"))


def star(h: House, x: float, y: float, z: float, r: float, code: str = IRON, thick: float = 0.04) -> None:
    """A cast-iron star on the end of a tie rod, holding a brick wall together."""
    outline = [(x + (r if k % 2 == 0 else r * 0.45) * math.sin(math.pi * k / 5), y + (r if k % 2 == 0 else r * 0.45) * math.cos(math.pi * k / 5)) for k in range(10)]
    h.plate(outline, z, z + thick, code, "metal", bevel=0.012)
    h.lathe((x, y, z + thick), [(0.03, 0), (0.03, 0.014), (0.0, 0.022)], STEEL, "metal", sides=6, axis="south")


def pipe(h: House, x: float, z: float, y: tuple, code: str = IRON, facing: str = "south", back: float = 0.06) -> None:
    """A downpipe with its straps and a shoe at the foot, `back` m off the wall behind it."""
    h.rod((x, y[0] + 0.05, z), (x, y[1], z), 0.038, code, "metal", sides=6)
    way = {"south": (0, 1), "north": (0, -1), "east": (1, 0), "west": (-1, 0)}[facing]
    n = max(int((y[1] - y[0]) / 1.5), 1)
    for k in range(n + 1):
        u = y[0] + 0.3 + k * (y[1] - y[0] - 0.5) / n
        h.lathe((x, u, z), [(0.052, 0), (0.052, 0.05)], shade(code, 1.2), "metal", sides=6)
        h.rod((x, u + 0.025, z), (x - way[0] * back, u + 0.025, z - way[1] * back), 0.014, code, "metal", sides=4)
    h.rod((x, y[0] + 0.07, z), (x + way[0] * 0.03, y[0] + 0.02, z + way[1] * 0.03), 0.045, code, "metal", sides=6)


def goose_lamp(h: House, x: float, y: float, z: float, out: float = 0.26) -> None:
    """A swan-neck lamp over a sign on a south wall."""
    line = [(0.0, 0.0), (0.09, 0.1), (out * 0.6, 0.13), (out, 0.05)]
    for (a, u), (b, v) in zip(line, line[1:]):
        h.rod((x, y + u, z + a), (x, y + v, z + b), 0.012, IRON, "metal", sides=4)
    h.lathe((x, y - 0.06, z + out), [(0.09, 0), (0.075, 0.035), (0.025, 0.09), (0.02, 0.12)], TEAL_DEEP, "metal", sides=8, soft=35)
    h.lathe((x, y - 0.085, z + out), [(0.02, 0), (0.045, 0.02), (0.04, 0.05)], "ffffff", slot=GLOW, sides=6, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.lamp(x, y - 0.12, z + out + 0.02, 0.55)


def tamer_ball(h: House, x: float, y: float, z: float, r: float, code: str) -> None:
    h.ball((x, y, z), r, code, "plain", sides=8)
    h.lathe((x, y - r * 0.12, z), [(r * 1.06, 0), (r * 1.06, r * 0.24)], CREAM, sides=8)
    h.lathe((x, y, z + r * 0.9), [(r * 0.32, 0), (r * 0.26, r * 0.24)], CREAM, sides=6, axis="south")


def jar(h: House, x: float, y: float, z: float, r: float, tall: float, code: str) -> None:
    h.lathe((x, y, z), [(r * 0.9, 0), (r, tall * 0.08), (r, tall * 0.72), (r * 0.7, tall * 0.84)], code, "plaster", sides=7, soft=60)
    h.lathe((x, y + tall * 0.82, z), [(r * 0.8, 0), (r * 0.8, tall * 0.13), (0.0, tall * 0.22)], BRASS, "metal", sides=7, soft=60)


def door_leaf(h: House, c: dict, code: str, frame: str, glass: tuple = (1.02, 0.0), kind: str = "cafe", low: float = 0.2, panels: int = 2, bars: tuple = (1, 1)) -> None:
    """The door, from its hinge along +x: stiles and rails proud of its panels, glass from glass[0] up, a brass handle, plate
    and kick plate."""
    w, tall, t = 2 * c["half"], c["tall"], DOOR_THICK
    high = glass[1] or tall - 0.14
    h.part = DOOR
    with h.moved(c["x0"], 0.0, c["wall"] - DOOR_SET):
        h.span((0, w), (0, tall), (0, t), code, "trim", along=at(0, 1, 0))
        for (a, b) in ((0.0, 0.13), (w - 0.13, w)):
            h.span((a, b), (0, tall), (t, t + 0.018), frame, "trim", bevel=0.006, drop="nb")
        for (a, b) in ((0.0, low), (glass[0] - 0.16, glass[0]), (high, tall)):
            h.span((0.13, w - 0.13), (a, b), (t, t + 0.018), frame, "trim", drop="new")
        wide = (w - 0.26 - 0.09 * (panels - 1)) / panels
        for k in range(panels):
            a = 0.13 + k * (wide + 0.09)
            if k:
                h.span((a - 0.09, a), (low, glass[0] - 0.16), (t, t + 0.018), frame, "trim", drop="ntb")
            h.span((a + 0.035, a + wide - 0.035), (low + 0.04, glass[0] - 0.2), (t, t + 0.014), shade(code, 0.92), "trim", bevel=0.012, drop="n")
        with h.moved(w / 2, 0, t):
            h._pane((-w / 2 + 0.13, w / 2 - 0.13), (glass[0], high), 0.004, kind)
            for k in range(bars[0]):
                bx = -w / 2 + 0.13 + (w - 0.26) * (k + 1) / (bars[0] + 1)
                h.span((bx - 0.014, bx + 0.014), (glass[0], high), (0.004, 0.018), frame, drop="ntb")
            for k in range(bars[1]):
                by = glass[0] + (high - glass[0]) * (k + 1) / (bars[1] + 1)
                h.span((-w / 2 + 0.13, w / 2 - 0.13), (by - 0.014, by + 0.014), (0.004, 0.016), frame, drop="new")
        h.span((w - 0.1, w - 0.03), (0.86, 1.12), (t + 0.018, t + 0.024), BRASS, "metal", drop="n")
        h.lathe((w - 0.065, 0.98, t + 0.02), [(0.012, 0), (0.012, 0.035), (0.034, 0.05), (0.034, 0.07), (0.0, 0.082)], BRASS, "metal", sides=8, axis="south")
        h.span((0.02, w - 0.02), (0.02, 0.17), (t + 0.018, t + 0.023), BRASS, "metal", drop="n")
    h.part = 0


def transom(h: House, c: dict, y: tuple, frame: str, kind: str = "cafe", bars: int = 3) -> None:
    """A strip of lit panes over the door."""
    with h._placed(c["door_x"], c["wall"], "south"):
        h._pane((-c["half"] - 0.03, c["half"] + 0.03), y, -0.03, kind)
        for k in range(1, bars + 1):
            bx = -c["half"] + 2 * c["half"] * k / (bars + 1)
            h.span((bx - 0.012, bx + 0.012), y, (-0.03, 0.0), frame, drop="ntb")


# ---------------------------------------------------------------- the Forge Town Shop
def shop() -> House:
    """The corner five-and-dime: red brick with a stepped false front, a brick turret on the street corner under a copper
    cap, a window full of sweets and tamer balls under a striped awning, a water tank on the roof."""
    c = contract("shop")
    h = House(c["body"], seed=21)
    hx, back, front = 3.0, -2.0, c["wall"]
    tx, tz, ap = 2.665, 1.655, 0.5                                       # the turret: eight-sided, ap from its middle to each face
    side = 2 * ap * math.tan(math.pi / 8)
    x0, x1 = c["x0"], c["x1"]
    base, roof = 0.44, 4.86
    west_end, east_end = -hx, 2.3
    win = (-2.72, 0.52)                                                  # the shop window
    windows = [("south", -2.28, 0.76, 3.3, 3.92, "books", True), ("south", -0.86, 0.76, 3.3, 3.92, "lamp", True), ("south", 0.56, 0.76, 3.3, 3.92, "plant", True),
               ("east", -1.15, 0.7, 1.15, 2.1, "shop", False), ("east", -1.15, 0.7, 3.3, 3.95, "lamp", True), ("east", 0.2, 0.7, 3.3, 3.95, "books", True),
               ("north", -1.75, 0.8, 1.15, 2.1, "books", False), ("north", -1.75, 0.74, 3.35, 4.2, "cat", False), ("north", 0.0, 0.74, 3.35, 4.2, "plant", False), ("north", 1.75, 0.74, 3.35, 4.2, "lamp", False),
               ("west", -1.2, 0.7, 1.15, 2.1, "shop", False)]
    # ---- the walls, on a foot of limestone blocks
    front_holes = holes(windows, "south") + [(win[0], win[1], 0.86, 2.56), (x0 - 0.05, x1 + 0.05, 0.0, 2.36)]
    wall(h, (west_end, east_end), (base, roof), (front, 0), BRICK, "brick", [(a, b, max(u, base), v) for a, b, u, v in front_holes], origin=0.0)
    wall(h, (-hx, hx), (base, roof), (back, 0), BRICK, "brick", holes(windows, "north"), facing="north", origin=0.0)
    wall(h, (hx, 0), (base, roof), (back, tz), BRICK, "brick", holes(windows, "east"), facing="east", origin=0.0)
    wall(h, (-hx, 0), (base, roof), (back, front), BRICK, "brick", holes(windows, "west"), facing="west", origin=0.0)
    h.hall(c["door_x"], c["half"], c["wall"], c["hall"], 2.12, DOOR_SET)
    o = 0.06
    wall(h, (-hx - o, hx + o), (0.0, base), (back - o, 0), STONE, "block", facing="north")
    wall(h, (hx + o, 0), (0.0, base), (back - o, tz), STONE, "block", facing="east")
    wall(h, (-hx - o, 0), (0.0, base), (back - o, front + o), STONE, "block", facing="west")
    wall(h, (-hx - o, win[0] - 0.02), (0.0, base), (front + o, 0), STONE, "block")
    wall(h, (win[1], x0 - 0.1), (0.0, base), (front + 0.04, 0), STONE, "block")
    h.span((win[1], x0 - 0.12), (base - 0.03, base + 0.05), (front - 0.03, front + 0.06), LIMESTONE, "plaster", bevel=0.012, drop="new")
    course(h, (-hx, hx), (back, front), (base - 0.03, base + 0.05), o + 0.02, LIMESTONE, sides="nw")
    h.span((hx - 0.03, hx + o + 0.02), (base - 0.03, base + 0.05), (back, tz - ap), LIMESTONE, "plaster", bevel=0.012, drop="wns")
    # Brick piers at the corners and between the upper windows, stone bands, a row of brick teeth, a stone cornice.
    for px in (-hx + 0.16, -1.57, -0.15, 1.28):
        h.span((px - 0.15, px + 0.15), (3.13, 4.5), (front, front + 0.055), BRICK_DEEP, "brick", drop="ntb", origin=0.0)
    h.span((-hx - 0.03, -hx + 0.28), (base + 0.05, 2.98), (front, front + 0.055), BRICK_DEEP, "brick", drop="ntb", origin=0.0)
    for zz in (back + 0.15, front - 0.17):
        h.span((-hx - 0.055, -hx), (base + 0.05, 4.5), (zz - 0.17, zz + 0.17 + (0.055 if zz > 0 else 0)), BRICK_DEEP, "brick", drop="etb", origin=0.0)
    for px in (-hx + 0.12, hx - 0.12):
        h.span((px - 0.17, px + 0.17), (base + 0.05, 4.5), (back - 0.055, back), BRICK_DEEP, "brick", drop="stb", origin=0.0)
    h.span((hx, hx + 0.055), (base + 0.05, 4.5), (back - 0.055, back + 0.3), BRICK_DEEP, "brick", drop="wtb", origin=0.0)
    h.span((-hx - 0.09, 2.2), (2.98, 3.13), (front - 0.02, front + 0.1), LIMESTONE, "plaster", bevel=0.016, drop="n")
    course(h, (-hx, hx), (back, front), (3.0, 3.11), 0.075, LIMESTONE, sides="new")
    for x_, z_, sides in (((-hx, 2.2), (back, front), "s"), ((-hx, hx), (back, front), "new")):
        course(h, x_, z_, (4.5, 4.58), 0.07, shade(ARCH, 1.02), "plaster", sides=sides)
        course(h, x_, z_, (4.74, 4.86), 0.13, LIMESTONE, sides=sides, bevel=0.02)
        course(h, x_, z_, (4.86, 4.95), 0.19, LIMESTONE, sides=sides, bevel=0.02)
    for k in range(25):
        a = -hx + 0.02 + k * (2.12 + hx) / 24
        h.span((a - 0.05, a + 0.05), (4.58, 4.74), (front - 0.02, front + 0.085), BRICK_DEEP if k % 2 else ARCH, "plaster", drop="ntb")
    for k in range(17):
        a = back + 0.1 + k * (front - back - 0.2) / 16
        h.span((-hx - 0.085, -hx + 0.02), (4.58, 4.74), (a - 0.05, a + 0.05), ARCH, "plaster", drop="etb")
        if a < tz - ap - 0.1:
            h.span((hx - 0.02, hx + 0.085), (4.58, 4.74), (a - 0.05, a + 0.05), ARCH, "plaster", drop="wtb")
    # ---- the stepped false front, its copings, the sign and its two lamps
    mid = -0.42
    steps = [(-hx, 5.2), (mid - 1.72, 5.2), (mid - 1.72, 5.52), (mid - 1.08, 5.52), (mid - 1.08, 5.96), (mid + 1.08, 5.96), (mid + 1.08, 5.52), (mid + 1.72, 5.52), (mid + 1.72, 5.2), (2.25, 5.2)]
    h.plate([(-hx, 4.93), (2.25, 4.93), *reversed(steps)], front - 0.24, front, BRICK, "brick", back=True, origin=0.0)
    for (a, u), (b, v) in zip(steps, steps[1:]):
        if u == v:
            h.span((min(a, b) - 0.045, max(a, b) + 0.045), (u - 0.02, u + 0.085), (front - 0.3, front + 0.07), LIMESTONE, "plaster", bevel=0.018)
    for px, u in ((mid - 1.4, 5.605), (mid + 1.4, 5.605)):
        h.lathe((px, u, front - 0.11), [(0.09, 0), (0.09, 0.04), (0.045, 0.07), (0.1, 0.16), (0.075, 0.24), (0.0, 0.29)], LIMESTONE, "plaster", sides=8)
    h.span((-hx, -hx + 0.2), (4.9, 5.2), (back, front - 0.2), BRICK, "brick", drop="b", origin=0.0)
    h.span((hx - 0.2, hx), (4.9, 5.2), (back, tz - 0.3), BRICK, "brick", drop="b", origin=0.0)
    h.span((-hx + 0.2, hx - 0.2), (4.9, 5.2), (back, back + 0.2), BRICK, "brick", drop="bew", origin=0.0)
    for (a, b, z0, z1) in ((-hx - 0.045, -hx + 0.245, back - 0.045, front - 0.28), (hx - 0.245, hx + 0.045, back - 0.045, tz - 0.4), (-hx + 0.24, hx - 0.24, back - 0.045, back + 0.245)):
        h.span((a, b), (5.18, 5.27), (z0, z1), LIMESTONE, "plaster", bevel=0.016, drop="b")
    h.span((-hx + 0.1, hx - 0.1), (4.8, 4.9), (back + 0.1, front - 0.1), "6d6670", "plaster", drop="nsewb")
    h.span((mid - 0.93, mid + 0.93), (5.13, 5.79), (front, front + 0.05), GOLD, bevel=0.016, drop="n")
    h.span((mid - 0.885, mid + 0.885), (5.175, 5.745), (front + 0.046, front + 0.056), MAPLE, "grain", drop="newtb")
    h.words("SHOP", (mid, 5.455, front + 0.056), 0.56, "ffe6a6", 1.5)
    for dx in (-0.5, 0.5):
        goose_lamp(h, mid + dx, 5.86, front + 0.02)
    # ---- the water tank on the roof, a stack, a hatch
    wx, wz = -2.38, 0.5
    for sx in (-0.3, 0.3):
        for sz in (-0.3, 0.3):
            h.rod((wx + sx, 4.88, wz + sz), (wx + sx, 5.6, wz + sz), 0.04, WOOD_DARK, "grain", square=True)
    h.rod((wx - 0.3, 4.95, wz + 0.3), (wx + 0.3, 5.55, wz + 0.3), 0.025, WOOD_DARK, "grain", square=True)
    h.rod((wx - 0.3, 5.55, wz + 0.3), (wx + 0.3, 4.95, wz + 0.3), 0.024, WOOD_DARK, "grain", square=True)
    h.span((wx - 0.44, wx + 0.44), (5.58, 5.65), (wz - 0.42, wz + 0.42), WOOD_DARK, "grain")
    h.lathe((wx, 5.65, wz), [(0.47, 0), (0.44, 0.78)], "b0825a", "batten", sides=12, soft=35)
    for u in (5.74, 6.02, 6.28):
        h.lathe((wx, u, wz), [(0.482 - (u - 5.65) * 0.038, 0), (0.482 - (u - 5.65) * 0.038, 0.035)], IRON, "metal", sides=12)
    h.lathe((wx, 6.42, wz), [(0.52, 0), (0.51, 0.03), (0.06, 0.38), (0.0, 0.4)], COPPER, "metal", sides=12, soft=30)
    h.span((-1.05, -0.5), (4.88, 5.75), (back + 0.35, back + 0.85), BRICK_DEEP, "brick", drop="b", origin=0.0)
    h.span((-1.11, -0.44), (5.73, 5.83), (back + 0.29, back + 0.91), LIMESTONE, "plaster", bevel=0.016)
    for dx in (-0.14, 0.14):
        h.lathe((-0.775 + dx, 5.83, back + 0.6), [(0.085, 0), (0.07, 0.2), (0.095, 0.22), (0.095, 0.27), (0.06, 0.27)], "c06a48", "plaster", sides=8, soft=35)
    # ---- the turret on the corner
    for k in range(8):
        with h.turned(45.0 * k, tx, tz):
            seen = k in (0, 1, 2, 7)
            opening = [(tx - 0.13, tx + 0.13, 1.18, 2.1), (tx - 0.13, tx + 0.13, 3.4, 4.2)] if seen and k != 7 else ([(tx - 0.13, tx + 0.13, 3.4, 4.2)] if seen else [])
            if k in (3, 4, 5):
                wall(h, (tx - side / 2, tx + side / 2), (4.9, 5.0), (tz + ap, 0), BRICK, "brick", origin=0.0)
                continue
            wall(h, (tx - side / 2, tx + side / 2), (base, 5.0), (tz + ap, 0), BRICK, "brick", opening, origin=0.0)
            s2 = side * (ap + 0.05) / ap / 2
            wall(h, (tx - s2, tx + s2), (0.0, base), (tz + ap + 0.05, 0), STONE, "block")
            for i, (_a, _b, u, v) in enumerate(opening):
                h.window(tx, tz + ap, 0.26, (u, v), "hall" if v < 3 else "lamp", frame=CREAM, bars=(0, 1), head="flat", sill=False, casing=0.045)
                h.span((tx - 0.19, tx + 0.19), (u - 0.1, u), (tz + ap, tz + ap + 0.05), LIMESTONE, "plaster", bevel=0.012, drop="n")
                h.span((tx - 0.19, tx + 0.19), (v + 0.05, v + 0.17), (tz + ap, tz + ap + 0.035), LIMESTONE, "plaster", bevel=0.012, drop="n")
    grow = 1.0 / math.cos(math.pi / 8)
    for (u, tall, out, code) in ((base - 0.03, 0.08, 0.065, LIMESTONE), (2.98, 0.15, 0.07, LIMESTONE), (4.5, 0.08, 0.045, ARCH), (4.74, 0.12, 0.06, LIMESTONE), (4.86, 0.1, 0.07, LIMESTONE)):
        h.lathe((tx, u, tz), [((ap + out - 0.012) * grow, 0), ((ap + out) * grow, 0.015), ((ap + out) * grow, tall - 0.015), ((ap + out - 0.012) * grow, tall)], code, "plaster", sides=8, soft=30)
    cap = [(0.55, 0.0), (0.565, 0.05), (0.48, 0.2), (0.42, 0.5), (0.25, 1.0), (0.05, 1.4)]
    h.lathe((tx, 4.96, tz), [(r * grow, u) for r, u in cap], COPPER, "metal", sides=8, soft=25)
    for k in range(8):
        a = math.pi * (k + 0.5) / 4
        for (r0, u0), (r1, u1) in zip(cap[1:], cap[2:]):
            h.rod((tx + r0 * grow * math.sin(a), 4.96 + u0, tz + r0 * grow * math.cos(a)), (tx + r1 * grow * math.sin(a), 4.96 + u1, tz + r1 * grow * math.cos(a)), 0.018, shade(COPPER, 1.16), "metal", sides=3)
    h.lathe((tx, 6.33, tz), [(0.05, 0), (0.095, 0.05), (0.095, 0.12), (0.03, 0.17), (0.02, 0.24), (0.0, 0.5)], GOLD, "metal", sides=8)
    # ---- the shop window: a timber front with jars and tamer balls on its shelves, rooms of shelves behind them
    z0, z1 = front - 0.06, front + 0.27
    wide = win[1] - win[0]
    for k in range(3):
        a = win[0] + wide * k / 3
        with h._placed(a + wide / 6, front, "south"):
            h._pane((-wide / 6, wide / 6), (0.86, 2.56), -0.07, "shop", flip=k == 1)
    wall(h, (win[0] - 0.04, win[1] + 0.04), (0.0, 0.26), (z1, 0), STONE, "block")
    for way, px in ((-1, win[0] - 0.04), (1, win[1] + 0.04)):
        wall(h, (px, 0), (0.0, 0.26), (front, z1), STONE, "block", facing="west" if way < 0 else "east")
    h.span((win[0] - 0.05, win[1] + 0.05), (0.26, 0.86), (front, z1 - 0.01), MAPLE, "trim", drop="nb")
    for k in range(4):
        a = win[0] + 0.06 + wide * k / 4
        h.span((a + 0.03, a + wide / 4 - 0.15), (0.36, 0.74), (z1 - 0.012, z1 + 0.012), shade(MAPLE, 1.14), "trim", bevel=0.014, drop="n")
    h.span((win[0] - 0.08, win[1] + 0.08), (0.84, 0.92), (front - 0.06, z1 + 0.03), CREAM, bevel=0.016)
    for px in (win[0], win[0] + wide / 3, win[0] + 2 * wide / 3, win[1]):
        end = px in (win[0], win[1])
        g = 0.055 if end else 0.03
        h.span((px - g, px + g), (0.92, 2.5), (z1 - 0.1, z1), CREAM, bevel=0.012, drop="tb")
    for px in (win[0] - 0.05, win[1] - 0.005):
        h.span((px, px + 0.055), (0.92, 2.5), (front - 0.07, z1 - 0.1), CREAM, drop="tbns")
    h.span((win[0], win[1]), (2.06, 2.12), (z1 - 0.07, z1 - 0.02), CREAM, bevel=0.01, drop="ew")
    h.span((win[0] - 0.08, win[1] + 0.08), (2.44, 2.62), (front - 0.04, z1 + 0.02), CREAM, bevel=0.014)
    h.span((win[0] + 0.02, win[1] - 0.02), (1.5, 1.535), (front - 0.05, front + 0.13), WOOD, "grain", drop="n")
    sweets = ["d94f4a", "f0c04a", "e08ab0", "5aa9a4", "8f6cc0", "f2e2c0", "e88a3c", "7fb35c"]
    for k in range(11):
        a = win[0] + 0.17 + k * (wide - 0.34) / 10
        if min(abs(a - (win[0] + wide * i / 3)) for i in (1, 2)) < 0.06:
            a += 0.08
        jar(h, a, 0.92, front + 0.09 + 0.03 * (k % 2), 0.085 + 0.012 * (k % 3), 0.34 + 0.05 * ((k * 5) % 3), sweets[(k * 3) % 8])
    for k in range(6):                                                      # two in each pane, clear of the posts
        a = win[0] + wide * (k // 2 + (0.29 if k % 2 == 0 else 0.71)) / 3
        tamer_ball(h, a, 1.625, front + 0.045, 0.09, [MAPLE, TEAL, GOLD][k % 3])
    # The board over it, then the awning: maple and cream, a scalloped edge.
    h.span((win[0] - 0.05, 0.6), (2.66, 2.95), (front, front + 0.05), GOLD, bevel=0.014, drop="n")
    h.span((win[0] - 0.015, 0.565), (2.69, 2.92), (front + 0.046, front + 0.054), COAL_BLACK, "grain", drop="newtb")
    h.words("Treats and balls", ((win[0] + 0.55) / 2, 2.8, front + 0.054), 0.21, "ffd98a", 2.5)
    a0, a1, n = -2.95, 2.1, 15
    aw = (a1 - a0) / n
    top_line, edge = (front + 0.02, 2.64), (2.215, 2.3)
    for k in range(n):
        xa, xb = a0 + k * aw, a0 + (k + 1) * aw
        code = MAPLE if k % 2 == 0 else CREAM
        h.slab([(xa, top_line[1], top_line[0]), (xb, top_line[1], top_line[0]), (xb, edge[1], edge[0]), (xa, edge[1], edge[0])], 0.022, code, "plaster")
        drop = [(xa, edge[1] + 0.022), (xa, edge[1] - 0.09)] + [((xa + xb) / 2 - aw / 2 * math.cos(math.pi * i / 5), edge[1] - 0.09 - 0.06 * math.sin(math.pi * i / 5)) for i in range(1, 5)] + [(xb, edge[1] - 0.09), (xb, edge[1] + 0.022)]
        h.plate(drop, edge[0], edge[0] + 0.02, code, "plaster")
    for px in (a0, a1 - 0.012):
        h.plate([(top_line[0], top_line[1]), (edge[0], edge[1]), (edge[0], edge[1] - 0.09), (top_line[0], 2.4)], px, px + 0.012, MAPLE, "plaster", facing="east", back=True)
    # ---- the doorway: cream posts, a lit transom, a brass bell, a step, two lanterns
    for (a, b) in ((x0 - 0.13, x0), (x1, x1 + 0.11)):
        h.span((a, b), (0.0, 2.3), (front - 0.15, front + 0.05), CREAM, bevel=0.012, drop="nt")
        h.span((a - 0.012, b + 0.012), (0.0, 0.26), (front, front + 0.07), CREAM, bevel=0.012, drop="nb")
    h.span((x0 - 0.13, x1 + 0.11), (2.02, 2.09), (front - 0.15, front + 0.06), CREAM, bevel=0.012, drop="n")
    transom(h, c, (2.07, 2.32), CREAM, "shop")
    h.span((x0 - 0.15, x1 + 0.12), (2.3, 2.42), (front - 0.05, front + 0.07), CREAM, bevel=0.014, drop="n")
    h.rod((c["door_x"] + 0.3, 2.2, front), (c["door_x"] + 0.3, 2.24, front + 0.24), 0.012, BRASS, "metal", sides=4)
    h.lathe((c["door_x"] + 0.3, 2.06, front + 0.24), [(0.075, 0), (0.06, 0.03), (0.045, 0.1), (0.015, 0.14), (0.015, 0.18)], BRASS, "metal", sides=8, soft=35)
    h.span((x0 - 0.22, x1 + 0.12), (0.0, 0.07), (front, 2.235), LIMESTONE, "plaster", bevel=0.018, drop="bn")
    h.span((c["door_x"] - 0.4, c["door_x"] + 0.4), (0.07, 0.085), (front + 0.09, front + 0.45), MAPLE, "plaster", bevel=0.006, drop="b")
    h.words("Hello", (c["door_x"], 0.085, front + 0.27), 0.2, "fff0cc", 0.6, facing="up")
    lantern(h, x0 - 0.24, 1.72, front, 1.0)
    with h.turned(-22.0, tx, tz):
        lantern(h, tx, 2.5, tz + ap - 0.04, 0.8)
    lamplight(h, x0 - 0.24, 1.7, front + 0.23, 0.42)
    lamplight(h, tx - 0.22, 2.48, tz + ap + 0.09, 0.3)
    for dx in (-0.5, 0.5):
        lamplight(h, mid + dx, 5.62, front + 0.07, 0.34, "4a2408")
    pool(h, c["door_x"] - 0.1, 0.1, front + 0.27, (0.62, 0.26))
    # ---- the west wall's fading painted sign: a smiling titan and "Treats"
    with h._placed(-0.2, -hx, "west"):
        old = lambda code: shade(code, 1.0)  # noqa: E731
        h.span((-1.12, 1.12), (3.2, 4.42), (0.0, 0.012), old("d9b896"), "plaster", drop="n")
        h.span((-1.05, 1.05), (3.26, 4.36), (0.008, 0.017), old("c98d6c"), "plaster", drop="ntbew")
        h.lathe((-0.6, 3.8, 0.017), [(0.36, 0), (0.36, 0.006)], old("eebc78"), "plaster", sides=16, axis="south")
        for sx in (-1, 1):
            h.plate([(-0.6 + sx * 0.3, 3.98), (-0.6 + sx * 0.36, 4.27), (-0.6 + sx * 0.12, 4.13)], 0.012, 0.023, old("eebc78"), "plaster")
            h.lathe((-0.6 + sx * 0.13, 3.87, 0.024), [(0.045, 0), (0.045, 0.004)], "6e4436", "plaster", sides=8, axis="south")
        h.arch((-0.6, 3.77), 0.13, 0.17, 0.018, 0.036, "6e4436", "plaster", sides=6, start=math.pi, end=2 * math.pi)
        h.words("Treats", (0.36, 3.92, 0.018), 0.44, old("f6e3bc"), 1.15)
        h.span((-0.12, 0.84), (3.5, 3.55), (0.012, 0.02), old("f0d6a4"), "plaster", drop="n")
    # ---- windows, pipes, the back door
    for f, a, w, u, v, kind, arch in windows:
        place = {"south": front, "north": back, "east": hx, "west": -hx}[f]
        stone_window(h, f, a, place, w, (u, v), kind, arch, bars=(1, 1), box="daisy" if (f, a) == ("south", -0.86) else "", key=f != "north")
    pipe(h, -hx + 0.42, back - 0.1, (0.0, 4.72), facing="north", back=0.1)
    pipe(h, hx + 0.1, -1.72, (0.0, 4.72), facing="east", back=0.1)
    with h._placed(0.75, back, "north"):
        for (a, b) in ((-0.6, -0.48), (0.48, 0.6)):
            h.span((a, b), (0.0, 2.1), (0, 0.13), CREAM, bevel=0.012, drop="nb")
        h.span((-0.61, 0.61), (2.0, 2.12), (0, 0.135), CREAM, bevel=0.012, drop="n")
        h.span((-0.48, 0.48), (0.0, 2.0), (0, 0.092), TEAL_DEEP, "batten", drop="nb", along=at(0, 1, 0))
        for u in (0.3, 1.62):
            h.span((-0.48, 0.48), (u, u + 0.13), (0.09, 0.112), shade(TEAL, 0.95), drop="new")
        h.lathe((-0.38, 1.0, 0.092), [(0.03, 0), (0.03, 0.05), (0.0, 0.07)], BRASS, "metal", sides=6, axis="south")
        h.span((-0.68, 0.68), (2.32, 2.37), (0, 0.22), COPPER, "metal", bevel=0.01, drop="n")
        h.span((-0.55, 0.55), (0.0, 0.06), (0.04, 0.24), LIMESTONE, "plaster", bevel=0.012, drop="nb")
    for (cx, u, s) in ((1.9, 0.0, 0.42), (2.36, 0.0, 0.36), (1.96, 0.42, 0.34)):
        zc = back - 0.13
        h.span((cx - s / 2, cx + s / 2), (u, u + s), (back - 0.24, back - 0.02), shade(WOOD, 1.0 + 0.1 * (s < 0.4)), "grain", bevel=0.01, drop="s")
        for dy in (0.03, s - 0.09):
            h.span((cx - s / 2 - 0.004, cx + s / 2 + 0.004), (u + dy, u + dy + 0.06), (back - 0.248, zc), WOOD_DARK, "grain", drop="s")
    # ---- what grows: orange creeper up the back of the east wall, autumn flowers and grass along the foot
    h.vine([(hx, 0.4, -1.95), (hx, 1.3, -1.9), (hx, 2.4, -1.82), (hx, 3.3, -1.72), (hx, 4.2, -1.75)], ("autumn", "autumn", "bush2"), (0.52, 0.26), facing=90, spread=0.15, out=0.03, gap=0.15, lift=0.03)
    h.vine([(hx, 2.6, -1.8), (hx, 2.9, -1.2), (hx, 2.82, -0.5), (hx, 2.9, 0.1)], ("autumn", "autumn"), (0.36, 0.2), facing=90, spread=0.1, out=0.03, gap=0.15, lift=0.03)
    foot = hx + 0.12
    h.tufts((back, tz - ap - 0.1), foot, along="z", way=1, kinds=("tuft", "hosta", "autumn"), gap=0.22, size=(0.16, 0.26))
    h.tufts((back, front - 0.1), -foot, along="z", way=-1, kinds=("tuft", "hosta", "tuft", "daisy"), gap=0.22, size=(0.16, 0.26))
    h.tufts((-hx, 0.0), back - 0.12, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.26, size=(0.14, 0.22))
    h.tufts((-hx + 0.1, win[1]), z1 + 0.06, along="x", way=1, kinds=("tuft", "autumn", "tuft", "hosta"), gap=0.2, size=(0.12, 0.2))
    for z, kind in ((-0.35, "autumn"), (0.5, "bush")):
        h.bush((hx + 0.1, -0.02, z), 0.17, kind, cards=4, half="w")
    door_leaf(h, c, MAPLE, shade(MAPLE, 1.12), glass=(0.98, 0.0), kind="shop", bars=(1, 1))
    return h


# ---------------------------------------------------------------- the Forge Gym
## The gym's name board over the doors' rail (tests/story/test_hollow_fixes.gd: BOARD_Y, LETTERS_OFF) and the furnace window over it.
BOARD_Y, LETTERS_OFF = 3.05, 0.173
FURNACE_Y = 4.1
TEETH = 3
## The chimney's middle; its lip glows 11 m up (effects/build_fire_air.gd, GYM_TOP).
CHIMNEY = (-3.199, -3.1245)


def iron_window(h: House, facing: str, a: float, place: float, wide: float, y: tuple, bars: tuple = (3, 3)) -> None:
    """A works' window: a steel frame of small panes under a brick arch, fire in the hall behind it."""
    stone_window(h, facing, a, place, wide, y, "works", True, frame=STEEL, bars=bars, sash=IRON, brick=0.15 if facing == "south" else 0.2)
    with h._placed(a, place, facing):
        h.span((-wide / 2, wide / 2), (y[1] - 0.025, y[1] + 0.025), (-0.07, -0.04), IRON, "metal", drop="new")
        h.span((-0.014, 0.014), (y[1] + 0.02, y[1] + wide / 2 - 0.01), (-0.07, -0.046), IRON, "metal", drop="ntb")


def sliding_door(h: House, x: float, wide: float, y: tuple, z: float) -> None:
    """One leaf of the foundry's iron doors, pushed aside: plates in a riveted frame, a brace, two wheels on the rail."""
    a, b = x - wide / 2, x + wide / 2
    h.span((a, b), y, (z, z + 0.05), STEEL, "metal", drop="n", along=at(0, 1, 0))
    for (p, q) in ((a, a + 0.12), (b - 0.12, b)):
        h.span((p, q), y, (z + 0.045, z + 0.08), IRON, "metal", bevel=0.008, drop="n")
    for u in (y[0], (y[0] + y[1]) / 2 - 0.06, y[1] - 0.12):
        h.span((a + 0.12, b - 0.12), (u, u + 0.12), (z + 0.045, z + 0.078), IRON, "metal", bevel=0.008, drop="new")
    mid = (y[0] + y[1]) / 2
    for (u, v) in ((y[0] + 0.12, mid - 0.06), (mid + 0.06, y[1] - 0.12)):
        h.rod((a + 0.14, u + 0.03, z + 0.055), (b - 0.14, v - 0.03, z + 0.055), 0.016, IRON, "metal", square=True, wide=0.045)
    for u in (y[0] + 0.06, y[0] + 0.62, mid, y[1] - 0.62, y[1] - 0.06):
        for p in (a + 0.06, b - 0.06):
            h.lathe((p, u, z + 0.08), [(0.026, 0), (0.016, 0.018)], "848c96", "metal", sides=5, axis="south", soft=70)
    for p in (a + 0.22, b - 0.22):
        h.span((p - 0.03, p + 0.03), (y[1] - 0.05, y[1] + 0.15), (z + 0.08, z + 0.1), IRON, "metal", drop="n")
        h.lathe((p, y[1] + 0.16, z + 0.035), [(0.075, 0), (0.075, 0.04)], "848c96", "metal", sides=10, axis="south")


def gym() -> House:
    """A foundry hall: soot-dark brick below and red above, three saw teeth along its roof with their glass to the west, a
    round furnace window over the iron doors, a tall round chimney at the back."""
    c = contract("gym")
    h = House(c["body"], seed=8)
    hx, back, front = 3.86, -3.72, c["wall"]
    x0, x1 = c["x0"], c["x1"]
    base, belt, eave, peak = 0.4, 2.62, 4.98, 6.85
    tooth = 2 * hx / TEETH
    slope = (peak - eave) / tooth
    bays = [-hx + tooth * (k + 0.5) for k in range(TEETH)]
    big = [("south", bays[0], 1.3, 3.2, 3.86, "works", True), ("south", bays[2], 1.3, 3.2, 3.86, "works", True)]
    sides = [("east", z, 1.15, 3.2, 3.9, "works", True) for z in (-2.35, -0.05, 2.25)] + [("west", z, 1.15, 3.2, 3.9, "works", True) for z in (-0.95, 0.75, 2.45)]
    backs = [("north", a, 1.15, 3.2, 3.9, "works", True) for a in (0.2, 2.5)]
    low = [("east", 2.25, 0.8, 1.2, 1.95, "works", False), ("west", 2.45, 0.8, 1.2, 1.95, "works", False)]
    windows = big + sides + backs + low
    # ---- the walls: limestone foot, soot brick, a limestone belt, red brick
    door_hole = (x0 - 0.05, x1 + 0.05, 0.0, 2.45)
    wall(h, (-hx, hx), (base, belt), (front, 0), SOOT, "brick", [(door_hole[0], door_hole[1], base, 2.45)], origin=0.0)
    wall(h, (-hx, hx), (belt, eave), (front, 0), BRICK, "brick", holes(windows, "south") + [(-0.62, 0.62, FURNACE_Y - 0.62, FURNACE_Y + 0.62)], origin=0.0)
    for facing, run, place in (("north", (-hx, hx), back), ("east", (back, front), hx), ("west", (back, front), -hx)):
        for (u, v, code) in ((base, belt, SOOT), (belt, eave, BRICK)):
            cut = [q for q in holes(windows, facing) if u <= q[2] < v]
            args = (run, (u, v), (place, 0)) if facing == "north" else ((place, 0), (u, v), run)
            wall(h, *args, code, "brick", cut, facing=facing, origin=0.0)
    h.hall(c["door_x"], c["half"], c["wall"], c["hall"], 2.45, DOOR_SET)
    o = 0.07
    for run in ((-hx - o, x0 - 0.12), (x1 + 0.12, hx + o)):
        wall(h, run, (0.0, base), (front + o, 0), STONE, "block")
        h.span((run[0] - 0.02 * (run[0] < 0), run[1] + 0.02 * (run[1] > 1)), (base - 0.03, base + 0.05), (front - 0.03, front + o + 0.02), LIMESTONE, "plaster", bevel=0.012, drop="n")
    wall(h, (-hx - o, hx + o), (0.0, base), (back - o, 0), STONE, "block", facing="north")
    for way, facing in ((1, "east"), (-1, "west")):
        wall(h, (way * (hx + o), 0), (0.0, base), (back - o, front + o), STONE, "block", facing=facing)
    course(h, (-hx, hx), (back, front), (base - 0.03, base + 0.05), o + 0.02, LIMESTONE, sides="new")
    course(h, (-hx, hx), (back, front), (belt - 0.02, belt + 0.12), 0.09, LIMESTONE, bevel=0.016)
    # Piers: at the corners, between the bays above the doors, along the sides.
    for px in (-hx + 0.17, hx - 0.17):
        h.span((px - 0.2, px + 0.2), (base + 0.05, belt - 0.02), (front, front + 0.075), shade(SOOT, 0.9), "brick", drop="ntb", origin=0.0)
        h.span((px - 0.2, px + 0.2), (belt + 0.12, eave - 0.1), (front, front + 0.075), BRICK_DEEP, "brick", drop="ntb", origin=0.0)
    for px in (-tooth / 2, tooth / 2):
        h.span((px - 0.17, px + 0.17), (2.93, eave - 0.1), (front, front + 0.075), BRICK_DEEP, "brick", drop="nt", origin=0.0)
        h.plate([(px - 0.2, 2.93), (px + 0.2, 2.93), (px + 0.1, 2.78), (px - 0.1, 2.78)], front, front + 0.1, LIMESTONE, "plaster", bevel=0.012)
    for way, stops in ((1, (back + 0.2, -1.2, 1.1, front - 0.2)), (-1, (-0.1, 1.6, front - 0.2))):
        for z in stops:
            for (u, v, code) in ((base + 0.05, belt - 0.02, shade(SOOT, 0.9)), (belt + 0.12, eave - 0.1, BRICK_DEEP)):
                h.span(tuple(sorted((way * hx, way * (hx + 0.1)))), (u, v), (z - 0.2, z + 0.2), code, "brick", drop=("w" if way > 0 else "e") + "tb", origin=0.0)
            h.plate([(z - 0.23, eave - 0.1), (z + 0.23, eave - 0.1), (z + 0.23, eave - 0.02), (z - 0.23, eave - 0.02)], way * hx, way * (hx + 0.14), LIMESTONE, "plaster", facing="east", bevel=0.012)
    # ---- the saw teeth: brick ends with stone copings, roofs of seamed iron, the glass between them
    zr = (back + 0.14, front - 0.14)
    for k in range(TEETH):
        w0, w1 = -hx + tooth * k, -hx + tooth * (k + 1)
        for z0, z1, facing in ((front - 0.24, front, 1), (back + 0.24, back, -1)):
            h.plate([(w0, eave), (w1, eave), (w1, eave + 0.02), (w0 + 0.12, peak), (w0, peak)], z0, z1, BRICK, "brick", back=True, origin=0.0)
        for z in (front - 0.12, back + 0.12):
            lift = 0.05
            h.rod((w0 - 0.07, peak + lift + slope * 0.07 + 0.0, z), (w1 + 0.0, eave + lift + 0.015, z), 0.045, LIMESTONE, "plaster", square=True, wide=0.17)
            h.span((w0 - 0.1, w0 + 0.24), (peak + 0.0, peak + 0.2), (z - 0.2, z + 0.2) if k else (z - 0.19, z + 0.19), LIMESTONE, "plaster", bevel=0.02)
        h.slope(zr, [(w0 + 0.02, peak - 0.06), (w1, eave - 0.02)], "6b7480", "metal", 0.09, along="z", lip=False, under="4a4a50")
        n = 8
        for j in range(n):
            z = zr[0] + 0.1 + (zr[1] - zr[0] - 0.2) * j / (n - 1)
            h.rod((w0 + 0.04, peak + 0.035, z), (w1 - 0.02, eave + 0.095, z), 0.02, "7d8792", "metal", square=True, wide=0.018)
        # The west side of each tooth: a strip of steel windows, lit from below at night.
        foot = eave + 0.02
        wall(h, (w0, 0), (foot, foot + 0.28), zr, "8b8f96", "metal", facing="west")
        n = 5
        long = (zr[1] - zr[0] - 0.16) / n
        for j in range(n):
            z = zr[0] + 0.08 + long * (j + 0.5)
            with h._placed(z, w0, "west"):
                h._pane((-long / 2 + 0.05, long / 2 - 0.05), (foot + 0.28, peak - 0.12), -0.03, "works", flip=bool(j % 2))
                for u in (foot + 0.28 + (peak - 0.4 - foot) * i / 3 for i in (1, 2)):
                    h.span((-long / 2, long / 2), (u - 0.014, u + 0.014), (-0.03, 0.0), IRON, "metal", drop="new")
                for i in (-1, 0, 1):
                    h.span((i * long / 4 - 0.013, i * long / 4 + 0.013), (foot + 0.28, peak - 0.12), (-0.03, 0.002), IRON, "metal", drop="ntb")
                h.span((-long / 2 - 0.05, -long / 2 + 0.05), (foot + 0.24, peak - 0.1), (-0.05, 0.035), STEEL, "metal", drop="ntb")
        with h._placed(zr[1] - 0.04, w0, "west"):
            h.span((-0.05, 0.05), (foot + 0.24, peak - 0.1), (-0.05, 0.035), STEEL, "metal", drop="ntb")
        h.span((w0 - 0.05, w0 + 0.03), (foot + 0.22, foot + 0.3), zr, STEEL, "metal", bevel=0.01, drop="ens")
        h.span((w0 - 0.09, w0 + 0.12), (peak - 0.12, peak + 0.07), zr, IRON, "metal", bevel=0.014, drop="ns")
        if k:                                                               # two round vents on the ridge
            for z in (-0.9,):
                h.lathe((w0 + 0.55, peak - 0.42, z), [(0.14, 0), (0.14, 0.42), (0.2, 0.44), (0.2, 0.56), (0.06, 0.68), (0.0, 0.7)], "8b939d", "metal", sides=8, soft=35)
    h.span((hx - 0.02, hx + 0.12), (eave - 0.06, eave + 0.06), (back - 0.05, front + 0.05), IRON, "metal", bevel=0.014)    # the east gutter
    course(h, (-hx, hx), (back, front), (eave - 0.1, eave - 0.01), 0.1, LIMESTONE, sides="wsn", bevel=0.016)
    # ---- the furnace window: a ring of rubbed brick, an iron rim and spokes, the fire behind it
    with h.moved(0.0, 0.0, front):
        r = 0.6
        brick_arch(h, FURNACE_Y, r + 0.06, r + 0.27, ARCH, 0.0, 2 * math.pi, long=0.155)
        for a in (0, 90, 180, 270):
            with h._Move(h, _spin(a, 0.0, FURNACE_Y)):
                h.plate([(-0.055, FURNACE_Y + r + 0.04), (0.055, FURNACE_Y + r + 0.04), (0.085, FURNACE_Y + r + 0.31), (-0.085, FURNACE_Y + r + 0.31)], 0, 0.085, LIMESTONE, "plaster", bevel=0.012)
        h.arch((0, FURNACE_Y), r - 0.03, r + 0.07, -0.1, 0.075, IRON, "metal", sides=16, end=2 * math.pi)
        ember(h, (0, FURNACE_Y, -0.07), (r, r), "a8300c", "ffc04a", sides=16, middle="f27a1c", up=(0.0, -0.14))
        for a in range(0, 180, 45):
            q = math.radians(a)
            h.rod((-r * math.cos(q), FURNACE_Y - r * math.sin(q), -0.01 + 0.002 * a / 45), (r * math.cos(q), FURNACE_Y + r * math.sin(q), -0.01 + 0.002 * a / 45), 0.02, IRON, "metal", square=True, wide=0.028)
        h.lathe((0, FURNACE_Y, -0.02), [(0.13, 0), (0.13, 0.04), (0.06, 0.07), (0.0, 0.075)], STEEL, "metal", sides=10, axis="south")
        ember(h, (0, FURNACE_Y, 0.12), (1.35, 1.1), "000000", "7a2400", sides=16, slot=BEAM, middle="3c0f00")
        ember(h, (0, 1.35, 0.2), (1.5, 1.3), "000000", "4a1600", sides=16, slot=BEAM, middle="240900")
    for x in (-0.75, 0.75):
        h.lamp(x, FURNACE_Y, front + 0.6, 0.8)
    # ---- the doorway: an iron frame with fire in its seams, the doors pushed aside on their rail
    for way, px in ((-1, x0), (1, x1)):
        h.span(tuple(sorted((px, px + way * 0.13))), (0.0, 2.52), (front - 0.15, front + 0.05), IRON, "metal", bevel=0.012, drop="nt")
        h.span(tuple(sorted((px + way * 0.045, px + way * 0.085))), (0.1, 2.44), (front + 0.05, front + 0.056), "f58a24", slot=EMBER, drop="nsewtb".replace("s", ""), uv=lambda _f, _l: (0.5, 0.5))
    h.span((x0 - 0.13, x1 + 0.13), (2.36, 2.56), (front - 0.15, front + 0.054), IRON, "metal", bevel=0.012, drop="n")
    h.span((x0 - 0.085, x1 + 0.085), (2.44, 2.48), (front + 0.054, front + 0.06), "f58a24", slot=EMBER, drop="newtb", uv=lambda _f, _l: (0.5, 0.5))
    for way in (-1, 1):
        sliding_door(h, way * 1.52, 1.4, (0.09, 2.6), front + 0.085)
    h.rod((-2.36, 2.78, front + 0.14), (2.36, 2.78, front + 0.14), 0.03, IRON, "metal", square=True, wide=0.022)
    for px in (-2.36, 2.36):
        h.lathe((px, 2.78, front + 0.09), [(0.06, 0), (0.06, 0.1)], STEEL, "metal", sides=8, axis="south")
    # The name board on the lintel.
    z = front + LETTERS_OFF - 0.006
    h.span((-1.22, 1.22), (BOARD_Y - 0.25, BOARD_Y + 0.25), (front, z - 0.012), GOLD, "metal", bevel=0.016, drop="n")
    h.span((-1.18, 1.18), (BOARD_Y - 0.21, BOARD_Y + 0.21), (z - 0.014, z), COAL_BLACK, "grain", drop="newtb")
    h.words("Forge Gym", (0.0, BOARD_Y - 0.01, z), 0.4, "ffe0a0", 2.1, glow=True)
    # ---- the anvil on its chains, "Bram" on it; star plates, lanterns, horseshoes, a step
    ax, az = 3.0, 3.86
    h.rod((ax, 2.52, front), (ax, 2.52, az + 0.06), 0.022, IRON, "metal", square=True)
    h.rod((ax, 2.25, front + 0.02), (ax, 2.5, az - 0.06), 0.014, IRON, "metal", square=True)
    for dx in (-0.22, 0.22):
        h.rod((ax + dx, 2.2, az), (ax + dx * 0.25, 2.51, az), 0.01, STEEL, "metal", sides=4)
    h.plate([(ax - 0.36, 2.2), (ax - 0.36, 2.09), (ax - 0.13, 2.02), (ax - 0.1, 1.9), (ax - 0.22, 1.86), (ax - 0.22, 1.79), (ax + 0.22, 1.79), (ax + 0.22, 1.86), (ax + 0.1, 1.9), (ax + 0.13, 2.04), (ax + 0.28, 2.1), (ax + 0.48, 2.2)],
            az - 0.05, az + 0.05, "707884", "metal", back=True, bevel=0.01)
    h.words("Bram", (ax - 0.04, 2.13, az + 0.05), 0.125, "ffd98a", 0.4)
    for px, u in ((bays[0], 5.55), (bays[1] - 0.45, 5.75), (bays[2], 5.55)):
        star(h, px, u, front, 0.21)
    for way in (-1, 1):
        lantern(h, way * 2.42, 1.95, front, 1.15)
        lamplight(h, way * 2.42, 1.93, front + 0.25, 0.46)
    for j, px in enumerate((-3.35, -3.05, -2.75)):
        with h.moved(px, 0, front):
            h.arch((0, 1.72 - 0.06 * (j == 1)), 0.075, 0.12, 0.0, 0.035, "8a929c", "metal", sides=5, start=math.radians(-60), end=math.radians(240))
    h.span((-3.55, -2.55), (1.88, 1.96), (front, front + 0.05), WOOD_DARK, "grain", bevel=0.01, drop="n")
    h.span((x0 - 0.5, x1 + 0.5), (0.0, 0.06), (front, 3.96), "8f8a86", "block", bevel=0.014, drop="bn")
    for k in range(6):                                                      # iron strips set in the step
        h.span((x0 - 0.4 + k * 0.42, x0 - 0.36 + k * 0.42), (0.06, 0.068), (front + 0.03, 3.94), IRON, "metal", drop="nb")
    # Quench bucket and a stack of bars under the west window.
    h.lathe((-3.62, 0.0, front + 0.21), [(0.12, 0), (0.155, 0.34), (0.165, 0.34), (0.165, 0.37), (0.14, 0.37), (0.13, 0.3)], WOOD, "batten", sides=9, soft=35)
    h.lathe((-3.62, 0.24, front + 0.21), [(0.153, 0), (0.156, 0.04)], IRON, "metal", sides=9)
    for k, (dx, code) in enumerate(((0.0, STEEL), (0.09, "a8643c"), (0.17, STEEL), (0.05, "8a929c"))):
        h.rod((3.5 + dx, 0.03, front + 0.26 - 0.02 * k), (3.42 + dx, 1.45 - 0.13 * k, front + 0.09), 0.022, code, "metal", square=True)
    # ---- the chimney: a square brick foot out of the back corner, a round stack in bands, a corbelled crown that glows
    cx, cz = CHIMNEY
    f0, f1, g0, g1 = -hx - 0.13, cx + 0.72, back - 0.13, cz + 0.72
    h.span((f0 - 0.05, f1), (0.0, base), (g0 - 0.05, g1 + 0.05), STONE, "block", drop="bt")
    h.span((f0, f1), (base, belt), (g0, g1), shade(SOOT, 0.94), "brick", drop="tb", origin=0.0)
    h.span((f0, f1), (belt, 7.2), (g0, g1), BRICK_DEEP, "brick", drop="tb", origin=0.0)
    for (u, v, out, code) in ((base - 0.03, base + 0.06, 0.07, LIMESTONE), (belt - 0.03, belt + 0.13, 0.05, LIMESTONE), (7.02, 7.14, 0.05, ARCH), (7.14, 7.32, 0.1, LIMESTONE)):
        h.span((f0 - out if f0 - out > -4.09 else -4.09, f1 + out), (u, v), (max(g0 - out, -3.965), g1 + out), code, "plaster", bevel=0.018)
    drum(h, cx, cz, [(0.62, 7.3), (0.6, 7.6), (0.47, 10.55)], BRICK, "brick", sides=14)
    for u, r in ((7.95, 0.592), (9.15, 0.54)):
        h.lathe((cx, u, cz), [(r + 0.012, 0), (r + 0.03, 0.02), (r + 0.03, 0.15), (r + 0.008, 0.17)], IRON, "metal", sides=14, soft=35)
        for way in (-1, 1):
            h.span((cx + way * 0.1 - 0.05, cx + way * 0.1 + 0.05), (u + 0.03, u + 0.14), (cz + r + 0.02, cz + r + 0.06), STEEL, "metal", drop="n")
    drum(h, cx, cz, [(0.506, 9.86), (0.494, 10.12)], "f3d9b8", "brick", sides=14)
    h.lathe((cx, 10.5, cz), [(0.47, 0), (0.52, 0.05), (0.52, 0.17), (0.58, 0.22), (0.58, 0.4), (0.54, 0.44), (0.54, 0.6), (0.42, 0.62), (0.4, 0.5)], ARCH, "plaster", sides=14, soft=30)
    ember_lid(h, cx, 11.06, cz, 0.42)
    h.rod((cx + 0.2, 7.3, cz + 0.62), (cx + 0.16, 10.5, cz + 0.5), 0.012, IRON, "metal", sides=4)
    h.rod((cx - 0.05, 7.3, cz + 0.65), (cx - 0.05, 10.5, cz + 0.52), 0.012, IRON, "metal", sides=4)
    for k in range(11):                                                     # its ladder
        t = k / 11
        h.rod((cx + 0.2 - 0.04 * t, 7.45 + 3.0 * t, cz + 0.612 - 0.115 * t), (cx - 0.05, 7.45 + 3.0 * t, cz + 0.642 - 0.12 * t), 0.012, IRON, "metal", sides=3)
    # ---- windows, gutters, the coal door at the back
    for f, a, w, u, v, _kind, arch in windows:
        place = {"south": front, "north": back, "east": hx, "west": -hx}[f]
        if arch:
            iron_window(h, f, a, place, w, (u, v), bars=(3, 1) if f == "south" else (2, 0))
        else:
            stone_window(h, f, a, place, w, (u, v), "works", False, frame=STEEL, bars=(3, 1), sash=IRON, key=False)
    pipe(h, 3.35, back - 0.1, (0.0, eave - 0.1), facing="north", back=0.1, code=STEEL)
    pipe(h, hx + 0.12, -3.2, (0.0, eave - 0.05), facing="east", back=0.12, code=STEEL)
    with h._placed(-1.6, back, "north"):                                    # a wide loading door
        h.span((-0.85, 0.85), (2.1, 2.3), (0, 0.09), LIMESTONE, "plaster", bevel=0.014, drop="n")
        h.span((-0.72, 0.72), (base, 2.1), (0, 0.04), TEAL_DEEP, "batten", drop="nb", along=at(0, 1, 0))
        for px in (-0.72, 0.0, 0.62):
            h.span((px, px + 0.1), (base, 2.1), (0.035, 0.065), shade(TEAL_DEEP, 1.18), drop="nb")
        for u in (0.5, 1.2, 1.95):
            h.span((-0.72, 0.72), (u, u + 0.09), (0.035, 0.07), IRON, "metal", drop="n")
        h.span((-0.85, 0.85), (0.0, 0.2), (0.0, 0.22), LIMESTONE, "block", bevel=0.014, drop="nb")
    # ---- a little green in the cracks
    foot = hx + 0.14
    h.tufts((back + 1.4, front - 0.3), -foot, along="z", way=-1, kinds=("tuft", "autumn", "tuft"), gap=0.34, size=(0.14, 0.24))
    h.tufts((back, front - 0.3), foot, along="z", way=1, kinds=("tuft", "hosta", "autumn"), gap=0.32, size=(0.14, 0.24))
    h.tufts((-0.6, hx), back - 0.13, along="x", way=-1, kinds=("tuft", "moss"), gap=0.34, size=(0.14, 0.22))
    h.vine([(hx, 0.4, -2.9), (hx, 1.3, -2.85), (hx, 2.3, -2.9)], ("ivy", "autumn", "bush2"), (0.46, 0.24), facing=90, spread=0.14, out=0.03, gap=0.17, lift=0.02)
    # ---- the door: riveted iron with a barred, glowing slot
    door_leaf(h, c, "565d67", IRON, glass=(1.5, 1.98), kind="works", low=0.16, bars=(4, 0))
    h.part = DOOR
    with h.moved(c["x0"], 0.0, c["wall"] - DOOR_SET):
        for u in (0.3, 0.75, 1.2, 1.62, 2.1):
            for a in (0.065, 2 * c["half"] - 0.065):
                if u == 1.2 and a > 1:
                    continue
                h.lathe((a, u, DOOR_THICK + 0.018), [(0.022, 0), (0.014, 0.014)], "848c96", "metal", sides=5, axis="south", soft=70)
    h.part = 0
    return h


def ember_lid(h: House, x: float, y: float, z: float, r: float, sides: int = 14) -> None:
    """Glowing coals seen down a chimney's throat."""
    bm = bmesh.new()
    mid = bm.verts.new(at(x, y, z))
    ring = [bm.verts.new(at(x + r * math.sin(2 * math.pi * k / sides), y, z + r * math.cos(2 * math.pi * k / sides))) for k in range(sides)]
    for k in range(sides):
        bm.faces.new((mid, ring[k], ring[(k + 1) % sides]))
    h.add(bm, "f58a24", slot=EMBER, uv=lambda _f, _l: (0.5, 0.5))


# ---------------------------------------------------------------- the Stage Inn (home)
def coach(h: House, x: float, y: float, z: float, s: float) -> None:
    """The painted coach on the inn's sign, facing south."""
    with h.moved(x, y, z, s):
        h.plate([(-0.3, -0.02), (0.24, -0.02), (0.29, 0.1), (0.3, 0.27), (-0.3, 0.27), (-0.34, 0.12)], 0, 0.02, MAPLE, "plain")
        h.span((-0.35, 0.34), (0.27, 0.32), (0, 0.03), GOLD, "plain", drop="n")
        h.span((-0.2, -0.03), (0.09, 0.22), (0.02, 0.026), "ffe9b8", "plain", drop="newtb")
        h.span((0.04, 0.2), (0.09, 0.22), (0.02, 0.026), "ffe9b8", "plain", drop="newtb")
        h.rod((0.3, 0.02, 0.01), (0.5, 0.02, 0.01), 0.013, WOOD_DARK, "plain", square=True)
        for wx, r in ((-0.2, 0.13), (0.19, 0.1)):
            h.arch((wx, -0.05), r - 0.028, r, 0.018, 0.045, WOOD_DARK, "plain", sides=10, end=2 * math.pi)
            for a in (0, 60, 120):
                q = math.radians(a)
                h.rod((wx - r * 0.85 * math.cos(q), -0.05 - r * 0.85 * math.sin(q), 0.028), (wx + r * 0.85 * math.cos(q), -0.05 + r * 0.85 * math.sin(q), 0.028), 0.008, GOLD, "plain", sides=3)


def crossed_rail(h: House, x: tuple, y: float, z: float, code: str = WHITE) -> None:
    """A gallery's railing: two rails and a pair of crossed laths in a square, as on the old coaching inns."""
    h.span(x, (y + 0.72, y + 0.79), (z - 0.05, z + 0.05), code, bevel=0.012, drop="ew")
    h.span(x, (y + 0.1, y + 0.15), (z - 0.03, z + 0.03), code, drop="ew")
    n = max(round((x[1] - x[0]) / 0.56), 1)
    for k in range(n):
        a, b = x[0] + (x[1] - x[0]) * k / n, x[0] + (x[1] - x[0]) * (k + 1) / n
        if k:
            h.span((a - 0.022, a + 0.022), (y + 0.15, y + 0.72), (z - 0.022, z + 0.022), code, drop="tb")
        h.rod((a + 0.02, y + 0.16, z), (b - 0.02, y + 0.71, z), 0.02, code, "trim", square=True, wide=0.014)
        h.rod((a + 0.02, y + 0.71, z + 0.004), (b - 0.02, y + 0.16, z + 0.004), 0.02, code, "trim", square=True, wide=0.014)


def inn() -> House:
    """The stagecoach inn: limestone below, cream boards above, one great shingle roof sweeping down over a gallery on
    turned posts, three dormers in it, a brick chimney at each end, the coach on its sign."""
    c = contract("home")
    h = House(c["body"], seed=5)
    hx, back, front = 2.48, -1.96, c["wall"]
    x0, x1 = c["x0"], c["x1"]
    base, floor, edge, pz = 0.34, 2.62, 2.17, 2.03
    boards, roof = "f6ead0", "95664f"
    ridge_z, ridge = -0.55, 6.6
    windows = [("south", -1.86, 0.62, 1.0, 2.0, "lamp", TEAL), ("south", -0.6, 0.62, 1.0, 2.0, "cafe", TEAL), ("south", 1.98, 0.52, 1.0, 2.0, "plant", ""),
               ("south", -1.86, 0.58, 3.2, 4.3, "books", TEAL), ("south", -0.6, 0.58, 3.2, 4.3, "cat", TEAL), ("south", 1.89, 0.54, 3.2, 4.3, "lamp", TEAL),
               ("east", 0.42, 0.62, 1.05, 1.95, "books", ""), ("east", 0.42, 0.54, 3.25, 4.2, "plant", TEAL), ("east", -1.5, 0.55, 3.25, 4.2, "lamp", ""),
               ("west", 0.42, 0.62, 1.05, 1.95, "cafe", ""), ("west", 0.42, 0.54, 3.25, 4.2, "lamp", TEAL), ("west", -1.5, 0.55, 3.25, 4.2, "books", ""),
               ("north", -1.5, 0.7, 1.05, 1.95, "cafe", ""), ("north", 1.6, 0.7, 1.05, 1.95, "books", ""), ("north", -1.5, 0.66, 3.25, 4.2, "lamp", TEAL), ("north", 0.05, 0.66, 3.25, 4.2, "plant", TEAL), ("north", 1.6, 0.66, 3.25, 4.2, "books", TEAL)]
    gallery = (0.2, 1.2)                                                   # the gallery's double door

    def cut(facing: str, low: bool) -> list:
        return [(a - w / 2, a + w / 2, u, v) for f, a, w, u, v, _k, _s in windows if f == facing and (u < floor) == low]
    # ---- the walls: limestone blocks to the gallery's floor, cream boards over it
    wall(h, (-hx, hx), (0.0, floor), (front, 0), STONE, "block", cut("south", True) + [(x0 - 0.05, x1 + 0.05, 0.0, 2.4)])
    wall(h, (-hx, hx), (floor, 5.32), (front, 0), boards, "siding", cut("south", False) + [(gallery[0], gallery[1], floor, 4.35)])
    wall(h, (-hx, hx), (0.0, floor), (back, 0), STONE, "block", cut("north", True), facing="north")
    wall(h, (-hx, hx), (floor, 5.16), (back, 0), boards, "siding", cut("north", False), facing="north")
    for way, facing in ((1, "east"), (-1, "west")):
        wall(h, (way * hx, 0), (0.0, floor), (back, front), STONE, "block", cut(facing, True), facing=facing)
        wall(h, (way * hx, 0), (floor, 5.0), (back, front), boards, "siding", cut(facing, False), facing=facing)
        h.plate([(back, 5.0), (front, 5.0), (front, 5.35), (ridge_z, ridge + 0.02), (back, 5.17)], way * (hx - 0.05), way * hx, boards, "siding", facing="east", origin=floor)
    h.hall(c["door_x"], c["half"], c["wall"], c["hall"], 2.12, DOOR_SET)
    course(h, (-hx, hx), (back, front), (floor - 0.12, floor + 0.05), 0.05, WHITE, "trim", sides="new")
    course(h, (-hx, hx), (back, front), (0.0, 0.2), 0.07, LIMESTONE, "block", sides="new")
    h.span((-hx - 0.05, hx + 0.05), (4.98, 5.12), (back - 0.05, back), WHITE, bevel=0.012, drop="s")
    for sx in (-1, 1):                                                      # corner boards on the boards, long stones on the stone
        for cz, sz in ((front, 1), (back, -1)):
            h.span((sx * hx - 0.09, sx * hx + 0.032) if sx > 0 else (sx * hx - 0.032, sx * hx + 0.09), (floor + 0.05, 5.1), tuple(sorted((cz + sz * 0.032, cz - sz * 0.1))), WHITE, bevel=0.012, drop="tb")
            for k in range(7):
                long = 0.34 if k % 2 else 0.2
                quoin(h, sx * hx, cz, sx, sz, (0.2 + k * 0.33, 0.51 + k * 0.33), (long, 0.54 - long), 0.024, shade(LIMESTONE, 1.03 - 0.05 * (k % 2)))
    # ---- windows: stone sills and lintels below, white frames and teal shutters above
    for f, a, w, u, v, kind, sh in windows:
        place = {"south": front, "north": back, "east": hx, "west": -hx}[f]
        if u < floor:
            stone_window(h, f, a, place, w, (u, v), kind, False, frame=WHITE, shutters=sh if f == "south" else "", key=f == "south", lintel=True)
        else:
            h.window(a, place, w, (u, v), kind, facing=f, shutters=sh, head="cap" if f == "south" else "flat", casing=0.075, bars=(1, 1))
    # The gallery's glazed double door.
    gx = (gallery[0] + gallery[1]) / 2
    with h._placed(gx, front, "south"):
        for way in (-1, 1):
            h._pane(tuple(sorted((way * 0.03, way * 0.42))), (floor + 0.75, 4.2), -0.03, "cafe", flip=way > 0)
            h.span(tuple(sorted((way * 0.008, way * 0.5))), (floor + 0.09, floor + 0.77), (-0.06, 0.0), TEAL, drop="n")
            h.span(tuple(sorted((way * 0.09, way * 0.42))), (floor + 0.2, floor + 0.64), (0.0, 0.014), shade(TEAL, 1.12), bevel=0.012, drop="n")
            for (a, b) in ((0.008, 0.075), (0.42, 0.5)):
                h.span(tuple(sorted((way * a, way * b))), (floor + 0.77, 4.3), (-0.04, 0.0), TEAL, drop="ntb")
            h.span(tuple(sorted((way * 0.075, way * 0.42))), (4.2, 4.3), (-0.04, 0.0), TEAL, drop="newt")
            h.span(tuple(sorted((way * 0.075, way * 0.42))), (3.72, 3.75), (-0.04, -0.012), TEAL, drop="new")
            h.span(tuple(sorted((way * 0.5, way * 0.59))), (floor + 0.08, 4.35), (-0.06, 0.045), WHITE, bevel=0.012, drop="nb")
            h.ball((way * 0.05, floor + 0.95, 0.03), 0.024, BRASS, "metal", sides=6)
        h.span((-0.61, 0.61), (4.3, 4.42), (-0.06, 0.055), WHITE, bevel=0.012, drop="n")
        h.span((-0.67, 0.67), (4.42, 4.47), (0, 0.12), WHITE, bevel=0.014, drop="n")
    # ---- the roof: one sweep from the ridge out over the gallery, a shorter one behind
    line_front = [(ridge_z, ridge), (0.95, 5.4), (1.55, 4.99), (1.95, 4.78), (2.165, 4.70)]
    line_back = [(ridge_z, ridge), (-1.72, 5.4), (-1.98, 5.17), (-2.14, 5.08)]
    span_x = (-hx - 0.24, hx + 0.24)
    h.slope(span_x, line_front, roof, "shingle", 0.13, along="x", under="bfe0dc", sag=0.05, edge=shade(roof, 0.75))
    h.slope(span_x, line_back, roof, "shingle", 0.13, along="x", under="c9a884", sag=0.05, edge=shade(roof, 0.75))
    h.ridge(span_x, ridge_z, ridge + 0.17, shade(roof, 0.9), along="x", sag=0.05)
    for way in (1, -1):                                                     # bargeboards up both ends
        for line in (line_front, line_back):
            for (za, ua), (zb, ub) in zip(line, line[1:]):
                h.rod((way * (hx + 0.235), ua + 0.06, za), (way * (hx + 0.235), ub + 0.06, zb), 0.1, WHITE, "trim", square=True, wide=0.022)
    # ---- three dormers
    for xc, kind in ((-1.55, "books"), (0.0, "lamp"), (1.55, "cat")):
        with h.moved(xc, 0, 0):
            face, w, top = 1.12, 0.38, 6.06
            wall(h, (-w, w), (5.2, top), (face, 0), boards, "siding", [(-0.21, 0.21, 5.5, 6.0)], gable=6.38, origin=floor)
            for way in (-1, 1):
                h.plate([(face, 5.2), (face, top), (0.14, top)], way * (w - 0.04), way * w, boards, "siding", facing="east", origin=floor)
                h.span(tuple(sorted((way * (w + 0.02), way * (w - 0.07)))), (5.25, top), (face - 0.06, face + 0.028), WHITE, bevel=0.01, drop="tb")
                h.slope((-0.3, face + 0.14), [(0.0, 6.4), (way * 0.52, 5.985)], roof, "shingle", 0.075, along="z", under="efe4cc", lip=False, steps=1)
            h.window(0.0, face, 0.42, (5.5, 6.0), kind, casing=0.055, bars=(1, 1), sill=False, head="flat")
            h.span((-0.31, 0.31), (5.42, 5.5), (face - 0.04, face + 0.07), WHITE, bevel=0.012, drop="n")
            h.fascia([(0.0, 6.4), (0.53, 5.98)], 0.095, face + 0.12, face + 0.165, WHITE, low=0.045)
            h.rod((0, 6.5, -0.3), (0, 6.5, face + 0.16), 0.03, shade(roof, 0.86), "grain", square=True, wide=0.06)
            h.lathe((0, 6.2, face + 0.03), [(0.055, 0), (0.055, 0.018), (0.0, 0.03)], TEAL, sides=8, axis="south")
    # ---- a brick chimney up each end
    for way in (-1, 1):
        out, zc = way * 2.93, ridge_z
        run = lambda g=0.0, deep=hx - 0.02: tuple(sorted((out + way * g, way * deep)))  # noqa: E731
        h.span(run(), (0.0, 0.5), (zc - 0.56, zc + 0.56), STONE, "block", bevel=0.016, drop="b" + ("w" if way > 0 else "e"))
        h.span(run(), (0.5, 2.7), (zc - 0.5, zc + 0.5), "f0c4b8", "brick", drop="tb" + ("w" if way > 0 else "e"), origin=0.0)
        h.plate([(zc - 0.5, 2.7), (zc + 0.5, 2.7), (zc + 0.33, 3.1), (zc - 0.33, 3.1)], way * (hx - 0.02), out, "f0c4b8", "brick", facing="east", origin=0.0)
        h.span(run(0.0, 2.42), (3.1, 7.02), (zc - 0.33, zc + 0.33), "f0c4b8", "brick", drop="tb", origin=0.0)
        for g, u, tall, code, paint in ((0.0, 6.5, 0.07, LIMESTONE, "plaster"), (0.03, 6.86, 0.09, ARCH, "plaster"), (0.03, 7.0, 0.09, LIMESTONE, "plaster")):
            h.span(tuple(sorted((out + way * min(g, 0.03), way * (2.42 - 0.04 - g)))), (u, u + tall), (zc - 0.36 - g, zc + 0.36 + g), code, paint, bevel=0.014)
        for dz in (-0.15, 0.15):
            h.lathe((way * 2.68, 7.08, zc + dz), [(0.085, 0), (0.07, 0.18), (0.095, 0.2), (0.095, 0.26), (0.06, 0.26)], "c06a48", "plaster", sides=7, soft=35)
        h.span(tuple(sorted((out + way * 0.012, way * 2.4))), (6.28, 6.42), (zc - 0.345, zc + 0.345), "8e9aa2", "metal", drop="b")
    # ---- the porch: flags on a stone edge, square stone piers, the gallery on them, turned posts to the eave
    deck = 0.1
    h.span((-hx - 0.12, x0 - 0.12), (0.0, deck), (front - 0.02, edge), "ddceb0", "block", bevel=0.014, drop="bn")
    h.span((x1 + 0.12, hx + 0.12), (0.0, deck), (front - 0.02, edge), "ddceb0", "block", bevel=0.014, drop="bn")
    h.span((x0 - 0.12, x1 + 0.12), (0.0, deck - 0.02), (front, edge), "d3c3a4", "block", bevel=0.0, drop="bnew")
    posts = (-2.44, -1.22, 0.06, 1.34, 2.44)
    for px in posts:
        h.span((px - 0.13, px + 0.13), (deck, deck + 0.2), (pz - 0.13, pz + 0.13), LIMESTONE, "plaster", bevel=0.016, drop="b")
        h.span((px - 0.1, px + 0.1), (deck + 0.2, 2.3), (pz - 0.1, pz + 0.1), STONE, "block", drop="tb")
        h.span((px - 0.13, px + 0.13), (2.27, 2.39), (pz - 0.13, pz + 0.13), LIMESTONE, "plaster", bevel=0.016)
    h.span((-hx - 0.12, hx + 0.12), (2.39, floor), (pz - 0.09, pz + 0.09), WHITE, bevel=0.012, drop="t")
    for way in (-1, 1):
        h.span(tuple(sorted((way * (hx + 0.1), way * (hx - 0.06)))), (2.41, floor), (front, pz - 0.09), WHITE, drop="ns")
    h.span((-hx - 0.16, hx + 0.16), (floor, floor + 0.08), (front, edge + 0.02), "b89470", "grain", bevel=0.012, drop="n")
    h.span((-hx - 0.1, hx + 0.1), (floor - 0.03, floor), (front, pz), "bfe0dc", "batten", drop="nsewt")
    up0, up1 = floor + 0.08, 4.62
    for px in posts:
        h.span((px - 0.065, px + 0.065), (up0, up0 + 0.86), (pz - 0.065, pz + 0.065), WHITE, bevel=0.012, drop="b")
        h.lathe((px, up0 + 0.86, pz), [(0.045, 0), (0.07, 0.03), (0.045, 0.07), (0.058, 0.2), (0.04, 0.74), (0.065, 0.78), (0.045, 0.82)], WHITE, sides=8, soft=75.0)
        h.span((px - 0.06, px + 0.06), (up0 + 1.66, up1), (pz - 0.06, pz + 0.06), WHITE, bevel=0.01, drop="tb")
        for way in (-1, 1):
            if abs(px + way * 0.3) < hx:
                bracket(h, px + way * 0.05, up1 + 0.01, pz, way, 0.24)
    h.span((-hx - 0.1, hx + 0.1), (up1, up1 + 0.17), (pz - 0.07, pz + 0.07), WHITE, bevel=0.012, drop="t")
    for a, b in zip(posts, posts[1:]):
        crossed_rail(h, (a + 0.065, b - 0.065), up0, pz)
    for way in (-1, 1):
        for (u, v, g) in ((0.72, 0.79, 0.05), (0.1, 0.15, 0.03)):
            h.span((way * 2.44 - g, way * 2.44 + g), (up0 + u, up0 + v), (front, pz - 0.06), WHITE, drop="ns")
        for (z0, z1) in ((front + 0.03, 1.5), (1.5, pz - 0.08)):
            h.rod((way * 2.44, up0 + 0.16, z0), (way * 2.44, up0 + 0.71, z1), 0.02, WHITE, "trim", square=True, wide=0.014)
            h.rod((way * 2.44 + 0.004, up0 + 0.71, z0), (way * 2.44 + 0.004, up0 + 0.16, z1), 0.02, WHITE, "trim", square=True, wide=0.014)
    # ---- the doorway: a stone surround, a lit transom, two lanterns, the inn's board over it
    for (a, b) in ((x0 - 0.17, x0), (x1, x1 + 0.17)):
        h.span((a, b), (0.0, 2.2), (front - 0.15, front + 0.06), LIMESTONE, "plaster", bevel=0.014, drop="nt")
        h.span((a - 0.015, b + 0.015), (0.0, 0.3), (front, front + 0.08), LIMESTONE, "plaster", bevel=0.014, drop="nb")
    h.span((x0 - 0.02, x1 + 0.02), (2.04, 2.1), (front - 0.15, front + 0.03), WHITE, bevel=0.01, drop="n")
    transom(h, c, (2.08, 2.24), WHITE, "cafe")
    h.span((x0 - 0.24, x1 + 0.24), (2.2, 2.39), (front - 0.05, front + 0.09), LIMESTONE, "plaster", bevel=0.016, drop="n")
    for x in (x0 - 0.33, x1 + 0.32):
        lantern(h, x, 1.72, front, 1.05)
        lamplight(h, x, 1.7, front + 0.24, 0.44)
    pool(h, c["door_x"], deck + 0.006, front + 0.55, (0.95, 0.55))
    h.sign("Stage Inn", (c["door_x"], 2.52, pz + 0.09), 1.95, 0.4, TEAL_DEEP, "ffe6a6", GOLD, deep=0.05, size=0.33)
    # The coach on its board, hung from the beam.
    sx, sy = -0.58, 2.12
    for dx in (-0.24, 0.24):
        h.rod((sx + dx, 2.3, pz), (sx + dx, 2.4, pz), 0.012, IRON, "metal", sides=4)
    h.span((sx - 0.32, sx + 0.32), (sy - 0.21, sy + 0.21), (pz - 0.03, pz + 0.03), GOLD, bevel=0.016)
    for z0, z1 in ((pz + 0.028, pz + 0.036), (pz - 0.036, pz - 0.028)):
        h.span((sx - 0.295, sx + 0.295), (sy - 0.185, sy + 0.185), (z0, z1), "fbf0d2", "plaster")
    coach(h, sx - 0.036, sy - 0.036, pz + 0.036, 0.69)
    # ---- signs of life: a bench and trunks waiting for the coach, a barrel, a mat, a quilt over the rail
    bz = front + 0.33
    for k in range(3):
        h.span((-2.36, -1.3), (0.52, 0.555), (bz - 0.17 + 0.12 * k, bz - 0.06 + 0.12 * k), shade(WOOD, 1.0 + 0.06 * k), "grain")
    for k in range(2):
        h.span((-2.36, -1.3), (0.7 + 0.15 * k, 0.82 + 0.15 * k), (bz - 0.225, bz - 0.2), shade(WOOD, 1.05), "grain")
    for ax in (-2.3, -1.36):
        for z in (bz - 0.19, bz + 0.15):
            h.rod((ax, deck, z), (ax, 0.98 if z < bz else 0.53, z - (0.03 if z < bz else 0)), 0.025, WOOD_DARK, "grain", square=True)
    h.span((-2.26, -1.94), (0.555, 0.84), (bz - 0.16, bz - 0.05), MAPLE, "plaster", bevel=0.04)
    for (tx_, u, w, tall, d, code) in ((-0.72, deck, 0.56, 0.34, 0.34, "8a4f36"), (-0.7, deck + 0.34, 0.44, 0.24, 0.28, TEAL_DEEP)):
        h.span((tx_ - w / 2, tx_ + w / 2), (u, u + tall), (front + 0.14, front + 0.14 + d), code, "grain", bevel=0.018, drop="b")
        for dx in (-w * 0.3, w * 0.3):
            h.span((tx_ + dx - 0.025, tx_ + dx + 0.025), (u, u + tall + 0.006), (front + 0.135, front + 0.146 + d), "c89a5c", "grain", drop="b")
        h.span((tx_ - 0.03, tx_ + 0.03), (u + tall * 0.55, u + tall * 0.8), (front + 0.14 + d, front + 0.158 + d), BRASS, "metal", drop="n")
    bx, z = 2.12, front + 0.42
    h.lathe((bx, deck, z), [(0.2, 0), (0.25, 0.2), (0.25, 0.42), (0.2, 0.62), (0.18, 0.62), (0.18, 0.59)], "a87a4c", "batten", sides=10, soft=35)
    for u, r in ((0.06, 0.226), (0.2, 0.258), (0.4, 0.258), (0.53, 0.232)):
        h.lathe((bx, deck + u, z), [(r, 0), (r, 0.035)], IRON, "metal", sides=10)
    pot(h, bx, z, deck + 0.6, 0.62, "6f94ad", "autumn", cards=4)
    mx = c["door_x"]
    h.span((mx - 0.42, mx + 0.42), (deck - 0.02, deck), (front + 0.12, front + 0.6), "a5533c", "plaster", drop="b", bevel=0.006)
    h.words("Welcome", (mx, deck, front + 0.36), 0.2, "fff0cc", 0.74, facing="up")
    h.span((x1 + 0.2, x1 + 0.46), (deck, deck + 0.03), (front + 0.34, front + 0.46), IRON, "metal", drop="b")       # the boot scraper
    h.span((x1 + 0.22, x1 + 0.44), (deck + 0.12, deck + 0.15), (front + 0.395, front + 0.405), IRON, "metal")
    for dx in (0.22, 0.44):
        h.rod((x1 + dx, deck + 0.03, front + 0.4), (x1 + dx, deck + 0.17, front + 0.4), 0.014, IRON, "metal", sides=4)
    qx = -1.83
    for k, code in enumerate(["b23a26", "f3d27a", "3f7f8a", "f6ecd4", "d9803c", "3f7f8a", "f3d27a", "b23a26"]):
        a = qx - 0.4 + 0.1 * k
        h.span((a, a + 0.1), (up0 + 0.22, up0 + 0.81), (pz + 0.052, pz + 0.066), code, "plaster", drop="new" if 0 < k < 7 else "n")
        h.span((a, a + 0.1), (up0 + 0.79, up0 + 0.81), (pz - 0.06, pz + 0.054), code, "plaster", drop="ewb")
    for k in range(4):
        for j in range(2):
            with h.moved(qx - 0.3 + 0.2 * k, up0 + 0.37 + 0.28 * j, pz + 0.066):
                h.plate([(-0.07, 0), (0, -0.09), (0.07, 0), (0, 0.09)], 0.0, 0.004, ["fff0cc", MAPLE][(k + j) % 2], "plaster")
    for px in (0.7, 1.9):
        h.flower_box(px, up0 + 0.74, 0.86, TEAL_DEEP, "geranium" if px > 1 else "autumn", out=pz - 0.07)
    # ---- the back door, pipes
    with h._placed(0.05, back, "north"):
        for (a, b) in ((-0.58, -0.46), (0.46, 0.58)):
            h.span((a, b), (0.0, 2.1), (0, 0.13), LIMESTONE, "plaster", bevel=0.012, drop="nb")
        h.span((-0.62, 0.62), (2.0, 2.2), (0, 0.14), LIMESTONE, "plaster", bevel=0.012, drop="n")
        h.span((-0.46, 0.46), (0.0, 2.0), (0, 0.092), TEAL_DEEP, "batten", drop="nb", along=at(0, 1, 0))
        for u in (0.3, 1.62):
            h.span((-0.46, 0.46), (u, u + 0.12), (0.09, 0.112), TEAL, drop="new")
        h.lathe((-0.36, 1.0, 0.092), [(0.03, 0), (0.03, 0.05), (0.0, 0.07)], BRASS, "metal", sides=6, axis="south")
        h.span((-0.6, 0.6), (0.0, 0.08), (0.04, 0.24), LIMESTONE, "plaster", bevel=0.012, drop="nb")
    pipe(h, hx - 0.28, back - 0.1, (0.0, 5.05), facing="north", back=0.1)
    # ---- what grows: red creeper up the west pier and along the gallery, flowers along the foot
    px = posts[0]
    stem = [(px + 0.075 * math.sin(k * 1.3), 0.05 + 0.27 * k, pz + 0.112) for k in range(9)]
    for a, b in zip(stem, stem[1:]):
        h.rod(a, b, 0.016, WOOD_DARK, "grain", sides=4)
    h.vine([(px, 0.05, pz + 0.06), (px + 0.02, 1.2, pz + 0.07), (px, 2.2, pz + 0.07), (px + 0.3, 2.5, pz + 0.08), (-1.5, 2.48, pz + 0.08), (-0.75, 2.52, pz + 0.08)], ("autumn", "autumn", "ivy", "autumn"), (0.42, 0.26), spread=0.07, out=0.01, gap=0.095, lift=0.03)
    side = hx + 0.14
    for way in (-1, 1):
        for (z0, z1) in ((back, ridge_z - 0.6), (ridge_z + 0.6, front)):
            h.tufts((z0, z1), way * side, along="z", way=way, kinds=("tuft", "hosta", "lavender", "autumn"), gap=0.22, size=(0.16, 0.28))
        for (z, kind, r) in ((0.35, "hydrangea", 0.2), (-1.5, "bush", 0.19), (0.72, "daisy", 0.16)):
            h.bush((way * (hx + 0.13), -0.02, z), r, kind, cards=4, half="w" if way > 0 else "e")
    h.tufts((-hx, -0.6), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.22))
    h.tufts((0.7, hx), back - 0.1, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.22))
    door_leaf(h, c, TEAL, shade(TEAL, 1.13), glass=(1.02, 0.0), kind="cafe")
    return h


# ---------------------------------------------------------------- Mapledale House (medical)
def hip_roof(h: House, x: tuple, z: tuple, line: list, code: str, thick: float = 0.12, under: str = "e9e0cc") -> None:
    """A hipped roof: `line` [(how far in, up)...] from the eave up, the same on all four sides; its top is left open."""
    top, tall = BANDS["shingle"]
    row = tall / TEXEL
    lens = [0.0]
    for (d0, u0), (d1, u1) in zip(line, line[1:]):
        lens.append(lens[-1] + math.hypot(d1 - d0, u1 - u0))

    def spot(s: float) -> tuple:
        for i in range(len(line) - 1):
            if s <= lens[i + 1] + 1e-6:
                t = (s - lens[i]) / (lens[i + 1] - lens[i])
                return tuple(line[i][j] + (line[i + 1][j] - line[i][j]) * t for j in (0, 1))
        return line[-1]
    marks = sorted({round(s, 5) for s in lens} | {round(k * row, 5) for k in range(1, int(lens[-1] / row) + 1) if lens[-1] - k * row > 0.02})
    corners = lambda d, u: [(x[0] + d, u, z[1] - d), (x[1] - d, u, z[1] - d), (x[1] - d, u, z[0] + d), (x[0] + d, u, z[0] + d)]  # noqa: E731
    for s0, s1 in zip(marks, marks[1:]):
        (d0, u0), (d1, u1) = spot(s0), spot(s1)
        r = math.floor((s0 + s1) / 2 / row)
        low, high = corners(d0, u0 + thick), corners(d1, u1 + thick)
        for k in range(4):
            j = (k + 1) % 4
            bm = bmesh.new()
            q = [bm.verts.new(at(*p)) for p in (low[k], low[j], high[j], high[k])]
            bm.faces.new(q)
            axis = 0 if k % 2 == 0 else 1
            sign = (1, 1, -1, -1)[k]
            slide = h.rng.random()

            def lay(_f, loop, q=q, s0=s0, s1=s1, r=r, axis=axis, sign=sign, slide=slide) -> tuple:
                s = s0 if loop.vert in q[:2] else s1
                t = 1.0 - min(max((s - r * row) / row, 0.0), 1.0)
                return (loop.vert.co[axis] * sign * TEXEL / SIZE + slide, 1.0 - (top + t * tall) / SIZE)
            h.add(bm, code, "shingle", uv=lay, soft=20.0)
    low, high = corners(0.0, line[0][1]), corners(0.0, line[0][1] + thick)
    bm = bmesh.new()
    a, b = [bm.verts.new(at(*p)) for p in low], [bm.verts.new(at(*p)) for p in high]
    for k in range(4):
        bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    h.add(bm, shade(code, 0.78), "grain", soft=10.0)
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(at(*p)) for p in reversed(low)])
    h.add(bm, under, "trim")
    for k in range(4):                                                      # hip tiles
        for (s0, s1) in zip(lens, lens[1:]):
            (d0, u0), (d1, u1) = spot(s0), spot(s1)
            p, q = corners(d0, u0 + thick + 0.01)[k], corners(d1, u1 + thick + 0.01)[k]
            h.rod(p, q, 0.035, shade(code, 0.88), "grain", square=True, wide=0.07)


def column(h: House, x: float, z: float, y: tuple, r: float) -> None:
    """A round column on a square foot, a little fuller in its middle, scrolls at its head."""
    h.span((x - r * 1.4, x + r * 1.4), (y[0], y[0] + 0.12), (z - r * 1.4, z + r * 1.4), LIMESTONE, "plaster", bevel=0.014, drop="b")
    tall = y[1] - y[0] - 0.3
    h.lathe((x, y[0] + 0.12, z), [(r * 1.28, 0), (r * 1.32, 0.05), (r * 1.06, 0.1), (r, 0.17), (r * 1.01, tall * 0.4), (r * 0.84, tall - 0.06), (r * 0.98, tall - 0.03), (r * 0.98, tall)], "fdf8ec", "trim", sides=12, soft=50.0)
    h.span((x - r * 1.05, x + r * 1.05), (y[1] - 0.18, y[1] - 0.09), (z - r * 0.95, z + r * 0.95), "fdf8ec", "plaster", drop="tb")
    for way in (-1, 1):
        h.lathe((x + way * r * 1.12, y[1] - 0.15, z - r * 0.98), [(0.075, 0), (0.075, r * 1.96)], "fdf8ec", "plaster", sides=8, axis="south", soft=60)
    h.span((x - r * 1.35, x + r * 1.35), (y[1] - 0.09, y[1]), (z - r * 1.25, z + r * 1.25), "fdf8ec", "plaster", bevel=0.012, drop="t")


def medical() -> House:
    """Mapledale House: a white mansion behind four tall columns, a heart and a leaf in its gable, a fanlight over the teal
    door, black shutters, a railed roof with a little lit cupola under a copper dome."""
    c = contract("medical")
    h = House(c["body"], seed=17)
    hx, back, front, door_wall = 2.42, -2.78, 1.5, c["wall"]
    x0, x1 = c["x0"], c["x1"]
    base, belt, eave = 0.46, 2.62, 4.4
    white, black = "fcf6e8", "3a3f48"
    vest, vest_top = 0.9, 2.92
    windows = [("south", way * 1.68, 0.56, u, v, k) for way, k in ((-1, "plant"), (1, "lamp")) for u, v in ((1.05, 2.1), (2.92, 3.62))]
    windows += [("south", 0.0, 0.62, 3.0, 3.62, "books")]
    for facing in ("east", "west"):
        for z, k, k2 in ((-1.75, "cafe", "cat"), (0.3, "books", "lamp")):
            windows += [(facing, z, 0.74, 1.05, 2.1, k), (facing, z, 0.7, 3.05, 3.9, k2)]
    windows += [("north", -1.5, 0.62, 1.05, 2.1, "cafe"), ("north", 1.5, 0.62, 1.05, 2.1, "books"), ("north", -1.5, 0.56, 3.05, 3.9, "lamp"), ("north", 0.0, 0.56, 3.05, 3.9, "plant"), ("north", 1.5, 0.56, 3.05, 3.9, "lamp")]

    def cut(facing: str) -> list:
        return [(a - w / 2, a + w / 2, u, v) for f, a, w, u, v, _k in windows if f == facing]
    # ---- the walls: white plaster on a limestone foot, long and short stones up the corners
    wall(h, (-hx, hx), (base, eave), (front, 0), white, "plaster", cut("south"))
    wall(h, (-hx, hx), (base, eave), (back, 0), white, "plaster", cut("north"), facing="north")
    wall(h, (hx, 0), (base, eave), (back, front), white, "plaster", cut("east"), facing="east")
    wall(h, (-hx, 0), (base, eave), (back, front), white, "plaster", cut("west"), facing="west")
    o = 0.06
    wall(h, (-hx - o, hx + o), (0.0, base), (front + o, 0), STONE, "block")
    wall(h, (-hx - o, hx + o), (0.0, base), (back - o, 0), STONE, "block", facing="north")
    for way, facing in ((1, "east"), (-1, "west")):
        wall(h, (way * (hx + o), 0), (0.0, base), (back - o, front + o), STONE, "block", facing=facing)
    course(h, (-hx, hx), (back, front), (base - 0.03, base + 0.06), o + 0.02, LIMESTONE)
    course(h, (-hx, hx), (back, front), (belt - 0.05, belt + 0.08), 0.045, LIMESTONE)
    for sx in (-1, 1):
        for cz, sz in ((front, 1), (back, -1)):
            for k in range(12):
                u = base + 0.09 + k * 0.32
                if belt - 0.3 < u < belt + 0.02:
                    continue
                long = 0.32 if k % 2 else 0.19
                quoin(h, sx * hx, cz, sx, sz, (u, u + 0.29), (long, 0.51 - long), 0.028, shade(LIMESTONE, 1.06 - 0.04 * (k % 2)))
    course(h, (-hx, hx), (back, front), (eave - 0.28, eave - 0.18), 0.06, LIMESTONE)
    for a, sides in ((back, "n"),):
        n = 18
        for k in range(n):
            px = -hx + 0.12 + k * (2 * hx - 0.24) / (n - 1)
            h.span((px - 0.045, px + 0.045), (eave - 0.12, eave + 0.02), (a - 0.17, a), "fdf8ec", "plaster", drop="st")
    for way in (-1, 1):
        for k in range(16):
            z = back + 0.1 + k * (front - back - 0.2) / 15
            h.span(tuple(sorted((way * hx, way * (hx + 0.17)))), (eave - 0.12, eave + 0.02), (z - 0.045, z + 0.045), "fdf8ec", "plaster", drop=("w" if way > 0 else "e") + "t")
    # ---- windows with black shutters
    for f, a, w, u, v, kind in windows:
        place = {"south": front, "north": back, "east": hx, "west": -hx}[f]
        plain = f == "north"
        h.window(a, place, w, (u, v), kind, facing=f, frame="fdf8ec", shutters="" if plain or (f == "south" and a == 0) else black, head="flat" if u > belt or plain else "cap", casing=0.07, bars=(1, 1))
    # ---- the roof: hipped, slate, a railed deck on top with the cupola
    line = [(0.0, eave), (0.42, eave + 0.2), (1.72, 5.62)]
    rx, rz = (-hx - 0.22, hx + 0.22), (back - 0.14, front + 0.2)
    hip_roof(h, rx, rz, line, SLATE)
    d = line[-1][0]
    dx0, dx1, dz0, dz1 = rx[0] + d, rx[1] - d, rz[0] + d, rz[1] - d
    h.span((dx0 - 0.05, dx1 + 0.05), (5.62, 5.82), (dz0 - 0.05, dz1 + 0.05), "fdf8ec", "trim", bevel=0.016, drop="b")
    ry = 5.82
    for px in (dx0, 0.0, dx1):
        for z in (dz0, dz1):
            h.span((px - 0.05, px + 0.05), (ry, ry + 0.42), (z - 0.05, z + 0.05), "fdf8ec", "trim", bevel=0.01, drop="b")
            h.ball((px, ry + 0.46, z), 0.055, "fdf8ec", "plaster", sides=6)
    for z in (dz0, dz1):
        for (u, v) in ((0.3, 0.35), (0.04, 0.08)):
            h.span((dx0 + 0.05, dx1 - 0.05), (ry + u, ry + v), (z - 0.03, z + 0.03), "fdf8ec", "trim", drop="ew")
        for k in range(12):
            px = dx0 + 0.1 + k * (dx1 - dx0 - 0.2) / 11
            h.span((px - 0.016, px + 0.016), (ry + 0.08, ry + 0.3), (z - 0.016, z + 0.016), "fdf8ec", "trim", drop="tb")
    for px in (dx0, dx1):
        for (u, v) in ((0.3, 0.35), (0.04, 0.08)):
            h.span((px - 0.03, px + 0.03), (ry + u, ry + v), (dz0 + 0.05, dz1 - 0.05), "fdf8ec", "trim", drop="ns")
        for k in range(5):
            z = dz0 + 0.12 + k * (dz1 - dz0 - 0.24) / 4
            h.span((px - 0.016, px + 0.016), (ry + 0.08, ry + 0.3), (z - 0.016, z + 0.016), "fdf8ec", "trim", drop="tb")
    cz = (dz0 + dz1) / 2
    grow = 1 / math.cos(math.pi / 8)
    ap = 0.36
    h.lathe((0, ry, cz), [((ap + 0.06) * grow, 0), ((ap + 0.06) * grow, 0.2), (ap * grow, 0.24)], "fdf8ec", "plaster", sides=8, soft=20)
    side = 2 * ap * math.tan(math.pi / 8)
    for k in range(8):
        with h.turned(45.0 * k, 0.0, cz):
            with h._placed(0.0, cz + ap, "south"):
                h._pane((-side / 2 + 0.03, side / 2 - 0.03), (ry + 0.24, ry + 0.74), -0.02, "hall")
                h.span((-side / 2 - 0.012, -side / 2 + 0.035), (ry + 0.22, ry + 0.8), (-0.03, 0.014), "fdf8ec", "trim", drop="ntb")
                h.span((side / 2 - 0.035, side / 2 + 0.012), (ry + 0.22, ry + 0.8), (-0.03, 0.012), "fdf8ec", "trim", drop="ntb")
                h.span((-side / 2, side / 2), (ry + 0.5, ry + 0.53), (-0.02, 0.0), "fdf8ec", "trim", drop="new")
    h.lathe((0, ry + 0.72, cz), [((ap + 0.01) * grow, 0), ((ap + 0.07) * grow, 0.04), ((ap + 0.07) * grow, 0.1), ((ap + 0.02) * grow, 0.12)], "fdf8ec", "plaster", sides=8, soft=20)
    h.lathe((0, ry + 0.82, cz), [((ap + 0.03) * grow, 0), (0.37, 0.1), (0.28, 0.24), (0.14, 0.34), (0.05, 0.38), (0.04, 0.46)], COPPER, "metal", sides=8, soft=60)
    top = ry + 1.26
    h.rod((0, top, cz), (0, top + 0.28, cz), 0.012, GOLD, "metal", sides=5)
    h.plate([(-0.2, top + 0.17), (-0.1, top + 0.25), (0.06, top + 0.27), (0.22, top + 0.19), (0.08, top + 0.12), (-0.08, top + 0.11)], cz - 0.01, cz + 0.012, GOLD, "metal", back=True)
    for way in (-1, 1):                                                     # two brick chimneys on the hips
        px, pz_ = way * 1.72, -1.5
        h.span((px - 0.22, px + 0.22), (4.75, 6.45), (pz_ - 0.3, pz_ + 0.3), "f0c4b8", "brick", drop="tb", origin=0.0)
        h.span((px - 0.26, px + 0.26), (6.3, 6.38), (pz_ - 0.34, pz_ + 0.34), ARCH, "plaster", bevel=0.012)
        h.span((px - 0.29, px + 0.29), (6.43, 6.53), (pz_ - 0.37, pz_ + 0.37), LIMESTONE, "plaster", bevel=0.014)
        for dz in (-0.13, 0.13):
            h.lathe((px, 6.53, pz_ + dz), [(0.08, 0), (0.066, 0.17), (0.09, 0.19), (0.09, 0.24), (0.055, 0.24)], "c06a48", "plaster", sides=8, soft=35)
    # ---- the portico: four columns, a beam with the house's board, a gable with the heart
    deck, col, beam = 0.12, 2.62, 3.9
    for way in (-1, 1):
        h.span(tuple(sorted((way * (vest - 0.02), way * (hx + 0.05)))), (0.0, deck), (front + o, 2.93), "ddceb0", "block", bevel=0.014, drop="bn" + ("w" if way > 0 else "e"))
        for px in (1.2, 2.2):
            column(h, way * px, col, (deck, beam), 0.165)
    wide = 2.42
    h.span((-wide, wide), (beam, beam + 0.3), (front, col + 0.21), "fdf8ec", "trim", bevel=0.014, drop="nt")
    h.span((-wide - 0.05, wide + 0.05), (beam + 0.3, beam + 0.37), (front, col + 0.26), LIMESTONE, "plaster", bevel=0.014, drop="nt")
    for k in range(23):
        px = -wide + 0.06 + k * (2 * wide - 0.12) / 22
        h.span((px - 0.04, px + 0.04), (beam + 0.37, beam + 0.46), (col, col + 0.27), "fdf8ec", "plaster", drop="ntb")
    h.span((-wide - 0.16, wide + 0.16), (beam + 0.46, beam + 0.54), (front, col + 0.34), "fdf8ec", "trim", bevel=0.016, drop="nt")
    gy, apex, gz = beam + 0.54, 5.62, col + 0.13
    h.plate([(-wide - 0.1, gy - 0.02), (wide + 0.1, gy - 0.02), (0.0, apex - 0.02)], gz - 0.1, gz, white, "plaster")
    gable = [(0.0, apex), (wide + 0.22, gy - 0.01)]
    for way in (-1, 1):
        h.slope((0.0, col + 0.32), [(way * a, u) for a, u in gable], SLATE, "shingle", 0.09, along="z", lip=False, under="efe6d2", steps=1)
    h.fascia(gable, 0.11, col + 0.24, col + 0.35, "fdf8ec", low=0.06)
    h.fascia([(0.0, apex - 0.11), (wide - 0.1, gy + 0.02)], 0.03, gz, gz + 0.09, LIMESTONE, low=0.03)
    h.ridge((0.0, col + 0.34), 0.0, apex + 0.13, shade(SLATE, 0.9), along="z", wide=0.13, drop=0.075)
    # The round sign: a heart with a leaf, for the medical centre.
    sy = gy + 0.42
    h.lathe((0, sy, gz), [(0.4, 0), (0.4, 0.045), (0.36, 0.06)], GOLD, "metal", sides=20, axis="south", soft=35)
    h.lathe((0, sy, gz + 0.055), [(0.35, 0), (0.35, 0.012)], "fff8e4", "plaster", sides=20, axis="south")
    heart = [(0.0, -0.21)] + [(0.0165 * 16 * math.sin(t) ** 3 * 0.86, 0.0165 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * 0.86) for t in (2 * math.pi * k / 22 for k in range(21, 0, -1)) if abs(t - math.pi) > 0.1]
    lows = [q for q in heart[1:] if q[0] < 0], [q for q in heart[1:] if q[0] >= 0]
    outline = [(0.0, -0.225)] + sorted(lows[1], key=lambda q: math.atan2(q[0], -q[1])) + sorted(lows[0], key=lambda q: -math.atan2(-q[0], -q[1]))
    h.plate([(a, sy + u - 0.015) for a, u in outline], gz + 0.06, gz + 0.095, "cf3f38", "plain")
    h.plate([(0.02, sy + 0.1), (0.05, sy + 0.2), (0.15, sy + 0.27), (0.27, sy + 0.27), (0.24, sy + 0.16), (0.14, sy + 0.09)], gz + 0.095, gz + 0.115, "4f9a58", "plain")
    h.rod((0.0, sy + 0.05, gz + 0.112), (0.2, sy + 0.23, gz + 0.12), 0.009, "2f6e42", "plain", sides=3)
    h.sign("Medical Center", (0.0, beam + 0.15, col + 0.21), 3.0, 0.37, TEAL_DEEP, "fff0c4", GOLD, deep=0.045, size=0.31)
    # ---- the entrance: a white storm porch between the middle columns, a fanlight, a railed top
    relief = 0.036
    wall(h, (-vest, vest), (0.0, vest_top), (door_wall, 0), white, "plaster", [(x0 - 0.05, x1 + 0.05, 0.0, 2.68)])
    for way, facing in ((1, "east"), (-1, "west")):
        wall(h, (way * vest, 0), (0.0, vest_top), (front, door_wall), white, "plaster", [(2.0, 2.44, 1.2, 2.15)], facing=facing)
        h.window(2.22, way * vest, 0.44, (1.2, 2.15), "plant", facing=facing, frame="fdf8ec", casing=0.06, bars=(1, 1))
        wall(h, (way * (vest + 0.03), 0), (0.0, base), (front, door_wall), STONE, "block", facing=facing)
        h.span(tuple(sorted((way * vest, way * (vest + 0.045)))), (base - 0.03, base + 0.05), (front, door_wall - 0.02), LIMESTONE, "plaster", bevel=0.01, drop="ns" + ("w" if way > 0 else "e"))
        for u, v, g in ((vest_top - 0.12, vest_top - 0.02, 0.04), (vest_top - 0.02, vest_top + 0.06, 0.08)):
            h.span(tuple(sorted((way * (vest - 0.05), way * (vest + g)))), (u, v), (front, door_wall - 0.02), "fdf8ec", "trim", bevel=0.012, drop="ns" + ("w" if way > 0 else "e"))
        h.span(tuple(sorted((way * (vest - 0.16), way * vest))), (0.0, vest_top - 0.12), (door_wall - 0.02, door_wall + relief), "fdf8ec", "trim", bevel=0.01, drop="ntb")
        h.span(tuple(sorted((way * (vest - 0.175), way * (vest + 0.0)))), (0.0, 0.3), (door_wall, door_wall + 0.043), "fdf8ec", "trim", bevel=0.01, drop="nb")
        h.span(tuple(sorted((way * c["half"], way * (c["half"] + 0.13)))), (0.0, 2.12), (door_wall - 0.15, door_wall + 0.03), LIMESTONE, "plaster", bevel=0.012, drop="ntb")
    h.span((-vest - 0.04, vest + 0.04), (vest_top - 0.12, vest_top - 0.02), (door_wall - 0.02, door_wall + relief), "fdf8ec", "trim", bevel=0.01, drop="n")
    h.span((-vest - 0.08, vest + 0.08), (vest_top - 0.02, vest_top + 0.06), (door_wall - 0.02, door_wall + 0.044), "fdf8ec", "trim", bevel=0.01, drop="n")
    h.span((-vest, vest), (vest_top, vest_top + 0.05), (front, door_wall - 0.02), "b9ae9c", "plaster", drop="nsewb")
    h.span((x0 - 0.13, x1 + 0.13), (2.09, 2.16), (door_wall - 0.15, door_wall + 0.036), "fdf8ec", "trim", bevel=0.01, drop="n")
    with h._placed(0.0, door_wall, "south"):
        h._pane((-0.5, 0.5), (2.16, 2.17), -0.05, "hall", arch=True)
        h.arch((0, 2.16), 0.5, 0.74, -0.08, 0.034, LIMESTONE, "plaster", sides=11)
        h.arch((0, 2.16), 0.14, 0.17, -0.05, -0.01, "fdf8ec", "trim", sides=6)
        for a in (30, 60, 90, 120, 150):
            q = math.radians(a)
            h.rod((0.16 * math.cos(q), 2.16 + 0.16 * math.sin(q), -0.035), (0.51 * math.cos(q), 2.16 + 0.51 * math.sin(q), -0.035), 0.012, "fdf8ec", "trim", square=True)
        h.plate([(-0.055, 2.65), (0.055, 2.65), (0.085, 2.88), (-0.085, 2.88)], 0, 0.042, LIMESTONE, "plaster", bevel=0.008)
    h.hall(c["door_x"], c["half"], c["wall"], c["hall"], 2.14, DOOR_SET)
    for (a, b) in (((-vest + 0.06, door_wall - 0.05), (vest - 0.06, door_wall - 0.05)), ((-vest + 0.06, front + 0.05), (-vest + 0.06, door_wall - 0.05)), ((vest - 0.06, front + 0.05), (vest - 0.06, door_wall - 0.05))):
        for u in (0.08, 0.42):
            h.rod((a[0], vest_top + 0.06 + u, a[1]), (b[0], vest_top + 0.06 + u, b[1]), 0.016, IRON, "metal", sides=4)
        n = 9
        for k in range(n + 1):
            t = k / n
            q = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            h.rod((q[0], vest_top + 0.06, q[1]), (q[0], vest_top + 0.5, q[1]), 0.01 if 0 < k < n else 0.02, IRON, "metal", sides=3 if 0 < k < n else 5)
    for way in (-1, 1):
        lantern(h, way * 1.2, 1.85, col + 0.155, 1.0)
        lamplight(h, way * 1.2, 1.83, col + 0.373, 0.42)
        pool(h, way * 1.62, deck + 0.006, 2.35, (0.7, 0.55), "4a2408")
    # ---- the back door, pipes
    with h._placed(0.0, back, "north"):
        for (a, b) in ((-0.58, -0.46), (0.46, 0.58)):
            h.span((a, b), (0.0, 2.1), (0, 0.13), LIMESTONE, "plaster", bevel=0.012, drop="nb")
        h.span((-0.66, 0.66), (2.0, 2.18), (0, 0.15), LIMESTONE, "plaster", bevel=0.012, drop="n")
        h.span((-0.46, 0.46), (0.0, 2.0), (0, 0.095), TEAL_DEEP, "trim", drop="nb", along=at(0, 1, 0))
        for (u, v) in ((0.2, 0.9), (1.05, 1.85)):
            h.span((-0.34, 0.34), (u, v), (0.095, 0.11), TEAL, bevel=0.012, drop="n")
        h.lathe((-0.38, 1.0, 0.095), [(0.03, 0), (0.03, 0.05), (0.0, 0.07)], BRASS, "metal", sides=6, axis="south")
    pipe(h, hx - 0.42, back - 0.09, (0.0, eave - 0.12), code="8d949c", facing="north", back=0.09)
    pipe(h, -hx + 0.42, back - 0.09, (0.0, eave - 0.12), code="8d949c", facing="north", back=0.09)
    # ---- what grows: blue hydrangeas and round box bushes down the sides, roses up the corner
    for way in (-1, 1):
        for k, (z, kind, r) in enumerate(((-2.4, "bush2", 0.2), (-1.7, "hydrangea", 0.22), (-1.05, "bush", 0.19), (-0.3, "hydrangea", 0.23), (0.35, "rose", 0.2), (1.1, "hydrangea", 0.22))):
            h.bush((way * (hx + 0.13), -0.03, z), r, kind, cards=5, half="w" if way > 0 else "e")
        h.tufts((back, front), way * (hx + 0.17), along="z", way=way, kinds=("tuft", "hosta", "lavender"), gap=0.26, size=(0.16, 0.26))
    h.tufts((-hx, -0.7), back - 0.12, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.22))
    h.tufts((0.7, hx), back - 0.12, along="x", way=-1, kinds=("tuft", "hosta"), gap=0.28, size=(0.14, 0.22))
    h.vine([(-hx, 0.4, 1.3), (-hx, 1.4, 1.26), (-hx, 2.4, 1.2), (-hx, 3.0, 0.9), (-hx, 3.0, 0.1)], ("rose", "rose", "bush2", "ivy"), (0.46, 0.26), facing=-90, spread=0.12, out=0.03, gap=0.14, lift=0.02)
    door_leaf(h, c, TEAL, shade(TEAL, 1.13), glass=(1.06, 0.0), kind="cafe", bars=(2, 1))
    return h


def warm_panes(h: House) -> None:
    """Lamplight in the body's windows at night, strongest low down (Cinder Hollow's nights are violet: the panes' own light alone
    goes pale in them)."""
    corner, extra = 0, []
    for count, slot, owner in zip(h.faces, h.slots, h.owners):
        ring = range(corner, corner + count)
        corner += count
        if slot != GLOW or owner == DOOR:
            continue
        a, b, c_ = (h.points[i] for i in list(ring)[:3])
        if max((b - a).length, (c_ - b).length) < 0.12:                      # a lantern's glass
            continue
        extra.append([(h.points[i] + h.normals[i] * 0.006, h.normals[i], (h.uvs[i][1] * 2.0) % 1.0) for i in ring])
    low, high = colour("a65a12"), colour("4c2807")
    for ring in extra:
        for p, n, up in ring:
            h.points.append(p), h.normals.append(n), h.uvs.append((0.5, 0.5))
            h.colours.append(tuple(u + (v - u) * up for u, v in zip(low, high)))
        h.faces.append(len(ring)), h.slots.append(BEAM), h.owners.append(0), h.hidden.append(False), h.neons.append(None)


BUILDERS = {"shop": shop, "gym": gym, "home": inn, "medical": medical}


def settle(h: House, c: dict) -> list:
    """Pulls the leaves inside the footprint and up out of the ground; returns whatever else stands outside it."""
    half_x, half_z = c["footprint"][0] / 2, c["footprint"][2] / 2
    corner, stray = 0, set()
    for count, slot in zip(h.faces, h.slots):
        for p in h.points[corner:corner + count]:
            if slot == LEAVES_SLOT:
                p.x, p.y, p.z = min(max(p.x, -half_x), half_x), min(max(p.y, -half_z), half_z), max(p.z, -0.04)
            elif abs(p.x) > half_x + 0.001 or abs(p.y) > half_z + 0.001:
                stray.add((round(p.x, 2), round(p.z, 2), round(-p.y, 2)))
        corner += count
    return sorted(stray)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    p.add_argument("--blend-dir", default="", help="taken for build_all.sh's sake; nothing is written there")
    a = p.parse_args(argv)
    wrong = []
    for name, build in BUILDERS.items():
        if a.only and name not in a.only.split(","):
            continue
        fresh()
        c = contract(name)
        h = build()
        if name != "gym":                                                    # its own fire is warm enough
            warm_panes(h)
        stray = settle(h, c)
        if stray:
            wrong.append("%s stands outside its footprint at %s" % (name, stray[:8]))
        lo, hi = h.bounds()
        print("BUILDING-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        tallest = 11.2 if name == "gym" else c["footprint"][1]              # the gym's chimney may stand over it
        if hi[1] > tallest:
            wrong.append("%s is %.2f m tall, over %.2f" % (name, hi[1], tallest))
        folder = os.path.join(a.out, name)
        os.makedirs(folder, exist_ok=True)
        total = h.export(folder, "outside", (c["x0"], 0.0, c["wall"] - DOOR_SET), samples=8 if a.quick else 64, size=512 if a.quick else 1024, lights=True)
        if not BUDGET[0] <= total <= BUDGET[1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, BUDGET))
    if wrong:
        raise SystemExit("OVER BUDGET or footprint: " + "; ".join(wrong))


if __name__ == "__main__":
    main()
