"""Builds the wild balds' three buildings that nobody enters out of house_kit's painted parts, as
assets/story/places/starfall-summit/<name>.glb with <name>-light.png and <name>-night.png: the Star Lookout tower, the old
hotel's ruins and the trail shelter. Their logs, stones and colours are build_houses.py's.

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/starfall-summit/blender/build_marks.py --out assets/story/places/starfall-summit \\
      [--only star-lookout] [--quick]
then blender/imports.sh.
"""

import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_houses import (AMBER, BRASS, CAP, CHINK, CREAM, GOLD, GREEN, INDIGO, INDIGO_DARK, IRON, LOG, LOG_DARK, LOG_GREY, RED, RED_DARK, ROPE,  # noqa: E402, F401
                          STONE, STONE_DARK, UNDER, beam, lantern, log_post, log_wall, sawn_end, seams, slate, star, stone_block)
from house_kit import House, at, fresh, shade  # noqa: E402

## Each one's triangles, and how far it may reach from its middle (x, z).
MARKS = {"star-lookout": ((1500, 4500), (1.95, 2.1)), "cloudtop-ruins": ((800, 3500), (3.1, 2.7)), "trail-shelter": ((1000, 3500), (2.65, 2.25))}


# ---------------------------------------------------------------- the Star Lookout
def star_lookout() -> House:
    """A fire tower of round logs on stone feet, stairs zigzagging up inside, a boarded cab lit on all four sides under a red
    shingle roof, a telescope out of its window and a gold star on its peak."""
    h = House("StarLookout", seed=32)
    cab = 6.8

    def out(y: float) -> float:
        return 1.3 - 0.36 * (y - 0.3) / (cab - 0.3)
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        stone_block(h, (sx * 1.3 - 0.25, sx * 1.3 + 0.25), (0.0, 0.34), (sz * 1.3 - 0.25, sz * 1.3 + 0.25))
        h.span((sx * 1.3 - 0.2, sx * 1.3 + 0.2), (0.33, 0.4), (sz * 1.3 - 0.2, sz * 1.3 + 0.2), CAP, "plaster", bevel=0.02, drop="b")
        h.rod((sx * 1.3, 0.36, sz * 1.3), (sx * out(cab), cab, sz * out(cab)), 0.115, shade(LOG, h.rng.uniform(0.92, 1.06)), "grain", sides=8)
    for k in range(3):
        y0, y1 = 0.62 + k * 2.06, 0.62 + (k + 1) * 2.06
        a, b = out(y0), out(y1)
        for f in range(4):
            with h.turned(90 * f):
                h.rod((-a, y0, a), (b, y1, b), 0.05, LOG_DARK, "grain", sides=5)
                h.rod((a, y0, a - 0.07), (-b, y1, b - 0.07), 0.05, LOG_DARK, "grain", sides=5)
                h.rod((-b - 0.14, y1, b), (b + 0.14, y1, b), 0.062, LOG, "grain", sides=6)
    # ---- the stairs, off a stone step
    stone_block(h, (-0.5, 0.5), (0.0, 0.2), (-1.12, -0.52), drop="b")
    h.span((-0.54, 0.54), (0.19, 0.27), (-1.16, -0.5), CAP, "plaster", bevel=0.02, drop="b")
    for k in range(3):
        y0 = 0.3 + k * 2.15
        z_a, z_b = (-0.7, 0.7) if k % 2 == 0 else (0.7, -0.7)
        for i in range(8):
            z = z_a + (z_b - z_a) * i / 8
            h.span((-0.34, 0.34), (y0 + i * 0.25, y0 + i * 0.25 + 0.05), (z - 0.12, z + 0.12), shade(LOG_GREY, h.rng.uniform(0.9, 1.1)), "grain")
        for x in (-0.36, 0.36):
            h.rod((x, y0 - 0.02, z_a), (x, y0 + 2.0, z_b), 0.05, LOG_DARK, "grain", square=True, wide=0.025)
        h.rod((0.4, y0 + 0.86, z_a), (0.4, y0 + 2.86, z_b), 0.028, LOG, "grain", sides=5)
        h.span((-0.46, 0.46), (y0 + 2.0, y0 + 2.07), (z_b - 0.35, z_b + 0.35), LOG_GREY, "grain")
    # ---- the deck and its rail
    r, n = 1.42, 11
    for x in (-0.95, 0.95):
        h.rod((x, cab - 0.03, -r - 0.05), (x, cab - 0.03, r + 0.05), 0.085, LOG, "grain", sides=6)
        for z in (-r - 0.05, r + 0.05):
            sawn_end(h, (x, cab - 0.03, z), (x, cab - 0.03, 0.0), 0.075)
    for k in range(n):
        a = -r + 2 * r * k / n
        h.span((a + 0.006, a + 2 * r / n - 0.006), (cab + 0.05, cab + 0.11), (-r, r), shade(LOG_GREY, h.rng.uniform(0.88, 1.08)), "grain", along=at(0, 0, 1))
    floor, q = cab + 0.11, 0.94
    for f in range(4):
        with h.turned(90 * f):
            h.lathe((r - 0.05, floor - 0.02, r - 0.05), [(0.055, 0), (0.05, 0.72), (0.0, 0.77)], LOG, "grain", sides=6)
            h.rod((-r + 0.05, floor + 0.62, r - 0.05), (r - 0.05, floor + 0.62, r - 0.05), 0.038, LOG, "grain", sides=5)
            for a, b in ((-r + 0.05, -r * 0.33), (-r * 0.33, r * 0.33), (r * 0.33, r - 0.05)):
                h.rod((a, floor + 0.04, r - 0.05), (b, floor + 0.6, r - 0.05), 0.022, LOG_DARK, "grain", sides=4)
                h.rod((b, floor + 0.04, r - 0.07), (a, floor + 0.6, r - 0.07), 0.022, LOG_DARK, "grain", sides=4)
    # ---- the cab
    low, high = floor + 0.78, floor + 1.72
    kinds = ("hall", "books", "lamp", "hall")
    for f, facing in enumerate(("south", "east", "north", "west")):
        run, place = ((-q, q), q) if facing in ("south", "east") else ((-q, q), -q)
        if facing in ("south", "north"):
            h.wall(run, (floor, low), (place, 0), LOG_GREY, "batten", facing=facing)
        else:
            h.wall((place, 0), (floor, low), run, LOG_GREY, "batten", facing=facing)
        with h._placed(0.0, place, facing):
            h.span((-q - 0.05, q + 0.05), (low - 0.05, low + 0.03), (-0.06, 0.09), CREAM, "trim", bevel=0.012, drop="n")
            h.span((-q - 0.03, q + 0.03), (high, high + 0.16), (-0.06, 0.05), CREAM, "trim", drop="n")
            for k in range(3):
                x = -0.56 + 0.56 * k
                h._pane((x - 0.25, x + 0.25), (low + 0.03, high), -0.05, kinds[(f + k) % 4])
                h.span((x - 0.25, x + 0.25), ((low + high) / 2 - 0.012, (low + high) / 2 + 0.014), (-0.05, -0.02), CREAM, drop="new")
            for x in (-0.28, 0.28):
                h.span((x - 0.035, x + 0.035), (low + 0.03, high), (-0.06, 0.02), CREAM, drop="ntb")
            h.span((q - 0.13, q + 0.035), (floor, high), (-0.13, 0.035), CREAM, "trim", bevel=0.012, drop="tb")
    top = high + 0.1
    h.lathe((0.0, top, 0.0), [(1.98, 0.0), (1.98, 0.06)], RED_DARK, "grain", sides=4, soft=10)
    h.lathe((0.0, top + 0.05, 0.0), [(1.96, 0.0), (1.5, 0.2), (0.8, 0.68), (0.07, 1.3)], RED, "shingle", sides=4, soft=10)
    for f in range(4):                                                   # hips
        a = math.radians(45 + 90 * f)
        line = [(1.97, 0.07), (1.5, 0.22), (0.8, 0.7), (0.07, 1.32)]
        for (r0, u0), (r1, u1) in zip(line, line[1:]):
            h.rod((math.sin(a) * r0, top + u0, math.cos(a) * r0), (math.sin(a) * r1, top + u1, math.cos(a) * r1), 0.035, RED_DARK, "grain", sides=4)
    peak = top + 1.32
    h.lathe((0.0, peak, 0.0), [(0.08, -0.05), (0.08, 0.04), (0.02, 0.08), (0.018, 0.52)], IRON, "metal", sides=6)
    star(h, 0.0, peak + 0.58, -0.012, 0.2, GOLD, 0.024)
    star(h, 0.0, peak + 0.58, -0.012, 0.2, GOLD, -0.001)
    # ---- the name, a telescope, a lantern
    h.sign("Lookout", (0.0, floor + 0.36, r - 0.03), 1.5, 0.42, CREAM, RED, LOG_DARK, deep=0.05, size=0.32)
    for p0, p1, rad, code in ((0.0, 0.62, 0.085, INDIGO), (0.6, 0.72, 0.11, BRASS)):
        way = (0.42, 0.36, 0.83)
        base = (0.5, low + 0.42, q - 0.06)
        h.rod(tuple(b + w * p0 for b, w in zip(base, way)), tuple(b + w * p1 for b, w in zip(base, way)), rad, code, "metal", sides=9)
    lantern(h, -0.82, floor + 0.58, q + 0.0, 0.9)
    return h


# ---------------------------------------------------------------- the old hotel's ruins
def cloudtop_ruins() -> House:
    """What the mountain left of the old hotel: broken footings of field stone, ferns and rhododendron moved in, a lone
    chimney with its hearth, steps up to nothing and a marker stone."""
    h = House("CloudtopRuins", seed=33)
    runs = [((-1.3, 0.0), (-2.2, -2.2), 0.36), ((0.6, 2.7), (-2.2, -2.2), 0.85), ((2.7, 2.7), (-2.2, 0.4), 0.55), ((2.7, 2.7), (1.2, 2.2), 0.3),
            ((-0.8, 2.7), (2.2, 2.2), 0.42), ((-2.7, -2.7), (-2.38, 2.2), 0.75)]
    for (x0, x1), (z0, z1), tall in runs:
        long = max(abs(x1 - x0), abs(z1 - z0))
        n = max(round(long / 0.7), 1)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            high = tall * h.rng.uniform(0.5, 1.15)
            xa, xb, za, zb = x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1, z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
            wide = 0.2 + 0.001 * i
            xs, zs = (min(xa, xb) - wide, max(xa, xb) + wide), (min(za, zb) - wide, max(za, zb) + wide)
            if abs(x1 - x0) > abs(z1 - z0):
                xs = (min(xa, xb) - 0.02, max(xa, xb) + 0.02)
            else:
                zs = (min(za, zb) - 0.02, max(za, zb) + 0.02)
            h.span(xs, (0.0, high), zs, shade(STONE, h.rng.uniform(0.92, 1.06)), "stone", bevel=0.05, drop="b", origin=0.0, ends="stone")
            if h.rng.random() < 0.6:
                h.leaf("moss", ((xa + xb) / 2, high + 0.02, (za + zb) / 2), 0.5, 0.42, h.rng.uniform(0, 180), 84)
    for _ in range(8):                                                   # fallen stones
        x, z, s = h.rng.uniform(-2.2, 2.2), h.rng.uniform(-1.7, 1.5), h.rng.uniform(0.14, 0.26)
        with h.turned(h.rng.uniform(0, 90), x, z):
            h.span((x - s, x + s), (0.0, s * 1.1), (z - s * 0.7, z + s * 0.7), shade(CAP, h.rng.uniform(0.8, 1.05)), "plaster", bevel=0.05, drop="b")
    # ---- the chimney
    stone_block(h, (-2.42, -1.38), (0.0, 1.6), (-2.28, -1.5), drop="b")
    h.span((-2.46, -1.34), (1.58, 1.68), (-2.32, -1.46), CAP, "plaster", bevel=0.025)
    stone_block(h, (-2.28, -1.52), (1.66, 4.1), (-2.24, -1.6), drop="b")
    slate(h, (-2.36, -1.44), (4.08, 4.2), (-2.32, -1.52))
    for x0, x1, high in ((-2.24, -2.02, 4.42), (-1.8, -1.56, 4.34)):
        h.span((x0, x1), (4.18, high), (-2.2, -1.72), STONE_DARK, "plaster", bevel=0.04, drop="b")
    with h._placed(-1.9, -1.5, "south"):
        n = 8
        h.plate([(-0.3, 0.02), (0.3, 0.02), *[(0.3 * math.cos(math.pi * k / n), 0.62 + 0.3 * math.sin(math.pi * k / n)) for k in range(n + 1)]], 0.0, 0.006, "231c1a", "plain")
        h.arch((0, 0.62), 0.29, 0.45, 0.0, 0.07, CAP, "plaster", sides=7, blocks=0.05)
        for sx in (-1, 1):
            h.span(tuple(sorted((sx * 0.29, sx * 0.45))), (0.0, 0.62), (0.0, 0.07), shade(CAP, 0.92), "plaster", bevel=0.014, drop="nb")
        h.span((-0.62, 0.62), (1.14, 1.28), (0.0, 0.17), LOG_DARK, "grain", bevel=0.018, drop="n")
    h.vine([(-2.2, 0.1, -1.49), (-2.24, 1.0, -1.49), (-2.1, 1.75, -1.55), (-2.15, 2.6, -1.59), (-1.95, 3.4, -1.59)], ("ivy", "ivy", "bush2"), (0.5, 0.26), spread=0.12, gap=0.15)
    # ---- the steps, the marker
    for k in range(4):
        h.span((-0.62 + 0.01 * k, 0.62 - 0.01 * k), (0.2 * k, 0.2 * (k + 1)), (1.24, 2.52 - 0.32 * k), shade(CAP, h.rng.uniform(0.88, 1.06)), "plaster", bevel=0.026, drop="b")
    h.leaf("moss", (-0.36, 0.415, 2.0), 0.4, 0.3, 20, 86)
    h.plate([(1.36, 0.0), (2.34, 0.0), (2.32, 0.78), (2.1, 0.94), (1.6, 0.95), (1.38, 0.76)], 0.88, 1.15, CAP, "plaster", bevel=0.025, back=True)
    h.words("Old Hotel", (1.85, 0.66, 1.15), 0.2, INDIGO_DARK, 0.84)
    h.words("It stood here long ago.", (1.85, 0.4, 1.15), 0.085, "3c4660", 0.84)
    for p, q in (((1.56, 0.94), (1.68, 0.8)), ((1.68, 0.8), (1.6, 0.52)), ((1.6, 0.52), (1.7, 0.24))):
        h.rod((*p, 1.146), (*q, 1.146), 0.008, "5a6478", "plain", sides=4)
    # ---- what grows there: three orange lilies among the ferns, a hidden treat
    for i, (x, z) in enumerate(((0.8, -1.2), (1.1, -0.9), (0.5, -0.7))):
        up = 0.52 + 0.08 * i
        h.rod((x, 0.0, z), (x, up, z), 0.013, "4e7a3c", sides=3)
        for a in (0.4, 2.5, 4.6):
            tip = (x + math.cos(a) * 0.1, up - 0.03, z + math.sin(a) * 0.1)
            h.rod((x, up, z), tip, 0.01, "4e7a3c", sides=3)
            h.lathe((tip[0], tip[1] - 0.12, tip[2]), [(0.06, 0.0), (0.035, 0.05), (0.0, 0.12)], "f08a3a", "plain", sides=6, soft=70)
        h.leaf("tuft", (x, 0.12, z), 0.3, 0.26, 40 * i)
    for x, z, size, kind in ((-2.1, 1.7, 0.34, "pink"), (2.25, -1.7, 0.3, "pink"), (1.7, 1.75, 0.22, "fern"), (-1.2, -1.8, 0.22, "fern"), (-0.2, -0.3, 0.2, "fern"), (2.2, 0.2, 0.2, "bush2")):
        h.bush((x, -0.02, z), size, kind, "f4b6e6" if kind == "pink" else "ffffff", cards=5)
    h.tufts((-2.6, 2.6), 2.45, gap=0.45, kinds=("tuft", "fern", "daisy"), size=(0.18, 0.3))
    h.tufts((-2.2, 2.4), -1.95, gap=0.5, size=(0.18, 0.3))
    h.tufts((-2.0, 2.0), -2.47, way=-1.0, gap=0.5, size=(0.18, 0.3))
    return h


# ---------------------------------------------------------------- the trail shelter (open side east)
def trail_shelter() -> House:
    """Three walls of round logs on a stone foot, a green metal roof rising to its open side, a bench, a line with a sock and a
    mug, a lantern left burning."""
    h = House("TrailShelter", seed=34)
    hx, hz, base, pitch, rows = 1.86, 1.46, 0.32, 0.26, 6
    top = base + rows * pitch                                            # 1.88
    for facing, x, z in (("south", (-hx - 0.12, hx + 0.12), (hz + 0.12, 0)), ("north", (-hx - 0.12, hx + 0.12), (-hz - 0.12, 0)), ("east", (hx + 0.12, 0), (-hz - 0.12, hz + 0.12)), ("west", (-hx - 0.12, 0), (-hz - 0.12, hz + 0.12))):
        h.wall(x, (0.0, base), z, STONE, "stone", facing=facing)
    h.span((-hx - 0.12, hx + 0.12), (base - 0.01, base + 0.02), (-hz - 0.12, hz + 0.12), CAP, "plaster", drop="nsewb")
    n = 9
    for k in range(n):                                                   # the floor boards
        z0 = -hz + 0.1 + (2 * hz - 0.2) * k / n
        h.span((-hx + 0.1, hx + 0.06), (base, base + 0.06), (z0 + 0.005, z0 + (2 * hz - 0.2) / n - 0.005), shade(LOG_GREY, h.rng.uniform(0.88, 1.08)), "grain", drop="bw")
    log_wall(h, (-hz, hz), base + pitch / 2, rows, -hx, "west", code=LOG_GREY, pitch=pitch)
    log_wall(h, (-hx, hx - 0.25), base, rows, hz, "south", code=LOG, pitch=pitch, top=top, stubs=(-1,))
    log_wall(h, (-hx, hx - 0.25), base, rows, -hz, "north", code=LOG, pitch=pitch, top=top, stubs=(-1,))
    log_wall(h, (-hz + 0.08, hz - 0.08), base + pitch / 2, rows, -hx + 0.1, "east", code=LOG_GREY, pitch=pitch, stick=0.0)
    log_wall(h, (-hx + 0.08, hx - 0.25), base, rows, hz - 0.1, "north", code=LOG, pitch=pitch, stick=0.0)
    log_wall(h, (-hx + 0.08, hx - 0.25), base, rows, -hz + 0.1, "south", code=LOG, pitch=pitch, stick=0.0)
    # ---- the roof, low behind and high in front, boards under its slope
    x0, x1, u0, u1 = -hx - 0.44, hx + 0.62, 2.04, 3.0

    def under(x: float) -> float:
        return u0 + (u1 - u0) * (x - x0) / (x1 - x0)
    for z in (-hz, hz):
        h.plate([(-hx, top - 0.02), (hx - 0.2, top - 0.02), (hx - 0.2, under(hx - 0.2)), (-hx, under(-hx))], z - 0.05, z + 0.05, LOG_GREY, "batten", back=True)
        beam(h, (-hx - 0.36, under(-hx - 0.36) - 0.06, z), (hx + 0.5, under(hx + 0.5) - 0.06, z), 0.075, LOG)
        h.span((hx - 0.28, hx - 0.22), (base, top), (z - 0.135, z + 0.135), LOG_DARK, "grain")
    for z in (-hz + 0.0, hz - 0.0):
        log_post(h, hx - 0.06, z, (base, under(hx) - 0.1), 0.1, stone=False)
    beam(h, (hx - 0.06, under(hx) - 0.16, -hz - 0.24), (hx - 0.06, under(hx) - 0.16, hz + 0.24), 0.09, LOG)
    line = [(x1, u1), (0.4, under(0.4)), (x0, u0)]
    run = (-hz - 0.36, hz + 0.36)
    h.slope(run, line, GREEN, "metal", 0.09, along="z", under=UNDER, lip=False, steps=2)
    seams(h, run, 8, line, 0.09, shade(GREEN, 0.92), along="z", high=0.03)
    h.span((x1 - 0.02, x1 + 0.03), (u1 - 0.05, u1 + 0.12), run, LOG_DARK, "grain", bevel=0.01)
    # ---- inside
    h.span((-hx + 0.22, -hx + 0.66), (0.72, 0.79), (-hz + 0.3, hz - 0.3), LOG, "grain", bevel=0.014)
    for z in (-hz + 0.45, 0.0, hz - 0.45):
        h.lathe((-hx + 0.46, base + 0.05, z), [(0.09, 0.0), (0.09, 0.36)], LOG_DARK, "grain", sides=7)
    h.lathe((-hx + 0.45, 0.9, -0.72), [(0.0, 0.0), (0.11, 0.004), (0.11, 0.42), (0.0, 0.424)], "4f8fc4", "plaster", sides=9, axis="south", soft=35)
    h.lathe((-hx + 0.45, 0.9, -0.64), [(0.116, 0.0), (0.116, 0.03)], CREAM, "plaster", sides=9, axis="south")
    h.lathe((-hx + 0.45, 0.9, -0.42), [(0.116, 0.0), (0.116, 0.03)], CREAM, "plaster", sides=9, axis="south")
    zl = -hz + 0.34
    h.rod((-hx + 0.2, 1.96, zl), (hx - 0.1, 2.2, zl), 0.01, ROPE, "plain", sides=3)
    h.plate([(-0.02, 2.06), (0.13, 2.08), (0.13, 1.84), (0.24, 1.83), (0.24, 1.74), (0.02, 1.74), (-0.02, 1.78)], zl - 0.02, zl + 0.02, RED, "plaster", back=True)
    h.span((-0.022, 0.132), (2.0, 2.04), (zl - 0.022, zl + 0.022), CREAM, "plaster")
    h.lathe((0.8, 1.9, zl), [(0.05, 0.0), (0.06, 0.02), (0.06, 0.13), (0.05, 0.13), (0.045, 0.03)], "5b8fd6", "metal", sides=8, soft=35)
    h.rod((0.8, 2.02, zl), (0.8, 2.13, zl), 0.008, IRON, "metal", sides=3)
    with h._placed(0.0, -hx + 0.2, "east"):                              # a map of the trail on the back wall
        h.sign("Trail", (0.35, 1.52, 0.0), 0.72, 0.46, CREAM, GREEN, LOG_DARK, deep=0.03, size=0.16)
        lantern(h, -0.45, 1.6, -0.02, 1.15)
    with h._placed(0.0, hx + 0.05, "east"):
        h.sign("Rest here.", (0.0, under(hx) - 0.2, 0.0), 1.5, 0.34, CREAM, GREEN, LOG_DARK, deep=0.05, size=0.25)
    for way in (-1, 1):
        h.tufts((-hx, hx - 0.3), way * (hz + 0.16), way=way, kinds=("tuft", "fern"), gap=0.36, size=(0.18, 0.3))
    h.tufts((-hz, hz), -hx - 0.16, along="z", way=-1, kinds=("tuft", "fern"), gap=0.36, size=(0.18, 0.3))
    h.bush((-hx - 0.16, -0.02, 0.9), 0.24, "pink", "f4b6e6", cards=4, half="e")
    h.bush((-0.9, -0.02, hz + 0.16), 0.2, "bush2", cards=4, half="n")
    return h


BUILDERS = {"star-lookout": star_lookout, "cloudtop-ruins": cloudtop_ruins, "trail-shelter": trail_shelter}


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
        h = build()
        for q in h.points:
            q.z = max(q.z, -0.04)
        budget, reach = MARKS[name]
        lo, hi = h.bounds()
        print("MARK-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        if max(-lo[0], hi[0]) > reach[0] or max(-lo[2], hi[2]) > reach[1]:
            wrong.append("%s reaches too far" % name)
        total = h.export(a.out, name, samples=8 if a.quick else 64, size=512)
        if not budget[0] <= total <= budget[1]:
            wrong.append("%s has %d triangles, outside %s" % (name, total, budget))
    if wrong:
        raise SystemExit("OVER BUDGET or reach: " + "; ".join(wrong))


if __name__ == "__main__":
    main()
