"""Builds Starfall Summit's four enterable buildings out of house_kit's painted
parts, as assets/story/places/starfall-summit/<name>.glb with <name>-light.png and <name>-night.png: the Gap Shop (shop, a
log outfitter's post), the Star Dome (gym, an observatory on old stone), the Cloud Inn (home, a white mountain hotel with a
red roof) and the Ranger Post (medical, a stone and log rescue hut).

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/starfall-summit/blender/build_houses.py --out assets/story/places/starfall-summit \\
      [--only gap-shop,star-dome] [--quick]
then Godot's --import (each .glb.import names scripts/story/house_import.gd).

Each keeps its building's contract (HOUSES, from assets/story/buildings/<b>/building.json): the same footprint, the door
facing +z, a "Door" mesh of the same size whose origin is the hinge (the doorway's west side, on the inside face of the shut
door). The town in one line: round logs with pale chinking, blue-grey field stone, green metal roofs, magenta flowers.
"""

import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "story", "blender"))
import bpy  # noqa: E402, F401  first: as a package it brings bmesh
import bmesh  # noqa: E402
from build_hearth_houses import bracket, downpipe, lantern, lantern_on, seams  # noqa: E402
from house_kit import BEAM, DOOR, GLOW, LEAVES_SLOT, House, WHITE, at, fresh, pane_uv, shade  # noqa: E402
from house_paint import BANDS, SIZE, TEXEL  # noqa: E402

# Each building's contract: its footprint (x, z), the door's middle x, the door wall's z, half the doorway, the hall's depth.
HOUSES = {
    "gap-shop": {"body": "GapShop", "footprint": (6.5, 4.5), "door_x": 1.5, "wall": 1.687, "half": 0.53, "hall": 1.11},
    "star-dome": {"body": "StarDome", "footprint": (8.198, 7.949), "door_x": 0.0, "wall": 3.575, "half": 0.66, "hall": 1.37},
    "cloud-inn": {"body": "CloudInn", "footprint": (5.93, 4.46), "door_x": 0.7, "wall": 1.0, "half": 0.48, "hall": 1.01},
    "ranger-post": {"body": "RangerPost", "footprint": (5.4, 5.99), "door_x": 0.0, "wall": 2.95, "half": 0.538, "hall": 1.126},
}
DOOR_THICK = 0.07
DOOR_TALL = 2.08
BUDGET = (3000, 14000)
## What stands outside a footprint may do so below a kerb's and above a head's height, and by this grace between (the town's test).
KERB, HEAD, GRACE = 0.12, 1.7, 0.055

# The town's colours, as tints on the painted sheet: the stone band brings its own tan, so its tints are strong blues.
LOG = "b1814f"
LOG_DARK = "7c5636"
LOG_GREY = "a58a70"
LOG_END = "e6c791"
CHINK = "e3d8c0"
STONE = "b4c0d8"
STONE_DARK = "97a5c2"
CAP = "a6abb6"              # cut slate: sills, caps, steps
GREEN = "3f8069"            # the metal roofs
RED = "ad3b2b"
RED_DARK = "842a20"
CREAM = "f6ecd4"
RHODO = "c2408a"
INDIGO = "34428c"
INDIGO_DARK = "28306b"
SILVER = "bcc7d8"
BRASS = "e0a942"
GOLD = "ffd873"
IRON = "33363d"
STARLIGHT = "5a8cff"        # what the Star Dome's glass is tinted with: DayCycle lights it a cold star blue
AMBER = "ffae4a"
ROPE = "dcc58a"
UNDER = "9a7a58"


def contract(name: str) -> dict:
    c = dict(HOUSES[name])
    c["x0"], c["x1"] = c["door_x"] - c["half"], c["door_x"] + c["half"]
    return c


# ---------------------------------------------------------------- logs and stone
def _along(facing: str) -> int:
    """Which way a wall's own x runs (drawn facing south) against the place's x or south."""
    return 1 if facing in ("south", "west") else -1


def log_strip(h: House, a0: float, a1: float, up: float, code: str, half: float = 0.115, proud: float = 0.1) -> None:
    """The round face of one log lying in a wall (inside a placed frame), its flanks turned in to the chinking."""
    line = [(-half, 0.0), (-half * 0.68, proud * 0.74), (0.0, proud), (half * 0.68, proud * 0.74), (half, 0.0)]
    top, tall = BANDS["grain"]
    slide = h.rng.random()
    bm = bmesh.new()
    rows = [[bm.verts.new(at(a, up + u, d)) for a in (a0, a1)] for u, d in line]
    place = {v: (a, k / (len(line) - 1)) for k, row in enumerate(rows) for v, a in zip(row, (a0, a1))}
    for p, q in zip(rows, rows[1:]):
        bm.faces.new((p[0], p[1], q[1], q[0]))
    h.add(bm, code, uv=lambda _f, l: (place[l.vert][0] * TEXEL / SIZE + slide, 1.0 - (top + 1 + (1.0 - place[l.vert][1]) * (tall - 2)) / SIZE), soft=80.0)


def log_stub(h: House, a: float, way: int, up: float, code: str, long: float, half: float = 0.115) -> None:
    """A log's end sticking out past a corner (inside a placed frame), its sawn face pale."""
    r, n = half * 1.02, 6
    bm = bmesh.new()
    rings = [[bm.verts.new(at(x, up + r * math.sin(2 * math.pi * k / n + 0.3), -0.014 + r * math.cos(2 * math.pi * k / n + 0.3))) for k in range(n)] for x in (a - way * 0.12, a + way * long)]
    for k in range(n):
        bm.faces.new((rings[0][k], rings[0][(k + 1) % n], rings[1][(k + 1) % n], rings[1][k]))
    end = bm.faces.new(rings[1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.normal_update()
    side = [f for f in bm.faces if f is not end]
    if side[0].normal.dot(side[0].calc_center_median() - at(a, up, -0.014)) < 0 and abs(side[0].normal.x) < 0.5:
        bmesh.ops.reverse_faces(bm, faces=side)
    if end.normal.x * way < 0:
        end.normal_flip()
    cap = bmesh.new()
    cap.faces.new([cap.verts.new(v.co) for v in end.verts])
    bmesh.ops.delete(bm, geom=[end], context="FACES_ONLY")
    h.add(bm, code, "grain", along=at(1, 0, 0), soft=80.0)
    h.add(cap, shade(LOG_END, h.rng.uniform(0.9, 1.05)), "plaster")


def log_wall(h: House, run: tuple, low: float, rows: int, place: float, facing: str, holes: list = (), code: str = LOG, pitch: float = 0.26, stick: float = 0.17, top: float = 0.0, stubs: tuple = (-1, 1)) -> None:
    """A wall of round logs on pale chinking from `low` up; `run` and `holes` [(from, to, low, high)...] along it; the logs' ends
    cross the corners by `stick`, at the `stubs` ends. `top`: how high the chinking goes (the last log's top when 0)."""
    way = _along(facing)
    flat = facing in ("south", "north")
    high = top or low + rows * pitch
    h.wall(run if flat else (place, 0), (low, high), (place, 0) if flat else run, CHINK, "plaster", [(a, b, max(u, low), min(v, high)) for a, b, u, v in holes if v > low and u < high], facing=facing, reveal=0.0)
    with h._placed(0.0, place, facing):
        for k in range(rows):
            up = low + (k + 0.5) * pitch
            tone = shade(code, h.rng.uniform(0.86, 1.1))
            half = 0.115 + h.rng.uniform(-0.004, 0.004)
            cuts = sorted((a, b) for a, b, u, v in holes if u < up + 0.05 and v > up - 0.05)
            a = run[0]
            for b0, b1 in [*cuts, (run[1], run[1])]:
                if b0 - a > 0.04:
                    log_strip(h, *sorted((way * a, way * b0)), up, tone, half)
                a = max(a, b1)
            if stick:
                for end, out in ((run[0], -1), (run[1], 1)):
                    if out in stubs and not any(b0 - 0.01 <= end <= b1 + 0.01 for b0, b1 in cuts):
                        log_stub(h, way * end, way * out, up, tone, stick + h.rng.uniform(-0.03, 0.02), half)


def log_post(h: House, x: float, z: float, y: tuple, r: float = 0.08, code: str = LOG, stone: bool = True) -> None:
    """A peeled log standing as a post, a little thicker at its foot, on a flat stone."""
    if stone:
        h.span((x - r - 0.045, x + r + 0.045), (y[0], y[0] + 0.13), (z - r - 0.045, z + r + 0.045), CAP, "plaster", bevel=0.02, drop="b")
    tall = y[1] - y[0]
    h.lathe((x, y[0] + (0.12 if stone else 0.0), z), [(r * 1.12, 0.0), (r * 1.0, tall * 0.25), (r * 0.94, tall - (0.12 if stone else 0.0))], shade(code, h.rng.uniform(0.92, 1.05)), "grain", sides=8, soft=80)


def sawn_end(h: House, a: tuple, b: tuple, r: float, sides: int = 6) -> None:
    """The pale sawn face at `a` of a log that runs from there to `b`."""
    way = (at(*a) - at(*b)).normalized()
    side = way.orthogonal().normalized()
    top = way.cross(side)
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new(at(*a) + way * 0.004 + (side * math.cos(2 * math.pi * k / sides) + top * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    f.normal_update()
    if f.normal.dot(way) < 0:
        f.normal_flip()
    h.add(bm, shade(LOG_END, h.rng.uniform(0.88, 1.04)), "plaster")


def metal_ridge(h: House, run: tuple, out: float, up: float, code: str, along: str = "x", wide: float = 0.13, drop: float = 0.085) -> None:
    """A bent sheet of metal over a ridge, in lengths."""
    n = max(round((run[1] - run[0]) / 1.4), 1)
    for k in range(n):
        a0, a1 = run[0] + (run[1] - run[0]) * k / n, run[0] + (run[1] - run[0]) * (k + 1) / n
        bm = bmesh.new()
        lift = 0.006 * (k % 2)
        rings = [[bm.verts.new(at(a, up + u + lift, out + o) if along == "x" else at(out + o, up + u + lift, a)) for o, u in ((-wide, -drop - 0.03), (-wide, -drop), (0.0, 0.0), (wide, -drop), (wide, -drop - 0.03))] for a in (a0, a1)]
        for j in range(4):
            bm.faces.new((rings[0][j], rings[0][j + 1], rings[1][j + 1], rings[1][j]))
        for q in rings:
            bm.faces.new(q)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if max(bm.faces, key=lambda f: f.calc_center_median().z).normal.z < 0 and sum(f.normal.z for f in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        h.add(bm, code, "metal", soft=20.0)


def plain_window(h: House, a: float, place: float, wide: float, y: tuple, kind: str, facing: str = "south", frame: str = WHITE, casing: float = 0.08, shutters: str = "", deep: float = 0.07, sill: str = "") -> None:
    """A simpler window for the sides nobody walks up to: the painted room, a casing, crossed bars, a sill."""
    w, (y0, y1) = wide / 2, y
    with h._placed(a, place, facing):
        h._pane((-w, w), y, -deep, kind)
        for sx in (-1, 1):
            h.span(tuple(sorted((sx * (w - 0.025), sx * (w + casing)))), (y0, y1), (-deep, 0.045), frame, drop="ntb")
        h.span((-w - casing - 0.03, w + casing + 0.03), (y1 - 0.025, y1 + casing * 1.2), (-deep, 0.06), frame, drop="n")
        h.span((-w - casing - 0.04, w + casing + 0.04), (y0 - 0.085, y0 + 0.03), (-deep, 0.1), sill or frame, drop="n")
        h.span((-0.014, 0.014), y, (-deep, -deep + 0.025), frame, drop="ntb")
        h.span((-w, w), ((y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02), (-deep, -deep + 0.03), frame, drop="new")
        if shutters:
            sw = max(wide * 0.36, 0.2)
            for sx in (-1, 1):
                h.shutter(sx * (w + casing + 0.03 + sw / 2), (y0 - 0.02, y1 + 0.04), sw, shutters)


def planter(h: House, a: float, top: float, wide: float, z: float, code: str) -> None:
    """A box of rhododendron flowers hung on a rail, its back at z."""
    h.span((a - wide / 2, a + wide / 2), (top - 0.2, top), (z, z + 0.2), code, "trim", bevel=0.012, drop="n")
    n = max(round(wide / 0.2), 2)
    for k in range(n):
        x = a - wide / 2 + wide * (k + 0.5) / n
        h.leaf("pink", (x, top + 0.1 + 0.03 * (k % 2), z + 0.13 + 0.04 * (k % 2)), 0.36, 0.34, h.rng.uniform(-20, 20), lean=-12 + 10 * (k % 2), tint="fff2fb", roll=h.rng.uniform(-25, 25))
        h.ball((x + h.rng.uniform(-0.04, 0.04), top + 0.07 + 0.09 * (k % 2), z + 0.17 + 0.03 * (k % 2)), h.rng.uniform(0.055, 0.075), RHODO if k % 2 else "e58cc4", sides=5, squash=(1.1, 0.8, 1.0))
    for k in range(2):
        h.leaf("bush2", (a + (k - 0.5) * wide * 0.5, top + 0.05, z + 0.08), wide * 0.55, 0.26, 0, lean=20)


def beam(h: House, a: tuple, b: tuple, r: float = 0.08, code: str = LOG, ends: bool = True, sides: int = 7) -> None:
    """A round beam, its sawn ends pale."""
    h.rod(a, b, r, code, "grain", sides=sides)
    if ends:
        sawn_end(h, a, b, r * 0.88, sides)
        sawn_end(h, b, a, r * 0.88, sides)


def stone_block(h: House, x: tuple, y: tuple, z: tuple, code: str = STONE, drop: str = "b", bevel: float = 0.03) -> None:
    """A mass of field stone (a chimney, a pier)."""
    h.span(x, y, z, code, "stone", bevel=bevel, drop=drop, origin=y[0], ends="plaster")


def slate(h: House, x: tuple, y: tuple, z: tuple, code: str = CAP, bevel: float = 0.018, drop: str = "") -> None:
    h.span(x, y, z, code, "plaster", bevel=bevel, drop=drop)


def corner_stones(h: House, x: float, z: float, ways: tuple, y: tuple, code: str = CAP, step: float = 0.32) -> None:
    """Big rough stones up a corner, long and short in turn; `ways`: which way each wall runs away from it (east, south)."""
    n = max(round((y[1] - y[0]) / step), 1)
    for k in range(n):
        u0, u1 = y[0] + (y[1] - y[0]) * k / n, y[0] + (y[1] - y[0]) * (k + 1) / n
        a, b = (0.42, 0.26) if k % 2 else (0.26, 0.42)
        out = 0.05 + h.rng.uniform(-0.008, 0.008)
        h.span(tuple(sorted((x - ways[0] * out, x + ways[0] * a))), (u0 + 0.01, u1 - 0.01), tuple(sorted((z - ways[1] * out, z + ways[1] * b))),
               shade(code, h.rng.uniform(0.82, 1.02)), "plaster", bevel=0.026, drop=("e" if ways[0] > 0 else "w") + ("s" if ways[1] > 0 else "n"))


def pots(h: House, x: float, z: float, y: float, code: str = "c4704e") -> None:
    for dx, s in ((-0.13, 1.0), (0.14, 0.85)):
        h.lathe((x + dx, y, z), [(0.085 * s, 0), (0.075 * s, 0.2 * s), (0.1 * s, 0.22 * s), (0.1 * s, 0.27 * s), (0.06 * s, 0.27 * s), (0.055 * s, 0.1)], code, "plaster", sides=6, soft=35)


def star_outline(x: float, y: float, r: float, inner: float = 0.45, points: int = 5) -> list:
    return [(x + (r if k % 2 == 0 else r * inner) * math.sin(math.pi * k / points), y + (r if k % 2 == 0 else r * inner) * math.cos(math.pi * k / points)) for k in range(points * 2)]


def star(h: House, x: float, y: float, z: float, r: float, code: str, thick: float = 0.02, inner: float = 0.45, points: int = 5, bevel: float = 0.0, paint: str = "metal", **how) -> None:
    """A flat star facing south, a fan from its middle."""
    ring = star_outline(x, y, r, inner, points)
    bm = bmesh.new()
    mid = bm.verts.new(at(x, y, z + thick + bevel))
    near, far = [bm.verts.new(at(a, u, z + thick)) for a, u in ring], [bm.verts.new(at(a, u, z)) for a, u in ring]
    for k in range(len(ring)):
        j = (k + 1) % len(ring)
        bm.faces.new((mid, near[j], near[k]))
        bm.faces.new((near[k], near[j], far[j], far[k]))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(f.calc_center_median() - at(x, y, z)) < 0:
            f.normal_flip()
    h.add(bm, code, paint, soft=20.0, **how)


def mountain_flowers(h: House, x: float, z: float, y: float, r: float, half: str = "", cards: int = 5) -> None:
    """A clump of rhododendron, the town's flower."""
    h.bush((x, y, z), r, "pink", "ffeefa", cards=cards, half=half)


# ---------------------------------------------------------------- the door
def board_door(h: House, c: dict, code: str, frame: str, kind: str = "lamp", glass: tuple = (1.12, 1.84), arch: bool = False, straps: bool = True) -> None:
    """The door, from its hinge along +x: upright boards in a frame, a small window, iron straps, a brass handle."""
    w, t = 2 * c["half"], DOOR_THICK
    h.part = DOOR
    with h.moved(c["x0"], 0.0, c["wall"] - DOOR_THICK):
        h.span((0, w), (0, DOOR_TALL), (0, t), code, "trim", along=at(0, 1, 0))
        n = 5
        for k in range(n):
            a0, a1 = 0.1 + (w - 0.2) * k / n, 0.1 + (w - 0.2) * (k + 1) / n
            h.span((a0 + 0.006, a1 - 0.006), (0.18, glass[0] - 0.1), (t, t + 0.012), shade(code, h.rng.uniform(0.93, 1.06)), "grain", drop="n", along=at(0, 1, 0))
        for a, b in ((0.0, 0.1), (w - 0.1, w)):
            h.span((a, b), (0, DOOR_TALL), (t, t + 0.026), frame, "trim", bevel=0.007, drop="nb")
        for a, b in ((0.0, 0.18), (glass[0] - 0.1, glass[0]), (glass[1], DOOR_TALL)):
            h.span((0.1, w - 0.1), (a, b), (t, t + 0.026), frame, "trim", drop="new")
        with h.moved(w / 2, 0, t):
            h._pane((-w / 2 + 0.1, w / 2 - 0.1), glass, 0.004, kind)
            h.span((-0.014, 0.014), glass, (0.004, 0.02), frame, drop="ntb")
            m = (glass[0] + glass[1]) / 2
            h.span((-w / 2 + 0.1, w / 2 - 0.1), (m - 0.014, m + 0.014), (0.004, 0.018), frame, drop="new")
        if straps:
            for u in (0.42, glass[0] - 0.24):
                h.span((0.02, w * 0.62), (u - 0.028, u + 0.028), (t + 0.012, t + 0.034), IRON, "metal", drop="n")
        h.span((w - 0.085, w - 0.025), (0.88, 1.14), (t + 0.026, t + 0.034), BRASS, "metal", drop="n")
        h.lathe((w - 0.055, 1.0, t + 0.03), [(0.012, 0), (0.012, 0.02), (0.032, 0.03), (0.032, 0.044), (0.0, 0.054)], BRASS, "metal", sides=8, axis="south")
    h.part = 0


def door_frame(h: House, c: dict, out: float, code: str, top: float = 0.0, wide: float = 0.12) -> None:
    """Heavy jambs and a lintel round the doorway, from behind the door's face to `out` before the door wall."""
    z = (c["wall"] - 0.1, c["wall"] + out)
    top = top or DOOR_TALL
    for a, b in ((c["x0"] - wide, c["x0"]), (c["x1"], c["x1"] + wide)):
        h.span((a, b), (0.0, top), z, code, "grain", bevel=0.014, drop="nb", along=at(0, 1, 0))
    h.span((c["x0"] - wide - 0.07, c["x1"] + wide + 0.07), (top, top + 0.2), (z[0], z[1] + 0.03), shade(code, 0.94), "grain", bevel=0.018, drop="n")


def doorstep(h: House, c: dict, z1: float, wide: float = 0.18) -> None:
    """A flat stone before the door: no sill, nothing to climb."""
    h.span((c["x0"] - wide, c["x1"] + wide), (0.0, 0.028), (c["wall"] + 0.002, z1), shade(CAP, 0.8), "plaster", drop="nb")


# ---------------------------------------------------------------- the Gap Shop (the shop)
def snowshoe(h: House, x: float, y: float, z: float, turn: float, s: float = 1.0) -> None:
    """A bent-wood snowshoe on a south wall, its tail down, turned `turn` degrees in the wall."""
    a = math.radians(turn)

    def put(u: float, v: float, d: float = 0.0) -> tuple:
        return (x + (u * math.cos(a) - v * math.sin(a)) * s, y + (u * math.sin(a) + v * math.cos(a)) * s, z + d)
    loop = [(0.0, -0.5), (0.06, -0.24), (0.13, 0.02), (0.13, 0.24), (0.07, 0.38), (0.0, 0.42), (-0.07, 0.38), (-0.13, 0.24), (-0.13, 0.02), (-0.06, -0.24)]
    for p, q in zip(loop, loop[1:] + loop[:1]):
        h.rod(put(*p), put(*q), 0.017 * s, LOG_DARK, "grain", sides=4)
    h.plate([put(*p)[:2] for p in loop], z - 0.004, z + 0.002, "ead9a8", "plaster")
    for v in (-0.06, 0.14, 0.28):
        w = 0.13 if v < 0.26 else 0.11
        h.rod(put(-w, v, 0.008), put(w, v, 0.008), 0.01 * s, LOG_DARK, "grain", sides=4)


def bear(h: House, x: float, z: float, y: float, s: float) -> None:
    """A bear carved from one log with a chain saw, standing by the door in a magenta scarf."""
    fur, pale = "a06c3c", "d8a468"
    with h.moved(x, y, z, s), h.turned(-14):
        h.lathe((0, 0, 0), [(0.25, 0), (0.24, 0.13), (0.2, 0.14)], LOG_DARK, "grain", sides=9, soft=35)
        h.lathe((0, 0.12, 0), [(0.17, 0), (0.215, 0.14), (0.21, 0.34), (0.15, 0.52), (0.1, 0.58)], fur, "grain", sides=10, soft=80)
        h.ball((0, 0.36, 0.1), 0.13, pale, "grain", sides=7, squash=(1.0, 1.35, 0.95))
        for sx in (-1, 1):
            h.ball((sx * 0.13, 0.17, 0.12), 0.085, fur, "grain", sides=6, squash=(1.0, 0.7, 1.3))
            h.rod((sx * 0.17, 0.52, 0.02), (sx * 0.2, 0.34, 0.13), 0.055, fur, "grain", sides=6)
            h.ball((sx * 0.2, 0.32, 0.14), 0.062, fur, "grain", sides=6)
            h.ball((sx * 0.12, 0.92, -0.01), 0.055, fur, "grain", sides=6, squash=(1.0, 1.0, 0.6))
            h.ball((sx * 0.065, 0.82, 0.145), 0.019, "1d1712", sides=6)
        h.ball((0, 0.78, 0.0), 0.165, fur, "grain", sides=8, squash=(1.05, 0.98, 0.95))
        h.ball((0, 0.735, 0.14), 0.075, pale, "grain", sides=6, squash=(1.1, 0.8, 0.9))
        h.ball((0, 0.765, 0.2), 0.026, "1d1712", sides=6, squash=(1.3, 0.9, 0.8))
        h.lathe((0, 0.6, 0), [(0.13, 0), (0.155, 0.03), (0.13, 0.075)], RHODO, "plaster", sides=10, soft=70)
        h.plate([(0.04, 0.63), (0.12, 0.62), (0.14, 0.4), (0.06, 0.41)], 0.14, 0.17, shade(RHODO, 0.93), "plaster", back=True)


def canoe(h: House, z: float, y: float, place: float, long: float, code: str) -> None:
    """A canoe on two pegs on the west wall, its open side to the wall."""
    n, half = 8, long / 2
    bm = bmesh.new()
    rings = []
    for k in range(n + 1):
        t = -1.0 + 2.0 * k / n
        fat = max(1.0 - abs(t) ** 2.4, 0.0)
        rise = 0.13 * abs(t) ** 3
        tall, deep = 0.2 * fat ** 0.5 + 0.015, 0.25 * fat ** 0.6 + 0.01
        rings.append([bm.verts.new(at(place - d * deep, y + rise + u * tall, z + t * half)) for u, d in ((1.0, 0.0), (0.92, 0.55), (0.4, 0.95), (-0.4, 0.95), (-0.92, 0.55), (-1.0, 0.0))])
    for p, q in zip(rings, rings[1:]):
        for j in range(5):
            bm.faces.new((p[j], p[j + 1], q[j + 1], q[j]))
    bm.normal_update()
    for f in bm.faces:
        if f.normal.x > 0:
            f.normal_flip()
    h.add(bm, code, "trim", soft=80.0, along=at(0, 0, 1))
    for u in (0.17, -0.17):
        line = [(place - 0.045, y + 0.13 * abs(t) ** 3 + u * max(1.0 - abs(t) ** 2.4, 0.0) ** 0.5, z + t * half) for t in (-1, -0.7, -0.3, 0.3, 0.7, 1)]
        for p, q in zip(line, line[1:]):
            h.rod(p, q, 0.022, CREAM, "trim", sides=4)
    for dz in (-0.62, 0.62):
        h.rod((place + 0.05, y - 0.23, z + dz), (place - 0.3, y - 0.2, z + dz), 0.03, LOG_DARK, "grain", sides=5)
        h.rod((place - 0.29, y - 0.22, z + dz), (place - 0.31, y - 0.08, z + dz), 0.026, LOG_DARK, "grain", sides=5)


def gap_shop() -> House:
    """A log cabin under one steep green roof that sweeps down over its porch, a log-framed gable over the door with the name
    on it, a great stone chimney up the east end, a red canoe on the west wall and a carved bear by the door."""
    c = contract("gap-shop")
    h = House(c["body"], seed=21)
    hx, back, front, wall = 2.94, -1.94, 1.6, c["wall"]
    mid, low, pitch = (back + front) / 2, 0.24, 0.26
    x0, x1 = c["x0"], c["x1"]
    top = low + 11 * pitch                                               # 3.10
    fronts = [(-2.4, 0.78, 1.05, 1.95, "shop"), (-0.3, 0.98, 1.05, 1.95, "shop")]
    norths = [(-1.7, 0.85, 1.1, 1.95, "books"), (0.6, 0.85, 1.1, 1.95, "plant")]
    west = (-0.35, 0.86, 1.02, 1.8, "lamp")
    chim = (-1.16, -0.2)

    def holes(windows: list) -> list:
        return [(a - w / 2 - 0.07, a + w / 2 + 0.07, u0 - 0.1, u1 + 0.07) for a, w, u0, u1, _k in windows]
    # ---- the foot of field stone, the log walls, the boarded gables
    for run, place, facing in (((-hx - 0.1, x0 - 0.1), front + 0.1, "south"), ((x1 + 0.1, hx + 0.1), front + 0.1, "south"), ((-hx - 0.1, hx + 0.1), back - 0.1, "north")):
        h.wall(run, (0.0, low), (place, 0), STONE, "stone", facing=facing)
        h.span(run, (low - 0.02, low + 0.02), tuple(sorted((place, place - (0.12 if facing == "south" else -0.12)))), CAP, "plaster", drop="b")
    for way, facing in ((1, "east"), (-1, "west")):
        h.wall((way * (hx + 0.1), 0), (0.0, low), (back - 0.1, front + 0.1), STONE, "stone", facing=facing)
        h.span(tuple(sorted((way * (hx + 0.1), way * (hx - 0.02)))), (low - 0.02, low + 0.02), (back - 0.1, front + 0.1), CAP, "plaster", drop="b")
    log_wall(h, (-hx, hx), low, 11, front, "south", holes(fronts) + [(x0 - 0.1, x1 + 0.1, 0.0, DOOR_TALL + 0.17)])
    log_wall(h, (-hx, hx), low, 11, back, "north", holes(norths))
    log_wall(h, (back, front), low + pitch / 2, 10, -hx, "west", holes([west]), code=LOG_GREY)
    log_wall(h, (back, front), low + pitch / 2, 10, hx, "east", [(*chim, 0.0, 3.2)], code=LOG_GREY)
    gable = low + 10.5 * pitch
    apex = 4.9
    for way, facing in ((1, "east"), (-1, "west")):
        h.wall((way * (hx + 0.05), 0), (gable, gable + 0.001), (back, front), LOG_GREY, "batten", facing=facing, gable=apex - 0.02)
        beam(h, (way * (hx + 0.07), gable + 0.02, back - 0.2), (way * (hx + 0.07), gable + 0.02, front + 0.2), 0.1, LOG_DARK)
    h.hall(c["door_x"], c["half"], wall, c["hall"], 2.22, DOOR_THICK)
    # ---- the roofs
    main = [(0.0, apex), (1.0, 3.98), (1.8, 3.24), (2.2, 2.96), (2.62, 2.76)]
    rear = [(0.0, apex), (1.0, 3.98), (1.8, 3.24), (2.12, 3.02)]
    run = (-hx - 0.42, hx + 0.42)
    for way, line in ((1, main), (-1, rear)):
        line = [(mid + way * o, u) for o, u in line]
        h.slope(run, line, GREEN, "metal", 0.1, along="x", under=UNDER, lip=False, steps=2)
        seams(h, run, 15, line, 0.1, shade(GREEN, 0.88))
        for k in range(10):                                              # rafter ends
            x = -hx - 0.2 + k * (2 * hx + 0.4) / 9
            (o0, u0), (o1, u1) = line[-2], line[-1]
            h.rod((x, u0 - 0.03, o0), (x, u1 - 0.03, o1 + way * 0.03), 0.034, LOG_DARK, "grain", square=True, wide=0.03)
    for facing, place in (("east", run[1]), ("west", -run[1])):
        with h._placed(mid, place, facing):
            sign = _along(facing)
            for way, line in ((1, main), (-1, rear)):
                with h.moved(0, 0, 0):
                    h.fascia([(sign * way * o, u) for o, u in line], 0.12, -0.03, 0.035, LOG_DARK, low=0.07, mirror=False)
    metal_ridge(h, run, mid, apex + 0.155, shade(GREEN, 0.84), "x", 0.13, 0.085)
    # ---- the porch: log posts on stones, a beam, boards underfoot
    pz, py = 2.1, 2.86
    for x in (-3.04, -1.36, 3.04):
        log_post(h, x, pz, (0.0, py - 0.06), 0.075)
    beam(h, (-3.32, py, pz), (0.45, py, pz), 0.09, LOG)
    beam(h, (2.55, py, pz), (3.32, py, pz), 0.09, LOG)
    for x, way in ((-3.04, 1), (-1.36, -1), (-1.36, 1), (3.04, -1)):
        h.rod((x, py - 0.5, pz), (x + way * 0.4, py - 0.05, pz), 0.04, LOG_DARK, "grain", sides=5)
    for (a, b) in ((-hx - 0.12, x0 - 0.2), (x1 + 0.2, hx + 0.12)):
        n = max(round((b - a) / 0.3), 1)
        for k in range(n):
            h.span((a + (b - a) * k / n + 0.005, a + (b - a) * (k + 1) / n - 0.005), (0.0, 0.055), (front + 0.1, 2.23), shade(LOG_GREY, h.rng.uniform(0.86, 1.06)), "grain", drop="nb", along=at(0, 0, 1))
    doorstep(h, c, 2.24, 0.19)
    # ---- the gable over the door: a frame of logs, the name on its beam, snowshoes over it
    gx, gz, gy = c["door_x"], 2.32, 2.92
    line = [(0.0, 4.16), (0.72, 3.5), (1.06, 3.2), (1.34, 3.04)]
    for way in (1, -1):
        side = [(gx + way * o, u) for o, u in line]
        h.slope((0.35, gz + 0.16), side, GREEN, "metal", 0.09, along="z", under=UNDER, lip=False, steps=1)
        seams(h, (0.95, gz + 0.14), 4, side, 0.09, shade(GREEN, 0.88), along="z")
        log_post(h, gx + way * 0.86, pz + 0.04, (0.0, gy - 0.04), 0.095)
        h.rod((gx + way * 0.86, gy - 0.52, pz + 0.04), (gx + way * 0.5, gy - 0.05, pz + 0.04), 0.045, LOG_DARK, "grain", sides=5)
    with h.moved(gx, 0, 0):
        h.fascia(line, 0.115, gz + 0.12, gz + 0.185, LOG_DARK, low=0.07)
        h.wall((-1.06, 1.06), (gy + 0.05, gy + 0.22), (gz - 0.06, 0), LOG_GREY, "batten", gable=4.12)
    metal_ridge(h, (0.55, gz + 0.19), gx, 4.16 + 0.145, shade(GREEN, 0.84), "z", 0.12, 0.085)
    beam(h, (gx - 1.2, gy, gz - 0.06), (gx + 1.2, gy, gz - 0.06), 0.1, LOG)
    with h.tilted(9, (gx, gy - 0.1, gz + 0.05)):
        h.sign("Gap Shop", (gx, gy + 0.15, gz + 0.05), 1.94, 0.54, shade(GREEN, 0.8), "fff3cf", LOG_DARK, deep=0.07, size=0.37)
    snowshoe(h, gx - 0.15, 3.63, gz - 0.03, 14, 0.68)
    snowshoe(h, gx + 0.15, 3.63, gz - 0.03, -14, 0.68)
    # ---- the door, its frame, lanterns, a coil of rope
    door_frame(h, c, 0.05, LOG_DARK)
    lantern(h, x0 - 0.28, 1.86, front + 0.1, 1.25)
    lantern(h, x1 + 0.28, 1.86, front + 0.1, 1.25)
    for r, d in ((0.17, 0.02), (0.13, 0.055)):
        h.arch((-1.36, 2.3), r - 0.035, r + 0.02, front + 0.09 + d, front + 0.13 + d, ROPE, "grain", sides=10, start=0.0, end=2 * math.pi)
    # ---- windows
    for a, w, u0, u1, kind in fronts:
        h.window(a, front + 0.07, w, (u0, u1), kind, frame=LOG_DARK, sash=CREAM, bars=(1, 1), head="cap", casing=0.085)
    for a, w, u0, u1, kind in norths:
        plain_window(h, a, back - 0.07, w, (u0, u1), kind, "north", LOG_DARK)
    h.window(west[0], -hx - 0.07, west[1], west[2:4], west[4], facing="west", frame=LOG_DARK, sash=CREAM, casing=0.085)
    plain_window(h, mid, -hx - 0.07, 0.62, (3.32, 4.0), "lamp", "west", LOG_DARK)
    canoe(h, mid - 0.05, 2.42, -hx - 0.1, 2.9, RED)
    # ---- the chimney: a broad foot, shoulders, a tall stack
    x_in, x_out = hx - 0.1, 3.22
    stone_block(h, (x_in, x_out), (0.0, 1.7), (chim[0] - 0.16, chim[1] + 0.16), drop="bw")
    slate(h, (x_in, x_out + 0.02), (1.68, 1.76), (chim[0] - 0.18, chim[1] + 0.18), drop="w")
    stone_block(h, (x_in - 0.26, x_out - 0.03), (1.74, 5.42), (chim[0] + 0.05, chim[1] - 0.05), drop="b")
    slate(h, (x_in - 0.33, x_out + 0.04), (5.4, 5.51), (chim[0] - 0.02, chim[1] + 0.02))
    pots(h, (x_in - 0.26 + x_out) / 2, (chim[0] + chim[1]) / 2, 5.5)
    h.vine([(x_out, 0.1, chim[0] + 0.1), (x_out, 1.0, chim[0] + 0.25), (x_out, 1.7, chim[0] + 0.4)], ("ivy", "ivy", "bush2"), (0.36, 0.22), facing=90, spread=0.12, out=0.01, gap=0.13, lift=0.015)
    # ---- signs of life: the bear, firewood behind, flowers and ferns at its foot
    bear(h, 2.62, 1.99, 0.05, 0.98)
    for r in range(3):
        for k in range(9 - r):
            x = -0.75 - 0.2 * k - 0.1 * r
            if x < -2.72:
                continue
            u, tone = 0.13 + 0.17 * r, shade(LOG_DARK, h.rng.uniform(0.85, 1.15))
            h.rod((x, u, back - 0.29), (x, u, back - 0.08), 0.096, tone, "grain", sides=6)
            sawn_end(h, (x, u, back - 0.29), (x, u, back), 0.084, 6)
    downpipe(h, 2.3, back - 0.1, 2.8, "north")
    for z in (-1.6, -0.9, 0.2, 0.9):
        h.bush((-hx - 0.16, -0.02, z), h.rng.uniform(0.16, 0.22), "fern" if z in (-0.9, 0.9) else "pink", cards=4, half="e")
    h.tufts((back, front), -hx - 0.17, along="z", way=-1, kinds=("tuft", "fern", "tuft"), gap=0.34, size=(0.16, 0.26))
    h.tufts((0.0, front), hx + 0.17, along="z", way=1, kinds=("tuft", "fern"), gap=0.3, size=(0.16, 0.26))
    h.tufts((0.2, 2.9), back - 0.17, along="x", way=-1, kinds=("tuft", "fern", "daisy"), gap=0.34, size=(0.16, 0.26))
    board_door(h, c, shade(LOG, 0.9), LOG_DARK, "shop")
    with h.moved(c["door_x"], 0, wall):
        h.part = DOOR
        h.sign("Open", (0.0, 1.47, 0.03), 0.42, 0.19, CREAM, CREAM, LOG_DARK, deep=0.015, size=0.15)
        with h.neon("ff4a30", 0.02):
            h.words("Open", (0.0, 1.466, 0.052), 0.15, RED, 0.28)
        h.part = 0
    warm_panes(h)
    return h


# ---------------------------------------------------------------- the Cloud Inn (home)
def balusters(h: House, x: tuple, y: float, z: float, high: float = 0.72, code: str = WHITE) -> None:
    """A porch rail along x at z: a moulded top, a foot rail, square balusters."""
    h.span(x, (y + high, y + high + 0.065), (z - 0.045, z + 0.045), code, bevel=0.014, drop="ew")
    h.span(x, (y + 0.08, y + 0.13), (z - 0.028, z + 0.028), code, drop="ew")
    n = max(round((x[1] - x[0]) / 0.17), 1)
    for k in range(n):
        bx = x[0] + (k + 0.5) * (x[1] - x[0]) / n
        h.span((bx - 0.02, bx + 0.02), (y + 0.13, y + high), (z - 0.02, z + 0.02), code, drop="ntb")


def quilt(h: House, x: tuple, y: tuple, z: float) -> None:
    """A quilt hung over a rail, magenta stars and white squares."""
    nx, ny = 4, 3
    for i in range(nx):
        for j in range(ny):
            a, b = x[0] + (x[1] - x[0]) * i / nx, x[0] + (x[1] - x[0]) * (i + 1) / nx
            u, v = y[0] + (y[1] - y[0]) * j / ny, y[0] + (y[1] - y[0]) * (j + 1) / ny
            code = (RHODO, "f7ece0", "e79ac6")[(i + j) % 3 if (i + j) % 2 else 1]
            h.span((a, b), (u, v), (z, z + 0.022), code, "plaster", drop="ntb" + ("e" if i < nx - 1 else "") + ("w" if i else ""))
            if (i + j) % 2 == 0:
                h.plate([((a + b) / 2 - 0.05, (u + v) / 2), ((a + b) / 2, (u + v) / 2 - 0.05), ((a + b) / 2 + 0.05, (u + v) / 2), ((a + b) / 2, (u + v) / 2 + 0.05)], z + 0.022, z + 0.024, RHODO, "plaster")
    h.span((x[0], x[1]), (y[1] - 0.01, y[1] + 0.02), (z - 0.12, z + 0.022), "e79ac6", "plaster", drop="b")


def dormer(h: House, x: float, front: float, y: tuple, half: float, apex: float, back: float, kind: str) -> None:
    """A gabled window that breaks the eave: its wall runs up out of the one below."""
    line = [(0.0, apex), (half * 0.62, y[1] + (apex - y[1]) * 0.36), (half + 0.2, y[1] - 0.08)]
    h.wall((x - half, x + half), (y[0], y[1]), (front, 0), SNOW, "siding", [(x - 0.33, x + 0.33, y[0], y[1] - 0.0)], gable=0.0, reveal=0.0)
    h.wall((x - half, x + half), (y[1], y[1] + 0.001), (front, 0), "cddbe9", "scale", gable=apex + 0.02)
    for way in (1, -1):
        h.wall((x + way * half, 0), (y[0], y[1]), (back, front), SNOW, "siding", facing="east" if way > 0 else "west")
        h.slope((back - 0.35, front + 0.2), [(x + way * o, u) for o, u in line], RED, "shingle", 0.08, along="z", under="e8e0d0", lip=False, steps=1)
    with h.moved(x, 0, 0):
        h.fascia(line, 0.095, front + 0.16, front + 0.22, WHITE, low=0.06)
        star(h, 0.0, y[1] + 0.27, front + 0.005, 0.13, RED, 0.03)
    h.ridge((back - 0.3, front + 0.21), x, apex + 0.12, RED_DARK, along="z", wide=0.1, drop=0.075)
    h.window(x, front, 0.66, (y[0] + 0.12, y[1] - 0.12), kind, shutters=RED, head="flat", casing=0.075, sill=True)


SNOW = "f1f1ee"


def cloud_inn() -> House:
    """A small white mountain-top hotel: white boards, a red shingle roof with two gabled windows breaking its
    eave, a square lookout on the ridge, a porch with a balcony over it that carries the name."""
    c = contract("cloud-inn")
    h = House(c["body"], seed=23)
    hx, back, front, wall = 2.76, -2.06, 0.97, c["wall"]
    mid, foot, eave, apex = (back + front) / 2, 0.36, 4.5, 6.02
    x0, x1 = c["x0"], c["x1"]
    deck = 2.55
    lows = [(-1.95, 0.8, 1.02, 2.02, "lamp"), (-0.62, 0.62, 1.02, 2.02, "plant"), (2.05, 0.66, 1.02, 2.02, "cat")]
    ups = [(0.0, 0.92, deck + 0.1, 4.05, "lamp")]
    dorms = [(-1.72, "plant"), (1.72, "books")]
    sides = {"west": [(-1.25, 0.72, 1.1, 2.05, "books"), (0.2, 0.72, 1.1, 2.05, "cafe"), (-1.25, 0.72, 3.0, 3.95, "lamp"), (0.2, 0.72, 3.0, 3.95, "cat")],
             "east": [(-1.25, 0.72, 1.1, 2.05, "cafe"), (0.2, 0.72, 1.1, 2.05, "lamp"), (-1.25, 0.72, 3.0, 3.95, "plant"), (0.2, 0.72, 3.0, 3.95, "lamp")]}
    norths = [(-1.75, 0.76, 1.1, 2.05, "cafe"), (-0.35, 0.76, 1.1, 2.05, "plant"), (-1.75, 0.76, 3.0, 3.95, "lamp"), (0.0, 0.76, 3.0, 3.95, "books"), (1.75, 0.76, 3.0, 3.95, "cat")]

    def holes(windows: list) -> list:
        return [(a - w / 2, a + w / 2, u0, u1) for a, w, u0, u1, _k in windows]
    # ---- the foot of field stone, white boards over it, corner boards, a belt between the floors
    for run, place, facing in (((-hx - 0.05, x0 - 0.1), front + 0.05, "south"), ((x1 + 0.1, hx + 0.05), front + 0.05, "south"), ((-hx - 0.05, hx + 0.05), back - 0.05, "north")):
        h.wall(run, (0.0, foot), (place, 0), STONE, "stone", facing=facing)
        h.span(run, (foot - 0.03, foot + 0.03), tuple(sorted((place + (0.012 if facing == "south" else -0.012), place - (0.06 if facing == "south" else -0.06)))), CAP, "plaster", drop="b")
    for way, facing in ((1, "east"), (-1, "west")):
        h.wall((way * (hx + 0.05), 0), (0.0, foot), (back - 0.05, front + 0.05), STONE, "stone", facing=facing)
        h.span(tuple(sorted((way * (hx - 0.01), way * (hx + 0.062)))), (foot - 0.03, foot + 0.03), (back - 0.05, front + 0.05), CAP, "plaster", drop="b")
        h.wall((way * hx, 0), (foot, eave), (back, front), SNOW, "siding", holes(sides[facing]), facing=facing)
        h.wall((way * (hx + 0.02), 0), (eave, eave + 0.001), (back, front), "cddbe9", "scale", facing=facing, gable=apex)
        h.span(tuple(sorted((way * hx, way * (hx + 0.09)))), (eave - 0.09, eave + 0.05), (back - 0.03, front + 0.03), WHITE, bevel=0.014, drop="w" if way > 0 else "e")
        h.span(tuple(sorted((way * hx, way * (hx + 0.04)))), (deck - 0.12, deck + 0.05), (back, front), WHITE, bevel=0.01, drop="w" if way > 0 else "e")
        h.round_window(mid, way * (hx + 0.02), 5.12, 0.27, "hall", facing=facing, sides=14)
        for a, w, u0, u1, kind in sides[facing]:
            plain_window(h, a, way * hx, w, (u0, u1), kind, facing, shutters=RED)
        for z, sz in ((front, 1), (back, -1)):
            h.span(tuple(sorted((way * (hx - 0.1), way * (hx + 0.035)))), (foot + 0.02, eave), tuple(sorted((z - sz * 0.1, z + sz * 0.035))), WHITE, bevel=0.014, drop="tb")
    h.wall((-hx, hx), (foot, eave), (front, 0), SNOW, "siding", holes(lows) + holes(ups) + [(x0 - 0.05, x1 + 0.05, 0.0, 2.42)] + [(x - 0.33, x + 0.33, 3.3, eave) for x, _k in dorms])
    h.wall((-hx, hx), (foot, eave), (back, 0), SNOW, "siding", holes(norths), facing="north")
    h.span((-hx, hx), (deck - 0.12, deck + 0.05), (back - 0.04, back), WHITE, bevel=0.01, drop="s")
    h.hall(c["door_x"], c["half"], wall, c["hall"], 2.22, DOOR_THICK)
    for a, w, u0, u1, kind in lows:
        h.window(a, front, w, (u0, u1), kind, shutters=RED if w > 0.7 else "", head="cap", casing=0.08)
    for a, w, u0, u1, kind in ups:                                       # the balcony's glass doors
        h.window(a, front, w, (u0, u1), kind, head="cap", casing=0.09, bars=(1, 2), sill=False)
        h.span((a - 0.02, a + 0.02), (u0, u1), (front - 0.06, front - 0.03), WHITE, drop="ntb")
    for a, w, u0, u1, kind in norths:
        plain_window(h, a, back, w, (u0, u1), kind, "north")
    # ---- the red roof, kicked out at its eaves, white boards along its edges
    line = [(0.0, apex), (0.98, 5.06), (1.5, 4.6), (1.78, 4.44), (2.0, 4.36)]
    run = (-hx - 0.3, hx + 0.3)
    for way in (1, -1):
        h.slope(run, [(mid + way * o, u) for o, u in line], RED, "shingle", 0.12, along="x", under="e8e0d0", steps=3)
    for facing, place in (("east", hx), ("west", -hx)):
        with h._placed(mid, place, facing):
            h.fascia(line, 0.13, 0.26, 0.32, WHITE, low=0.07)
            h.fascia(line[:4], 0.03, -0.02, 0.05, WHITE, low=0.12)
    for place, way in ((front, 1), (back, -1)):
        h.span((-hx, hx), (eave - 0.14, eave + 0.1), tuple(sorted((place - way * 0.02, place + way * 0.04))), WHITE, drop="n" if way > 0 else "s")
        for k in range(9):
            x = -hx + 0.1 + k * (2 * hx - 0.2) / 8
            if way > 0 and any(abs(x - d) < 0.72 for d, _k in dorms):
                continue
            h.span((x - 0.035, x + 0.035), (eave - 0.3, eave - 0.03), tuple(sorted((place, place + way * 0.24))), WHITE, drop="t" + ("n" if way > 0 else "s"))
    h.ridge((run[0], -0.62), mid, apex + 0.17, RED_DARK, along="x", wide=0.13, drop=0.09)
    h.ridge((0.62, run[1]), mid, apex + 0.17, RED_DARK, along="x", wide=0.13, drop=0.09)
    for x, kind in dorms:
        dormer(h, x, front + 0.03, (eave - 1.2, eave + 0.22), 0.62, 5.42, -0.05, kind)
    # ---- the lookout on the ridge: lit windows on four sides, a red pyramid, a star that turns in the wind
    q, y0 = 0.5, apex - 0.34
    h.span((-q, q), (y0 - 0.25, y0 + 0.36), (mid - q, mid + q), SNOW, "siding", drop="tb", origin=y0)
    h.span((-q - 0.05, q + 0.05), (y0 + 0.34, y0 + 0.4), (mid - q - 0.05, mid + q + 0.05), WHITE, bevel=0.014, drop="b")
    u0, u1 = y0 + 0.4, y0 + 1.08
    for facing, a, place in (("south", 0.0, mid + q), ("north", 0.0, mid - q), ("east", mid, q), ("west", mid, -q)):
        with h._placed(a, place, facing):
            for sx in (-0.2, 0.2):
                h._pane((sx - 0.17, sx + 0.17), (u0, u1), -0.05, "hall")
                h.span((sx - 0.17, sx + 0.17), ((u0 + u1) / 2 - 0.012, (u0 + u1) / 2 + 0.012), (-0.05, -0.02), WHITE, drop="new")
            h.span((-0.035, 0.035), (u0, u1), (-0.06, 0.0), WHITE, drop="ntb")
            for sx in (-1, 1):
                h.span(tuple(sorted((sx * 0.36, sx * q))), (u0, u1), (-0.06, 0.0), WHITE, drop="ntb")
    h.span((-q - 0.06, q + 0.06), (u1, u1 + 0.1), (mid - q - 0.06, mid + q + 0.06), WHITE, bevel=0.016, drop="t")
    h.lathe((0.0, u1 + 0.08, mid), [(1.0, 0.0), (1.0, 0.05)], RED_DARK, "grain", sides=4, soft=10)
    h.lathe((0.0, u1 + 0.12, mid), [(0.97, 0.0), (0.62, 0.2), (0.3, 0.48), (0.05, 0.84)], RED, "shingle", sides=4, soft=10)
    top = u1 + 0.94
    h.lathe((0.0, top - 0.02, mid), [(0.06, 0), (0.06, 0.05), (0.02, 0.08), (0.018, 0.5)], IRON, "metal", sides=6)
    with h.neon(AMBER, 0.4):                                              # it shines over the clouds at night
        star(h, 0.0, top + 0.56, mid - 0.012, 0.21, GOLD, 0.024, paint="plain")
        star(h, 0.0, top + 0.56, mid - 0.012, 0.21, GOLD, -0.001, paint="plain")
    h.rod((-0.24, top + 0.24, mid), (0.24, top + 0.24, mid), 0.014, IRON, "metal", sides=4)
    # ---- the chimney of field stone
    stone_block(h, (-2.35, -1.75), (4.6, 6.55), (mid - 0.72, mid - 0.22), drop="b")
    slate(h, (-2.42, -1.68), (6.53, 6.64), (mid - 0.79, mid - 0.15))
    pots(h, -2.05, mid - 0.47, 6.63)
    # ---- the porch and its balcony
    pz = 2.06
    for x in (-hx + 0.0, -1.32, x0 - 0.24, x1 + 0.24, hx - 0.0):
        h.span((x - 0.1, x + 0.1), (0.0, 0.16), (pz - 0.1, pz + 0.1), CAP, "plaster", bevel=0.018, drop="b")
        h.span((x - 0.062, x + 0.062), (0.14, deck - 0.2), (pz - 0.062, pz + 0.062), WHITE, bevel=0.014, drop="tb")
        for u in (0.98, deck - 0.52):
            h.span((x - 0.08, x + 0.08), (u, u + 0.05), (pz - 0.08, pz + 0.08), WHITE)
        h.span((x - 0.055, x + 0.055), (deck, deck + 0.86), (pz - 0.055, pz + 0.055), WHITE, bevel=0.012, drop="b")
        h.lathe((x, deck + 0.86, pz), [(0.075, 0), (0.075, 0.03), (0.03, 0.045), (0.055, 0.09), (0.0, 0.14)], WHITE, sides=6)
    posts = (-hx, -1.32, x0 - 0.24, x1 + 0.24, hx)
    for a, b in zip(posts, posts[1:]):
        for x, way in ((a + 0.06, 1), (b - 0.06, -1)):
            bracket(h, x, deck - 0.2, pz, way, 0.26)
        balusters(h, (a + 0.05, b - 0.05), deck, pz, 0.68)
        if abs(a - posts[2]) > 0.01:
            balusters(h, (a + 0.06, b - 0.06), 0.06, pz, 0.7)
    for way, x in ((1, hx), (-1, -hx)):
        for y in (0.06, deck):
            with h._placed((front + pz) / 2, x, "east" if way > 0 else "west"):
                balusters(h, (-(pz - front) / 2 + 0.03, (pz - front) / 2 - 0.06), y, 0.0, 0.7 if y < 1 else 0.68)
    h.span((-hx - 0.1, hx + 0.1), (deck - 0.22, deck - 0.02), (pz - 0.07, pz + 0.07), WHITE, bevel=0.014, drop="t")
    for way in (1, -1):
        h.span(tuple(sorted((way * (hx - 0.07), way * (hx + 0.07)))), (deck - 0.22, deck - 0.02), (front, pz - 0.07), WHITE, drop="nst")
    h.span((-hx - 0.14, hx + 0.14), (deck - 0.03, deck + 0.03), (front, pz + 0.12), RED_DARK, "trim", bevel=0.012, drop="n")
    h.span((-hx, hx), (deck - 0.1, deck - 0.09), (front, pz), "cfe0ea", "batten", drop="nsewt")   # a sky-blue porch ceiling
    for (a, b) in ((-hx - 0.1, x0 - 0.16), (x1 + 0.16, hx + 0.1)):
        n = max(round((b - a) / 0.27), 1)
        for k in range(n):
            h.span((a + (b - a) * k / n + 0.004, a + (b - a) * (k + 1) / n - 0.004), (0.0, 0.055), (front + 0.05, 2.21), shade(LOG_GREY, h.rng.uniform(0.9, 1.08)), "grain", drop="nb", along=at(0, 0, 1))
    doorstep(h, c, 2.22, 0.15)
    # ---- the name on the balcony, a quilt airing beside it, flower boxes
    with h.tilted(8, (0.7, deck + 0.1, pz + 0.07)):
        h.sign("Cloud Inn", (0.7, deck + 0.42, pz + 0.07), 1.98, 0.52, CREAM, RED, RED_DARK, deep=0.07, size=0.43)
    quilt(h, (-1.02, -0.36), (deck + 0.06, deck + 0.74), pz + 0.05)
    planter(h, -2.04, deck + 0.44, 1.0, pz + 0.05, RED_DARK)
    planter(h, 2.26, deck + 0.44, 0.8, pz + 0.05, RED_DARK)
    # ---- the door, a transom over it, lanterns
    for a, b in ((x0 - 0.1, x0), (x1, x1 + 0.1)):
        h.span((a, b), (0.0, 2.42), (wall - 0.1, wall + 0.05), WHITE, bevel=0.012, drop="nb")
    h.span((x0 - 0.1, x1 + 0.1), (DOOR_TALL + 0.005, DOOR_TALL + 0.08), (wall - 0.1, wall + 0.05), WHITE, bevel=0.012, drop="n")
    with h._placed(c["door_x"], wall, "south"):
        h._pane((-c["half"], c["half"]), (DOOR_TALL + 0.08, 2.4), -0.05, "hall")
        for k in (-1, 0, 1):
            h.span((k * 0.24 - 0.012, k * 0.24 + 0.012), (DOOR_TALL + 0.08, 2.4), (-0.05, -0.02), WHITE, drop="ntb")
    lantern(h, x0 - 0.24, 1.84, front, 1.1)
    lantern(h, x1 + 0.24, 1.84, front, 1.1)
    h.lamps = [(place, power * 0.4) for place, power in h.lamps]          # white boards need less
    # ---- what grows, the pipes behind
    downpipe(h, 2.5, back, eave - 0.2, "north")
    for way in (1, -1):
        for z, r in ((-1.7, 0.22), (-0.95, 0.2), (0.55, 0.22)):
            mountain_flowers(h, way * (hx + 0.12), z, -0.02, r, "w" if way > 0 else "e", 4)
        h.tufts((back, front), way * (hx + 0.13), along="z", way=way, kinds=("tuft", "fern", "hosta"), gap=0.34, size=(0.16, 0.26))
    h.tufts((-hx, hx), back - 0.1, along="x", way=-1, kinds=("tuft", "fern", "daisy"), gap=0.36, size=(0.14, 0.24))
    h.vine([(1.05, 0.1, back - 0.02), (1.0, 1.2, back - 0.02), (0.8, 2.2, back - 0.02), (1.05, 3.1, back - 0.02), (0.9, 3.9, back - 0.02)], ("ivy", "ivy", "rose"), (0.8, 0.45), facing=180, spread=0.3, gap=0.13)
    h.vine([(1.0, 1.9, back - 0.02), (0.2, 2.4, back - 0.02), (-0.7, 2.45, back - 0.02), (-1.3, 2.6, back - 0.02)], ("ivy", "ivy", "rose"), (0.6, 0.35), facing=180, spread=0.2, gap=0.15)
    board_door(h, c, RED, RED_DARK, "lamp", straps=False)
    h.part = DOOR
    star(h, c["door_x"], 0.62, wall + 0.012, 0.15, GOLD, 0.014)
    h.part = 0
    return h


# ---------------------------------------------------------------- the Ranger Post (medical)
def cross(h: House, x: float, y: float, z: float, r: float, code: str, deep: float = 0.03) -> None:
    """A plus sign on a south face."""
    t = r * 0.34
    h.plate([(x - t, y - r), (x + t, y - r), (x + t, y - t), (x + r, y - t), (x + r, y + t), (x + t, y + t), (x + t, y + r), (x - t, y + r), (x - t, y + t), (x - r, y + t), (x - r, y - t), (x - t, y - t)],
            z, z + deep, code, "plain")


def stone_window(h: House, a: float, place: float, wide: float, y: tuple, kind: str, facing: str = "south", frame: str = CREAM) -> None:
    """A window set in field stone: a painted frame, a slate sill, a heavy timber over it."""
    h.window(a, place, wide, y, kind, facing=facing, frame=frame, sill=False, casing=0.06)
    with h._placed(a, place, facing):
        h.span((-wide / 2 - 0.13, wide / 2 + 0.13), (y[0] - 0.11, y[0] + 0.004), (-0.06, 0.09), CAP, "plaster", bevel=0.016, drop="n")
        h.span((-wide / 2 - 0.17, wide / 2 + 0.17), (y[1] + 0.05, y[1] + 0.23), (0.0, 0.085), LOG_DARK, "grain", bevel=0.018, drop="n")


def ranger_post() -> House:
    """A mountain rescue hut: field stone below, round logs above, a green roof whose gable reaches out over a balcony with the
    name on it, a big plus in the gable that shines at night, a radio mast with a red light and wind cups."""
    c = contract("ranger-post")
    h = House(c["body"], seed=24)
    hx, back, front, wall = 2.52, -2.84, 2.84, c["wall"]
    x0, x1, floor, pitch = c["x0"], c["x1"], 2.5, 0.25
    rows = 7
    eave, apex = floor + 0.12 + rows * pitch, 5.95                       # 4.37
    lows = [(-1.72, 0.86, 1.05, 1.92, "lamp"), (1.72, 0.86, 1.05, 1.92, "plant")]
    ups = [(-1.62, 0.84, 3.05, 3.92, "books"), (1.62, 0.84, 3.05, 3.92, "lamp")]
    glass = (0.0, 1.16, floor + 0.12, 3.98, "lamp")
    sides = {"west": ([(-1.5, 0.86, 1.05, 1.92, "cafe"), (1.35, 0.86, 1.05, 1.92, "books")], [(-1.5, 0.84, 3.05, 3.92, "plant"), (0.0, 0.84, 3.05, 3.92, "lamp"), (1.5, 0.84, 3.05, 3.92, "cat")]),
             "east": ([(-1.5, 0.86, 1.05, 1.92, "lamp"), (1.95, 0.7, 1.05, 1.92, "plant")], [(-1.5, 0.84, 3.05, 3.92, "books"), (0.0, 0.84, 3.05, 3.92, "cafe"), (1.5, 0.84, 3.05, 3.92, "lamp")])}
    norths = ([(1.3, 0.86, 1.05, 1.92, "books")], [(-1.3, 0.84, 3.05, 3.92, "lamp"), (1.3, 0.84, 3.05, 3.92, "cat")])

    def holes(windows: list, grow: float = 0.0) -> list:
        return [(a - w / 2 - grow, a + w / 2 + grow, u0 - grow * 1.3, u1 + grow) for a, w, u0, u1, _k in windows]
    # ---- the stone floor: a battered foot, big corner stones
    door_hole = (x0 - 0.1, x1 + 0.1, 0.0, DOOR_TALL + 0.18)
    h.wall((-hx, hx), (0.0, floor), (front, 0), STONE, "stone", holes(lows) + [door_hole], reveal=0.08)
    h.wall((-hx, hx), (0.0, floor), (back, 0), STONE, "stone", holes(norths[0]), facing="north", reveal=0.08)
    for way, facing in ((1, "east"), (-1, "west")):
        h.wall((way * hx, 0), (0.0, floor), (back, front), STONE, "stone", holes(sides[facing][0]), facing=facing, reveal=0.08)
        for z, sz in ((front, -1), (back, 1)):
            corner_stones(h, way * hx, z, (-way, sz), (0.0, floor - 0.02), step=0.32 if sz < 0 else 0.42)
        h.span(tuple(sorted((way * (hx - 0.02), way * (hx + 0.09)))), (0.0, 0.2), (back + 0.3, front - 0.3), STONE_DARK, "plaster", bevel=0.03, drop="b" + ("w" if way > 0 else "e"))
        for a, w, u0, u1, kind in sides[facing][0]:
            stone_window(h, a, way * hx, w, (u0, u1), kind, facing)
    for a, w, u0, u1, kind in lows:
        stone_window(h, a, front, w, (u0, u1), kind)
    for a, w, u0, u1, kind in norths[0]:
        stone_window(h, a, back, w, (u0, u1), kind, "north")
    h.hall(0.0, c["half"], wall, c["hall"], 2.22, DOOR_THICK)
    # ---- the log floor on a heavy sill beam
    for z in (front + 0.02, back - 0.02):
        h.span((-hx - 0.16, hx + 0.16), (floor - 0.04, floor + 0.14), (z - 0.09, z + 0.09), LOG_DARK, "grain", bevel=0.02)
    for x in (-hx - 0.02, hx + 0.02):
        h.span((x - 0.09, x + 0.09), (floor - 0.04, floor + 0.28), (back + 0.07, front - 0.07), LOG_DARK, "grain", bevel=0.02, drop="ns")
    low = floor + 0.12
    log_wall(h, (-hx, hx), low, rows, front, "south", holes(ups, 0.07) + [(glass[0] - glass[1] / 2 - 0.08, glass[0] + glass[1] / 2 + 0.08, 0.0, glass[3] + 0.08)], code=LOG, pitch=pitch, top=eave)
    log_wall(h, (-hx, hx), low, rows, back, "north", holes(norths[1], 0.07), code=LOG, pitch=pitch, top=eave)
    for way, facing in ((1, "east"), (-1, "west")):
        log_wall(h, (back, front), low + pitch / 2, rows - 1, way * hx, facing, holes(sides[facing][1], 0.07), code=LOG_GREY, pitch=pitch, top=eave)
        for a, w, u0, u1, kind in sides[facing][1]:
            plain_window(h, a, way * (hx + 0.07), w, (u0, u1), kind, facing, CREAM)
    for a, w, u0, u1, kind in ups:
        h.window(a, front + 0.07, w, (u0, u1), kind, frame=CREAM, casing=0.08)
    for a, w, u0, u1, kind in norths[1]:
        plain_window(h, a, back - 0.07, w, (u0, u1), kind, "north", CREAM)
    h.window(glass[0], front + 0.07, glass[1], glass[2:4], glass[4], frame=CREAM, bars=(1, 2), sill=False, casing=0.08)
    h.span((-0.022, 0.022), glass[2:4], (front, front + 0.035), CREAM, drop="ntb")
    # ---- the roof: green metal, its gables far out, log rafters under them
    line = [(0.0, apex), (1.7, 4.84), (2.3, 4.5), (2.72, 4.31), (3.06, 4.22)]
    run = (back - 0.42, front + 0.82)
    for way in (1, -1):
        side = [(way * o, u) for o, u in line]
        h.slope(run, side, GREEN, "metal", 0.11, along="z", under=UNDER, lip=False, steps=2)
        seams(h, run, 12, side, 0.11, shade(GREEN, 0.92), along="z", high=0.03)
    for z0, z1 in ((run[1] - 0.03, run[1] + 0.04), (run[0] - 0.04, run[0] + 0.03)):
        h.fascia(line, 0.13, z0, z1, LOG, low=0.08)
    metal_ridge(h, run, 0.0, apex + 0.165, shade(GREEN, 0.84), "z", 0.13, 0.085)
    h.wall((-hx, hx), (eave, eave + 0.001), (front + 0.03, 0), LOG_GREY, "batten", gable=apex)
    h.wall((-hx, hx), (eave, eave + 0.001), (back - 0.03, 0), LOG_GREY, "batten", facing="north", gable=apex)
    for z, way in ((run[1] - 0.14, 1), (run[0] + 0.14, -1)):
        if way < 0:
            beam(h, (-2.42, 4.4, z), (2.42, 4.4, z), 0.085, LOG)
        else:                                                            # high up, clear of the plus
            beam(h, (-0.62, 5.68, z), (0.62, 5.68, z), 0.06, LOG)
        for sx in (-1, 1):
            h.rod((sx * 2.36, 4.46, z), (0.0, apex - 0.09, z), 0.07, LOG, "grain", sides=6)
    for sx in (-1, 1):                                                   # the purlins that carry it
        beam(h, (sx * 2.36, 4.35, front - 0.1), (sx * 2.36, 4.35, run[1] - 0.05), 0.08, LOG)
        h.rod((sx * 2.36, 3.72, front + 0.1), (sx * 2.36, 4.3, front + 0.6), 0.055, LOG_DARK, "grain", sides=5)
    # ---- the plus in the gable
    sy, sz = 5.0, front + 0.04
    h.lathe((0.0, sy, sz), [(0.6, 0.0), (0.6, 0.06), (0.56, 0.085), (0.5, 0.085)], RED, "trim", sides=20, axis="south")
    with h.neon("ffd9a0", 0.05):
        h.lathe((0.0, sy, sz + 0.07), [(0.51, 0.0), (0.51, 0.02)], "fbf6ea", "plain", sides=20, axis="south")
    with h.neon("ff4a30", 0.12):
        cross(h, 0.0, sy, sz + 0.09, 0.36, "d8402f", 0.03)
    # ---- the balcony on log brackets, crossed rails, the name before it
    bz, by = front + 0.62, floor + 0.12
    n = 18
    for k in range(n):
        a = -hx - 0.1 + (2 * hx + 0.2) * k / n
        h.span((a + 0.005, a + (2 * hx + 0.2) / n - 0.005), (by - 0.05, by), (front + 0.08, bz + 0.06), shade(LOG_GREY, h.rng.uniform(0.88, 1.06)), "grain", drop="n", along=at(0, 0, 1))
    beam(h, (-hx - 0.24, by - 0.13, bz - 0.03), (hx + 0.24, by - 0.13, bz - 0.03), 0.085, LOG)
    for x in (-hx + 0.05, -0.86, 0.86, hx - 0.05):
        h.rod((x, by - 0.12, front - 0.05), (x, by - 0.12, bz + 0.16), 0.075, LOG, "grain", sides=6)
        h.rod((x, by - 0.12, bz + 0.155), (x, by - 0.12, bz + 0.162), 0.068, LOG_END, "plaster", sides=6)
        h.rod((x, 1.88, front + 0.02), (x, by - 0.16, bz - 0.12), 0.06, LOG_DARK, "grain", sides=6)
    posts = (-hx + 0.0, -1.05, 1.05, hx - 0.0)
    for x in posts:
        h.lathe((x, by - 0.05, bz), [(0.06, 0.0), (0.055, 0.84), (0.035, 0.89), (0.0, 0.9)], LOG, "grain", sides=7, soft=70)
    for u in (by + 0.14, by + 0.74):
        h.rod((-hx, u, bz), (hx, u, bz), 0.042, LOG, "grain", sides=6)
        for x in (-hx, hx):
            h.rod((x, u, bz), (x, u, front), 0.042, LOG, "grain", sides=5)
    for a, b in ((posts[0], posts[1]), (posts[2], posts[3])):
        m = (a + b) / 2
        for p, q in ((a, m), (m, b)):
            h.rod((p, by + 0.15, bz), (q, by + 0.73, bz), 0.026, LOG_DARK, "grain", sides=4)
            h.rod((p, by + 0.73, bz - 0.02), (q, by + 0.15, bz - 0.02), 0.026, LOG_DARK, "grain", sides=4)
        h.rod((m, by + 0.14, bz), (m, by + 0.74, bz), 0.03, LOG, "grain", sides=5)
    with h.tilted(8, (0.0, by + 0.1, bz + 0.05)):
        h.sign("Medical", (0.0, by + 0.45, bz + 0.05), 2.02, 0.56, "fbf6ea", RED, RHODO, deep=0.07, size=0.46)
    for a in (-1.8, 1.8):
        planter(h, a, by + 0.42, 1.0, bz + 0.03, LOG_DARK)
    # ---- the door, its log frame, two lanterns, a bell, a weather board
    door_frame(h, c, 0.03, LOG_DARK, wide=0.13)
    doorstep(h, c, 2.99, 0.2)
    lantern(h, x0 - 0.33, 1.9, front, 1.2)
    lantern(h, x1 + 0.33, 1.9, front, 1.2)
    with h.moved(-1.06, 0, front):
        h.span((-0.05, 0.05), (1.3, 1.5), (0, 0.02), IRON, "metal", drop="n")
        h.rod((0, 1.46, 0.0), (0, 1.46, 0.09), 0.014, IRON, "metal", sides=4)
        h.lathe((0, 1.24, 0.085), [(0.075, 0), (0.06, 0.03), (0.045, 0.12), (0.02, 0.17), (0.0, 0.18)], BRASS, "metal", sides=8)
        h.rod((0, 1.06, 0.085), (0, 1.26, 0.085), 0.008, ROPE, "plain", sides=4)
    with h.moved(0.99, 1.3, front):
        h.span((-0.17, 0.17), (-0.24, 0.24), (0, 0.04), LOG_DARK, "grain", bevel=0.01, drop="n")
        h.span((-0.145, 0.145), (-0.215, 0.215), (0.036, 0.044), "a9d4f0", "plain", drop="nsewtb".replace("s", ""))
        h.lathe((-0.05, 0.1, 0.044), [(0.055, 0.0), (0.055, 0.012)], "ffd23e", "plain", sides=10, axis="south")
        for dx, dy, r in ((0.0, 0.0, 0.045), (0.05, 0.015, 0.055), (0.095, -0.005, 0.04)):
            h.ball((dx, 0.04 + dy, 0.05), r, "ffffff", sides=6, squash=(1, 0.8, 0.35))
        star(h, 0.0, -0.12, 0.045, 0.06, "ffffff", 0.01, inner=0.35, points=6)
    # ---- behind: a door with a hood, a water barrel, the radio mast
    with h._placed(-0.9, back, "north"):
        h.span((-0.45, 0.45), (0.02, 2.05), (-0.01, 0.05), RED, "trim", drop="nb", along=at(0, 1, 0))
        for u0, u1 in ((0.2, 0.92), (1.08, 1.85)):
            h.span((-0.32, 0.32), (u0, u1), (0.05, 0.066), shade(RED, 1.1), "trim", bevel=0.012, drop="n")
        cross(h, 0.0, 1.46, 0.066, 0.17, "fbf6ea", 0.012)
        h.ball((0.36, 1.02, 0.08), 0.03, BRASS, "metal", sides=6)
        for sx in (-1, 1):
            h.span(tuple(sorted((sx * 0.45, sx * 0.57))), (0.0, 2.05), (-0.01, 0.08), LOG_DARK, "grain", bevel=0.012, drop="nb", along=at(0, 1, 0))
        h.span((-0.64, 0.64), (2.05, 2.22), (-0.01, 0.1), LOG_DARK, "grain", bevel=0.014, drop="n")
    lantern_on(h, -1.66, 1.86, back, "north", 0.95)
    downpipe(h, 2.3, back, 2.4, "north")
    mx, mz = 1.35, -2.2
    base = 4.9
    h.span((mx - 0.14, mx + 0.14), (base - 0.1, base + 0.36), (mz - 0.14, mz + 0.14), IRON, "metal", bevel=0.02, drop="b")
    legs = [(sx * 0.1, sz * 0.1) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k, (dx, dz) in enumerate(legs):
        h.rod((mx + dx, base + 0.3, mz + dz), (mx + dx * 0.25, 7.0, mz + dz * 0.25), 0.014, "9aa3ad", "metal", sides=4)
        ex, ez = legs[(k + 1) % 4]
        for j in range(4):
            t0, t1 = 1 - 0.75 * j / 4, 1 - 0.75 * (j + 1) / 4
            u0, u1 = base + 0.3 + (6.7 - base) * j / 4, base + 0.3 + (6.7 - base) * (j + 1) / 4
            p, q = ((dx, dz), (ex, ez)) if (j + k) % 2 else ((ex, ez), (dx, dz))
            h.rod((mx + p[0] * t0, u0, mz + p[1] * t0), (mx + q[0] * t1, u1, mz + q[1] * t1), 0.008, "9aa3ad", "metal", sides=3)
    for k in range(3):
        a = k * math.tau / 3
        tip = (mx + math.cos(a) * 0.24, 7.12, mz + math.sin(a) * 0.24)
        h.rod((mx, 7.12, mz), tip, 0.01, IRON, "metal", sides=4)
        h.ball(tip, 0.06, "f3f5f7", "metal", sides=6, squash=(1.0, 1.0, 0.7))
    h.rod((mx, 6.9, mz), (mx, 7.2, mz), 0.022, IRON, "metal", sides=5)
    with h.neon("ff3b26", 0.5):
        h.ball((mx, 7.27, mz), 0.065, "e8412e", sides=8)
    # ---- a stove pipe, ferns and rhododendron along the foot
    stone_block(h, (-1.95, -1.4), (4.5, 6.1), (-1.5, -0.95), drop="b")
    slate(h, (-2.02, -1.33), (6.08, 6.18), (-1.57, -0.88))
    for way in (1, -1):
        for z, r, kind in ((-2.2, 0.2, "pink"), (-0.6, 0.22, "pink"), (0.35, 0.2, "bush2") if way < 0 else (-1.0, 0.18, "fern")):
            h.bush((way * (hx + 0.1), -0.02, z), r, kind, "ffeefa" if kind == "pink" else "ffffff", cards=4, half="w" if way > 0 else "e")
        h.tufts((back, front), way * (hx + 0.12), along="z", way=way, kinds=("tuft", "fern", "tuft"), gap=0.36, size=(0.16, 0.26))
    h.tufts((0.0, hx), back - 0.08, along="x", way=-1, kinds=("tuft", "fern"), gap=0.36, size=(0.14, 0.24))
    board_door(h, c, RED, RED_DARK, "lamp", glass=(1.2, 1.86))
    h.part = DOOR
    cross(h, 0.0, 0.8, wall + 0.012, 0.14, "fbf6ea", 0.016)
    h.part = 0
    return h


# ---------------------------------------------------------------- the Star Dome (the gym)
def shell(h: House, centre: tuple, r: float, around: tuple, up: tuple, code: str, cols: int, rows: int, paint: str = "metal", slot: int = 0, thick: float = 0.0, sheets: int = 0, tilt: bool = False, kind: str = "hall") -> None:
    """A piece of a ball, `around` and `up` in degrees from the south and from level. `tilt`: `up` runs over the top along the
    middle line instead and `around` is how far (m) it reaches to each side, as a dome's slit does. `thick`: its rim stands
    that proud. `sheets`: how many sheets of metal it is laid with across."""
    x, y, z = centre
    band, tall = BANDS[paint]

    def spot(a: float, u: float, rr: float):
        a_, u_ = (around[0] + (around[1] - around[0]) * a), math.radians(up[0] + (up[1] - up[0]) * u)
        if tilt:
            flat = math.sqrt(max(rr * rr - a_ * a_, 0.0))
            return at(x + a_, y + math.sin(u_) * flat, z + math.cos(u_) * flat)
        a_ = math.radians(a_)
        return at(x + math.sin(a_) * math.cos(u_) * rr, y + math.sin(u_) * rr, z + math.cos(a_) * math.cos(u_) * rr)
    bm = bmesh.new()
    grid = [[bm.verts.new(spot(i / cols, j / rows, r)) for i in range(cols + 1)] for j in range(rows + 1)]
    where = {v: (i / cols, j / rows) for j, row in enumerate(grid) for i, v in enumerate(row)}
    for p, q in zip(grid, grid[1:]):
        for i in range(cols):
            f = [p[i], p[i + 1], q[i + 1], q[i]]
            if (q[i].co - q[i + 1].co).length < 1e-4:
                f = f[:3]
            face = bm.faces.new(f)
            face.normal_update()
            if face.normal.dot(face.calc_center_median() - at(x, y, z)) < 0:
                face.normal_flip()
    n = sheets or 1

    def lay(f, loop) -> tuple:
        a, u = where[loop.vert]
        if slot == GLOW:
            return pane_uv(kind, 0.15 + 0.7 * a, 0.75 - 0.6 * u)
        mid = sum(where[v][0] for v in f.verts) / len(f.verts)
        t = a * n - math.floor(mid * n)
        return (u * 3.1 + math.floor(mid * n) * 0.37, 1.0 - (band + 0.5 + min(max(t, 0.0), 1.0) * (tall - 1)) / SIZE)
    # A ball's own way out is its shade.
    first = len(h.normals)
    h.add(bm, code, paint, slot=slot, uv=lay, soft=80.0)
    for k in range(first, len(h.normals)):
        h.normals[k] = (h.points[k] - h._moved(at(x, y, z))).normalized()
    if thick:
        bm = bmesh.new()
        edge = [(i / cols, 0.0) for i in range(cols + 1)] + [(1.0, j / rows) for j in range(1, rows + 1)] + [(1.0 - i / cols, 1.0) for i in range(1, cols + 1)] + [(0.0, 1.0 - j / rows) for j in range(1, rows)]
        near, far = [bm.verts.new(spot(a, u, r)) for a, u in edge], [bm.verts.new(spot(a, u, r - thick)) for a, u in edge]
        for k in range(len(edge)):
            j = (k + 1) % len(edge)
            bm.faces.new((near[k], near[j], far[j], far[k]))
        middle = spot(0.5, 0.5, r - thick / 2)
        bm.normal_update()
        for f in bm.faces:
            if f.normal.dot(f.calc_center_median() - middle) < 0:
                f.normal_flip()
        h.add(bm, shade(code, 0.85), "metal", soft=30.0)


def drum(h: House, x: float, z: float, profile: list, code: str, paint: str = "stone", sides: int = 24) -> None:
    """A round wall of `profile` [(radius, up)...], its courses level."""
    top, tall = BANDS[paint]
    high = tall / TEXEL
    marks = []
    for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
        cuts = [y0, *[k * high for k in range(math.floor(y0 / high) + 1, math.ceil(y1 / high)) if y0 + 0.01 < k * high < y1 - 0.01]]
        marks += [(r0 + (r1 - r0) * (c - y0) / (y1 - y0), c) for c in cuts]
    marks.append(profile[-1])
    around = round(2 * math.pi * max(r for r, _ in profile) * TEXEL / SIZE)
    for (r0, y0), (r1, y1) in zip(marks, marks[1:]):
        bm = bmesh.new()
        rings = [[bm.verts.new(at(x + r * math.sin(2 * math.pi * k / sides), y, z + r * math.cos(2 * math.pi * k / sides))) for k in range(sides)] for r, y in ((r0, y0), (r1, y1))]
        spot = {v: (k, y) for ring, y in zip(rings, (y0, y1)) for k, v in enumerate(ring)}
        for k in range(sides):
            bm.faces.new((rings[0][k], rings[0][(k + 1) % sides], rings[1][(k + 1) % sides], rings[1][k]))
        row = math.floor((y0 + y1) / 2 / high)

        def lay(f, loop, spot=spot, row=row) -> tuple:
            k, y = spot[loop.vert]
            if k == 0 and any(spot[v][0] == sides - 1 for v in f.verts):
                k = sides
            return (k / sides * around + row * 0.37, 1.0 - (top + (1.0 - min(max(y / high - row, 0.0), 1.0)) * tall) / SIZE)
        h.add(bm, code, paint, uv=lay, soft=60.0)


def star_dome() -> House:
    """An old mountain observatory: a round tower of field stone in a walled garden of blue flowers and rhododendron, a green
    metal skirt roof, a midnight-blue drum with starry windows, a silver dome with its shutters open and the great
    telescope looking out; its porch is framed in logs."""
    c = contract("star-dome")
    h = House(c["body"], seed=22)
    wall, x0, x1 = c["wall"], c["x0"], c["x1"]
    cz, low_r, high_r, dome_r = -0.4, 3.3, 2.78, 2.86
    skirt, band0, band1 = 2.36, 3.02, 4.14
    pw, pback = 1.5, 2.3                                                 # the porch block
    # ---- the garden wall round the foot, planted, a star lamp on each corner
    gx, gn, gs, gh = 4.0, -3.88, 3.05, 0.62
    for run, place, facing in (((-gx, gx), gn, "north"), ((-gx, -pw), gs, "south"), ((pw, gx), gs, "south")):
        h.wall(run, (0.0, gh), (place, 0), STONE, "stone", facing=facing)
        h.span(run, (gh - 0.02, gh + 0.07), tuple(sorted((place + (0.04 if facing == "south" else -0.04), place - (0.26 if facing == "south" else -0.26)))), CAP, "plaster", bevel=0.018, drop="b")
    for way, facing in ((1, "east"), (-1, "west")):
        h.wall((way * gx, 0), (0.0, gh), (gn, gs), STONE, "stone", facing=facing)
        h.span(tuple(sorted((way * (gx + 0.04), way * (gx - 0.26)))), (gh - 0.02, gh + 0.07), (gn + 0.2, gs - 0.2), CAP, "plaster", bevel=0.018, drop="b")
    h.span((-gx + 0.1, gx - 0.1), (gh - 0.12, gh - 0.1), (gn + 0.1, gs - 0.1), "3f5a34", "plaster", drop="nsewb")
    for x in (-gx + 0.2, gx - 0.2):
        for z in (gn + 0.2, gs - 0.2):
            h.span((x - 0.24, x + 0.24), (0.0, 0.92), (z - 0.24, z + 0.24), STONE, "stone", bevel=0.025, drop="b", ends="plaster")
            h.span((x - 0.28, x + 0.28), (0.9, 1.0), (z - 0.28, z + 0.28), CAP, "plaster", bevel=0.022, drop="b")
            h.lathe((x, 1.0, z), [(0.11, 0), (0.09, 0.05), (0.04, 0.09), (0.04, 0.16), (0.09, 0.2)], IRON, "metal", sides=8)
            with h.neon(STARLIGHT, 0.5):
                h.ball((x, 1.33, z), 0.15, "cfe0ff", sides=10)
            h.lathe((x, 1.44, z), [(0.09, 0), (0.03, 0.05), (0.0, 0.14)], BRASS, "metal", sides=8)
    # ---- the stone tower, its buttresses, deep-set windows
    drum(h, 0.0, cz, [(low_r + 0.16, gh - 0.14), (low_r + 0.05, 1.0), (low_r, skirt)], STONE)
    for k, a in enumerate((52, 90, 133, -133, -90, -52)):
        with h.turned(a, 0.0, cz):
            h.window(0.0, cz + low_r + 0.14, 0.72, (1.12, 1.62), ("books", "lamp", "hall", "plant", "books", "lamp")[k], frame=CAP, sash=INDIGO_DARK, head="arch", casing=0.1, bars=(1, 1))
    for a in (33, 71, 111, 156, 180, -156, -111, -71, -33):
        with h.turned(a, 0.0, cz):
            h.span((-0.16, 0.16), (gh - 0.1, 1.9), (cz + low_r - 0.1, cz + low_r + 0.24), shade(STONE, 0.96), "stone", bevel=0.03, drop="nb", ends="plaster")
            h.slab([(-0.2, 1.88, cz + low_r + 0.29), (0.2, 1.88, cz + low_r + 0.29), (0.2, 2.16, cz + low_r - 0.05), (-0.2, 2.16, cz + low_r - 0.05)], 0.05, CAP, "plaster")
    # ---- the green skirt roof
    sides = 24
    h.lathe((0.0, skirt, cz), [(low_r - 0.05, 0.02), (low_r + 0.42, -0.08), (low_r + 0.42, 0.0), (high_r + 0.32, 0.46), (high_r - 0.05, 0.72)], GREEN, "metal", sides=sides, soft=24)
    for k in range(sides):
        a = 2 * math.pi * k / sides
        s_, c_ = math.sin(a), math.cos(a)
        if c_ > 0.93:
            continue
        line = [(low_r + 0.41, skirt + 0.01), (high_r + 0.32, skirt + 0.475), (high_r + 0.02, skirt + 0.7)]
        for (r0, u0), (r1, u1) in zip(line, line[1:]):
            h.rod((s_ * r0, u0, cz + c_ * r0), (s_ * r1, u1, cz + c_ * r1), 0.022, shade(GREEN, 0.86), "metal", sides=3)
    # ---- the midnight-blue drum: starry windows by turns with gold stars, brass and white rings
    drum(h, 0.0, cz, [(high_r, band0 - 0.1), (high_r, band1)], INDIGO, "batten")
    h.lathe((0.0, band0 - 0.02, cz), [(high_r + 0.05, 0), (high_r + 0.09, 0.03), (high_r + 0.09, 0.09), (high_r + 0.02, 0.12)], CAP, "trim", sides=sides, soft=30)
    h.lathe((0.0, band1 - 0.06, cz), [(high_r, 0), (high_r + 0.14, 0.06), (high_r + 0.2, 0.09), (high_r + 0.2, 0.17), (high_r + 0.1, 0.2)], CREAM, "trim", sides=sides, soft=30)
    h.lathe((0.0, band1 + 0.12, cz), [(high_r + 0.13, 0), (high_r + 0.13, 0.07), (high_r - 0.02, 0.09)], BRASS, "metal", sides=sides, soft=30)
    for k in range(16):
        a = k * 22.5
        with h.turned(a, 0.0, cz):
            if k % 2:
                h.lathe((0.0, 3.58, cz + high_r - 0.05), [(0.37, 0.0), (0.37, 0.1), (0.31, 0.12)], CREAM, "trim", sides=12, axis="south")
                h.lathe((0.0, 3.58, cz + high_r + 0.055), [(0.315, 0.0), (0.315, 0.018)], INDIGO_DARK, "plain", sides=12, axis="south")
                star(h, 0.0, 3.58, cz + high_r + 0.075, 0.27, STARLIGHT, 0.02, slot=GLOW, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.35))
            else:
                star(h, 0.0, 3.6, cz + high_r + 0.0, 0.17, GOLD, 0.03, bevel=0.02)
    # ---- the silver dome in sheets, its slit open to the south, the telescope looking out
    dy = band1 + 0.18
    centre = (0.0, dy, cz)
    shell(h, centre, dome_r, (-180, 180), (0, 90), SILVER, 24, 7, sheets=12)
    shell(h, centre, dome_r + 0.012, (-0.46, 0.46), (13, 104), INDIGO_DARK, 2, 10, paint="plain", tilt=True)
    shell(h, centre, dome_r + 0.02, (-0.44, 0.44), (16, 34), STARLIGHT, 2, 2, slot=GLOW, tilt=True)
    for way in (-1, 1):                                                  # the two shutters, slid apart, and the rails they run on
        shell(h, centre, dome_r + 0.1, tuple(sorted((way * 0.46, way * 0.98))), (11, 100), shade(SILVER, 0.93), 2, 9, thick=0.12, tilt=True)
        line = [(way * 0.47, math.radians(11 + 89 * k / 9)) for k in range(10)]
        rr = math.sqrt((dome_r + 0.12) ** 2 - 0.47 ** 2)
        for (a, t0), (_b, t1) in zip(line, line[1:]):
            h.rod((a, dy + math.sin(t0) * rr, cz + math.cos(t0) * rr), (a, dy + math.sin(t1) * rr, cz + math.cos(t1) * rr), 0.03, BRASS, "metal", sides=4)
    for u in (0.03, 0.2):
        h.lathe((0.0, dy + u, cz), [(dome_r * math.cos(u / dome_r) + 0.0, 0), (dome_r + 0.035, 0.02), (dome_r + 0.035, 0.05), (dome_r * math.cos(u / dome_r) - 0.02, 0.07)], shade(SILVER, 0.8), "metal", sides=sides, soft=30)
    t = math.radians(46)
    way = (math.cos(t), math.sin(t))
    tube = lambda d: (0.0, dy + 0.1 + way[1] * d, cz + way[0] * d)  # noqa: E731
    for d0, d1, r, code, paint in ((2.2, 3.35, 0.27, INDIGO, "trim"), (3.3, 3.42, 0.31, BRASS, "metal"), (3.42, 3.95, 0.31, SILVER, "trim"), (3.9, 4.04, 0.36, BRASS, "metal"), (2.86, 2.98, 0.31, BRASS, "metal")):
        h.rod(tube(d0), tube(d1), r, code, paint, sides=12)
    with h.neon("9fc4ff", 0.1):
        h.rod(tube(4.03), tube(4.05), 0.29, "a9c8ff", "plain", sides=12)
    h.rod((0.34, tube(2.75)[1] + 0.14, tube(2.75)[2] - 0.1), (0.34, tube(3.5)[1] + 0.14, tube(3.5)[2] - 0.1), 0.06, BRASS, "metal", sides=6)
    h.lathe((0.0, dy + dome_r - 0.02, cz - 0.62), [(0.16, -0.08), (0.12, 0.05), (0.04, 0.1), (0.035, 0.3), (0.0, 0.32)], BRASS, "metal", sides=8)
    star(h, 0.0, dy + dome_r + 0.42, cz - 0.632, 0.2, GOLD, 0.024, points=4, inner=0.3)
    star(h, 0.0, dy + dome_r + 0.42, cz - 0.632, 0.2, GOLD, -0.001, points=4, inner=0.3)
    # ---- the porch block: field stone, an arched doorway with a star in its fanlight
    face = wall - 0.075
    half, spring = c["half"], DOOR_TALL + 0.02
    h.wall((-pw, pw), (0.0, 3.2), (face, 0), STONE, "stone", [(x0 - 0.02, x1 + 0.02, 0.0, spring + half)], reveal=0.0)
    for way, facing in ((1, "east"), (-1, "west")):
        h.wall((way * pw, 0), (0.0, 3.2), (pback, face), STONE, "stone", facing=facing)
        corner_stones(h, way * pw, face, (-way, -1), (0.0, 2.9))
    h.hall(0.0, half, wall, c["hall"], 2.08 + 0.01, DOOR_THICK)
    with h._placed(0.0, face, "south"):
        h.arch((0, spring), half + 0.0, half + 0.24, -0.02, 0.11, CAP, "plaster", sides=9, blocks=0.03)
        h.arch((0, spring), half - 0.01, half + 0.22, -0.03, 0.08, STONE_DARK, "plaster", sides=8)
        h.plate([(-0.07, spring + half - 0.02), (0.07, spring + half - 0.02), (0.11, spring + half + 0.31), (-0.11, spring + half + 0.31)], 0.0, 0.15, CAP, "plaster", bevel=0.014)
        for sx in (-1, 1):
            h.span(tuple(sorted((sx * half, sx * (half + 0.24)))), (0.0, spring), (-0.03, 0.1), CAP, "plaster", bevel=0.014, drop="nb")
            h.span(tuple(sorted((sx * (half - 0.02), sx * (half + 0.28)))), (spring - 0.12, spring + 0.02), (-0.03, 0.13), CAP, "plaster", bevel=0.014, drop="n")
        n = 12
        h.plate([(half * math.cos(math.pi * k / n), spring + half * math.sin(math.pi * k / n)) for k in range(n + 1)], -0.03, -0.02, INDIGO_DARK, "plain")
        h.span((-half, half), (spring - 0.03, spring + 0.05), (-0.03, 0.05), LOG_DARK, "grain", drop="n")
        star(h, 0.0, spring + 0.3, -0.02, 0.25, STARLIGHT, 0.02, slot=GLOW, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.35))
        for a, r in ((38, 0.5), (142, 0.5), (18, 0.42), (162, 0.42), (90, 0.58)):
            star(h, r * math.cos(math.radians(a)), spring + r * math.sin(math.radians(a)) * 0.98, -0.02, 0.055, STARLIGHT, 0.012, slot=GLOW, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.35))
    # ---- its log gable, the name on the beam
    line = [(0.0, 4.72), (0.95, 3.88), (1.45, 3.5), (1.86, 3.3)]
    run = (1.3, wall + 0.5)
    for way in (1, -1):
        side = [(way * o, u) for o, u in line]
        h.slope(run, side, GREEN, "metal", 0.1, along="z", under=UNDER, lip=False, steps=1)
        seams(h, (2.0, run[1] - 0.02), 5, side, 0.1, shade(GREEN, 0.92), along="z", high=0.03)
        log_post(h, way * 1.62, wall + 0.24, (0.0, 3.26), 0.1)
        h.rod((way * 1.62, 2.7, wall + 0.24), (way * 1.1, 3.22, wall + 0.24), 0.05, LOG_DARK, "grain", sides=5)
        h.rod((way * 1.62, 3.32, pback), (way * 1.62, 3.32, wall + 0.36), 0.09, LOG, "grain", sides=6)
        h.rod((way * 1.7, 3.44, wall + 0.24), (0.0, 4.66, wall + 0.24), 0.065, LOG, "grain", sides=6)
    h.fascia(line, 0.12, run[1] - 0.03, run[1] + 0.035, LOG_DARK, low=0.07)
    metal_ridge(h, (1.4, run[1] + 0.03), 0.0, 4.72 + 0.155, shade(GREEN, 0.84), "z")
    h.wall((-1.5, 1.5), (3.2, 3.42), (face + 0.0, 0), LOG_GREY, "batten", gable=4.66)
    beam(h, (-1.9, 3.36, wall + 0.24), (1.9, 3.36, wall + 0.24), 0.105, LOG)
    with h.neon(STARLIGHT, 0.6):
        star(h, 0.0, 4.02, face + 0.02, 0.3, "bcd2ff", 0.03, bevel=0.03, paint="plain")
    with h.tilted(8, (0.0, 3.2, wall + 0.36)):
        h.sign("Star Dome", (0.0, 3.42, wall + 0.36), 2.44, 0.54, INDIGO, GOLD, BRASS, deep=0.07, size=0.45)
    # ---- the door, amber lanterns, two banners, the brass star chart
    doorstep(h, c, 3.94, 0.3)
    for way in (-1, 1):
        with h.neon(AMBER, 1.0):
            h.lathe((way * 1.02, 1.72, face + 0.2), [(0.045, 0), (0.07, 0.2)], "ffd79a", "plain", sides=6)
        h.lathe((way * 1.02, 1.92, face + 0.2), [(0.1, 0), (0.03, 0.09), (0.0, 0.14)], IRON, "metal", sides=6, soft=20)
        h.lathe((way * 1.02, 1.69, face + 0.2), [(0.03, 0), (0.06, 0.03)], IRON, "metal", sides=6, soft=20)
        h.rod((way * 1.02, 2.04, face), (way * 1.02, 2.04, face + 0.2), 0.014, IRON, "metal", sides=4)
        h.span((way * 1.02 - 0.04, way * 1.02 + 0.04), (1.86, 2.1), (face, face + 0.02), IRON, "metal", drop="n")
        h.lamp(way * 1.02, 1.8, face + 0.24, 1.25)
        bx = way * 1.24
        h.rod((bx - 0.24, 2.98, face + 0.09), (bx + 0.24, 2.98, face + 0.09), 0.02, BRASS, "metal", sides=5)
        h.plate([(bx - 0.19, 2.97), (bx + 0.19, 2.97), (bx + 0.19, 2.3), (bx, 2.14), (bx - 0.19, 2.3)], face + 0.075, face + 0.095, INDIGO, "plaster", back=True)
        star(h, bx, 2.66, face + 0.097, 0.13, GOLD, 0.01)
    # ---- what grows in the walled garden
    for x, z, r, kind in ((-3.45, 2.3, 0.4, "pink"), (3.45, 2.3, 0.4, "pink"), (-2.5, 2.65, 0.26, "hydrangea"), (2.5, 2.65, 0.26, "hydrangea"), (-3.6, 1.4, 0.24, "hydrangea"), (3.6, 1.4, 0.24, "hydrangea"),
                          (-3.3, -3.2, 0.42, "bush2"), (3.3, -3.2, 0.42, "pink"), (-2.5, -3.5, 0.24, "fern"), (2.5, -3.5, 0.24, "hydrangea"), (-3.72, -2.5, 0.2, "hydrangea"), (3.72, -2.5, 0.2, "fern"),
                          (-1.9, 2.75, 0.2, "fern"), (1.9, 2.75, 0.2, "fern")):
        h.bush((x, gh - 0.14, z), r, kind, "ffeefa" if kind == "pink" else "ffffff", cards=5)
    for a, b, line_, way in ((-pw - 0.2, -gx, gs + 0.05, 1), (pw + 0.3, gx, gs + 0.05, 1), (-gx, gx, gn - 0.03, -1)):
        h.tufts(tuple(sorted((a, b))), line_, along="x", way=way, kinds=("tuft", "fern", "daisy"), gap=0.42, size=(0.16, 0.26))
    for way in (1, -1):
        h.tufts((gn, gs), way * (gx + 0.03), along="z", way=way, kinds=("tuft", "fern"), gap=0.42, size=(0.16, 0.26))
    h.vine([(low_r * math.sin(math.radians(a)) + 0.0, 0.6 + 0.28 * k, cz + low_r * math.cos(math.radians(a)) + 0.05) for k, a in enumerate((60, 62, 60, 63, 64))], ("ivy", "ivy", "bush2"), (0.42, 0.24), facing=62, spread=0.12, gap=0.13)
    board_door(h, c, INDIGO, INDIGO_DARK, "hall", glass=(1.22, 1.88))
    h.part = DOOR
    star(h, 0.0, 0.74, wall + 0.012, 0.2, GOLD, 0.016)
    h.part = 0
    tint_glass(h, STARLIGHT)
    return h


def warm_panes(h: House, low: str = "e88a1c", high: str = "a85a14") -> None:
    """Lamplight in the windows at night, strongest low down: the shop's shelves of blue and violet jars go cold in the
    mountain's blue nights by the panes' own light alone. One more material ("Beam"), so only where it is needed."""
    corner, extra = 0, []
    for count, slot, owner in zip(h.faces, h.slots, h.owners):
        ring = range(corner, corner + count)
        corner += count
        if slot == GLOW and max((h.points[a] - h.points[b]).length for a, b in zip(ring, ring[1:])) > 0.12:
            extra.append((owner, [(h.points[i] + h.normals[i] * 0.004, h.normals[i], (h.uvs[i][1] * 2.0) % 1.0) for i in ring]))
    dim, strong = (tuple(int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)) for code in (high, low))
    for owner, ring in extra:
        for p, n, up in ring:
            h.points.append(p), h.normals.append(n), h.uvs.append((0.5, 0.5))
            h.colours.append(tuple(u + (v - u) * up for u, v in zip(strong, dim)))
        h.faces.append(len(ring)), h.slots.append(BEAM), h.owners.append(owner), h.hidden.append(False), h.neons.append(None)


def tint_glass(h: House, code: str) -> None:
    """All the glass in one colour, which DayCycle lights it with at night."""
    corner, tint = 0, tuple(int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    for count, slot in zip(h.faces, h.slots):
        if slot == GLOW:
            h.colours[corner:corner + count] = [tint] * count
        corner += count


BUILDERS = {"gap-shop": gap_shop, "star-dome": star_dome, "cloud-inn": cloud_inn, "ranger-post": ranger_post}


def settle(h: House, c: dict) -> list:
    """Pulls the leaves inside the footprint and up out of the ground; returns whatever else stands in a tamer's way outside it."""
    half_x, half_z = c["footprint"][0] / 2, c["footprint"][1] / 2
    corner, stray = 0, set()
    for count, slot in zip(h.faces, h.slots):
        for p in h.points[corner:corner + count]:
            if slot == LEAVES_SLOT:
                p.z = max(p.z, -0.04)
                if KERB - 0.02 < p.z < HEAD + 0.02:
                    p.x, p.y = min(max(p.x, -half_x), half_x), min(max(p.y, -half_z), half_z)
            elif KERB < p.z < HEAD and (abs(p.x) > half_x + GRACE or abs(p.y) > half_z + GRACE):
                stray.add((round(p.x, 2), round(p.z, 2), round(-p.y, 2)))
        corner += count
    return sorted(stray)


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
        c = contract(name)
        h = build()
        stray = settle(h, c)
        if stray:
            wrong.append("%s stands outside its footprint at %s" % (name, stray[:8]))
        lo, hi = h.bounds()
        print("BUILDING-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        total = h.export(a.out, name, (c["x0"], 0.0, c["wall"] - DOOR_THICK), samples=8 if a.quick else 64, size=512 if a.quick else 1024)
        if not BUDGET[0] <= total <= BUDGET[1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, BUDGET))
    if wrong:
        raise SystemExit("OVER BUDGET or footprint: " + "; ".join(wrong))


if __name__ == "__main__":
    main()
