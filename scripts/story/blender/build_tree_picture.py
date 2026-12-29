"""Paints the towns' tree picture, assets/story/plants/trees.png (tree_sheet.py: its tiles and barks), almost without
colour: warm grey-white leaves with cool shade, tinted by the plants' vertex colours in look_leaves_tinted.gdshader.

Run from the repo root in headless Blender (it has numpy; never a live window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_tree_picture.py -- --out assets/story/plants
Every random choice comes from a fixed seed, so a rebuild paints the same picture.
"""

import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tree_sheet  # noqa: E402
from plant_paint import CELL, bark, bough, dab, eased, frond, half_size, puff, soft_noise, tinted  # noqa: E402

LEAF = ((0.4, 0.4, 0.5), (0.78, 0.76, 0.75), (1.0, 0.99, 0.9))
NEEDLE = ((0.36, 0.42, 0.5), (0.7, 0.74, 0.74), (1.0, 1.0, 0.86))
PETAL = ((0.62, 0.55, 0.66), (0.9, 0.87, 0.9), (1.0, 1.0, 0.98))


def compound(rng) -> np.ndarray:
    """A puff of compound leaves (walnut, sumac, hickory): fronds of narrow paired leaflets hanging from the top."""
    tile = np.zeros((CELL, CELL, 4))
    fronds = []
    for k in range(19):
        a = k * 2.39996
        r = 0.3 * math.sqrt((k + 0.5) / 19)
        at = np.array([0.5 + r * math.cos(a), 0.46 + r * math.sin(a)])
        fronds.append((-float(np.linalg.norm(at - np.array([0.5, 0.3]))), at))
    for far, at in sorted(fronds, key=lambda item: item[0]):
        away = at - np.array([0.5, 0.26])
        way = math.atan2(away[1], away[0]) + rng.uniform(-0.35, 0.35)
        long = CELL * rng.uniform(0.27, 0.33)
        light = 0.52 - (at[1] - 0.46) * 0.95 + rng.uniform(-0.12, 0.12)
        root = at * CELL - np.array([math.cos(way), math.sin(way)]) * long * 0.5
        for j in range(7):
            t = 0.14 + 0.8 * j / 6
            p = root + np.array([math.cos(way), math.sin(way)]) * long * t
            for side in (-1, 1):
                dab(tile, tuple(p), way + side * 0.95, CELL * 0.1 * (1.0 - 0.35 * t), CELL * 0.036, LEAF, light + 0.12 * t + rng.uniform(-0.05, 0.05), vein=0.08)
        dab(tile, tuple(root + np.array([math.cos(way), math.sin(way)]) * long * 0.95), way, CELL * 0.08, CELL * 0.034, LEAF, light + 0.2, vein=0.08)
    return tile


def needles(rng) -> np.ndarray:
    """A pine's tuft: long needles bursting from many twig ends, the light ones on top."""
    tile = np.zeros((CELL, CELL, 4))
    spots = []
    for k in range(30):
        a = k * 2.39996
        r = 0.31 * math.sqrt((k + 0.5) / 30)
        spots.append(np.array([0.5 + r * math.cos(a) * 1.12, 0.52 + r * math.sin(a) * 0.85]))
    for at in sorted(spots, key=lambda p: -p[1]):
        for j in range(17):
            way = -math.pi / 2 + (j - 8) * 0.24 + rng.uniform(-0.1, 0.1)
            dab(tile, tuple(at * CELL), way, CELL * rng.uniform(0.11, 0.155), 7.5, NEEDLE,
                0.42 - (at[1] - 0.52) * 0.9 + 0.12 * math.cos(way + math.pi / 2) + rng.uniform(-0.1, 0.1), blunt=0.4, vein=0.0)
    return tile


def flower(tile: np.ndarray, at: tuple, size: float, light: float, turn: float) -> None:
    """One five-petalled flower with a small warm heart."""
    for petal in range(5):
        dab(tile, at, turn + petal * math.tau / 5, size * 0.52, size * 0.42, PETAL, light, blunt=0.5, drop=0.1, vein=0.05)
    dab(tile, (at[0] - size * 0.09, at[1]), 0.0, size * 0.18, size * 0.18, ((0.7, 0.6, 0.45), (0.95, 0.86, 0.6), (1, 0.97, 0.8)), 0.7, drop=0.0, vein=0.0)


def truss(rng) -> np.ndarray:
    """A rhododendron's flower head: a round ball of big flowers, light on top."""
    tile = np.zeros((CELL, CELL, 4))
    todo = []
    for k in range(24):
        a = k * 2.39996
        r = 0.3 * math.sqrt((k + 0.4) / 24)
        todo.append((-r, 0.5 + r * math.cos(a), 0.5 + r * math.sin(a) * 0.94))
    for _r, x, y in sorted(todo):
        flower(tile, (x * CELL, y * CELL), CELL * rng.uniform(0.19, 0.23), 0.66 - (y - 0.5) * 1.1 + rng.uniform(-0.07, 0.07), rng.uniform(0, math.tau))
    return tile


def blossom_cloud(rng) -> np.ndarray:
    """A spray of blossom (dogwood, redbud, azalea): seven round clumps of flowers, each light on top, over a full bed of petals."""
    tile = np.zeros((CELL, CELL, 4))
    for k in range(60):
        a, r = k * 2.39996, 0.3 * math.sqrt((k + 0.4) / 60)
        dab(tile, ((0.5 + r * math.cos(a)) * CELL, (0.53 + r * math.sin(a)) * CELL), rng.uniform(0, math.tau), CELL * 0.13, CELL * 0.1, PETAL, 0.12, blunt=0.5, drop=0.05, vein=0.0)
    clumps = [(0.5, 0.26, 0.15), (0.28, 0.38, 0.14), (0.73, 0.4, 0.14), (0.5, 0.52, 0.16), (0.25, 0.64, 0.13), (0.75, 0.66, 0.13), (0.5, 0.78, 0.13)]
    for x, y, wide in clumps:
        todo = []
        for k in range(13):
            a = k * 2.39996 + rng.uniform(-0.2, 0.2)
            r = wide * math.sqrt((k + 0.3) / 13)
            todo.append((-r, x + r * math.cos(a), y + r * math.sin(a) * 0.92))
        for _r, fx, fy in sorted(todo):
            flower(tile, (fx * CELL, fy * CELL), CELL * rng.uniform(0.115, 0.15), 0.74 - (fy - y) * 2.6 - (y - 0.5) * 0.5 + rng.uniform(-0.07, 0.07), rng.uniform(0, math.tau))
    return tile


def fir_bough(rng, lift: float) -> np.ndarray:
    """A fir's bough from above: a stem from the tile's foot to its pointed top, stiff side twigs combed forward, thick with short
    needles, light new growth at each tip; every other twig is short, so the bough's edge is deeply toothed."""
    tile = np.zeros((CELL, CELL, 4))
    dab(tile, (CELL * 0.5, CELL * 0.99), -math.pi / 2, CELL * 0.9, 13, ((0.3, 0.26, 0.24), (0.45, 0.4, 0.36), (0.6, 0.55, 0.5)), 0.4, blunt=0.3, vein=0.0)
    for k in range(12):
        t = k / 11
        for side in (-1, 1):
            p = np.array([CELL * 0.5, CELL * (0.95 - 0.8 * t)])
            long = CELL * (0.46 * (1.0 - t) ** 0.8 + 0.04) * rng.uniform(0.92, 1.06) * (0.7 if k == 0 else 1.0) * (0.66 if (k + (side > 0)) % 2 else 1.0)
            way = -math.pi / 2 + side * (1.0 - 0.3 * t + lift) + rng.uniform(-0.07, 0.07)
            steps = max(int(long / 11), 3)
            for s in range(steps):
                share = s / (steps - 1)
                bend = way - side * 0.22 * share
                for lean in (-0.62, 0.62, 0.0):
                    dab(tile, tuple(p), bend + lean + rng.uniform(-0.12, 0.12), 32 * (1.0 - 0.3 * share), 9.5, NEEDLE,
                        0.08 + 0.62 * share + 0.12 * t + (0.08 if lean == 0.0 else 0.0) + rng.uniform(-0.09, 0.09), blunt=0.42, vein=0.0)
                p += np.array([math.cos(bend), math.sin(bend)]) * long / steps
    return tile


def patchy(rng, h: int, w: int) -> np.ndarray:
    """A sycamore's bark, along x: pale, shedding in darker patches with crisp edges."""
    n, n2 = soft_noise(rng, h, w, 46, 34), soft_noise(rng, h, w, 34, 26)
    v = 0.95 + 0.04 * soft_noise(rng, h, w, 30, 10)
    for field, low, tone in ((n, 0.28, 0.72), (-n, 0.42, 0.66), (n2, 0.5, 0.52)):
        inside = eased(low, low + 0.05, field)
        v = (v * (1 - inside) + tone * inside) * (1 - 0.2 * np.exp(-(((field - low + 0.02) / 0.035) ** 2)))
    return tinted(v, 0.6 * n)


def smooth(rng, h: int, w: int) -> np.ndarray:
    """Smooth young bark along x, with short pale scars across it."""
    v = 0.8 + 0.07 * soft_noise(rng, h, w, 90, 12) - 0.22 * eased(0.45, 0.8, soft_noise(rng, h, w, 5, 22)) + 0.12 * eased(0.5, 0.8, soft_noise(rng, h, w, 6, 18))
    return tinted(v, 0.5 * soft_noise(rng, h, w, 80, 30))


def plates(rng, h: int, w: int) -> np.ndarray:
    """A pine's bark along x: long scaly plates with dark seams between."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    y += 4.0 * soft_noise(rng, h, w, 50, 20)
    x += 6.0 * soft_noise(rng, h, w, 40, 16)
    near, second, tone = np.full((h, w), 1e9), np.full((h, w), 1e9), np.zeros((h, w))
    for _ in range(w * h // 520):
        px, py, t = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(-1, 1)
        d = np.hypot(((x - px + w / 2) % w - w / 2) * 0.36, (y - py + h / 2) % h - h / 2)
        tone = np.where(d < near, t, tone)
        near, second = np.minimum(near, d), np.where(d < near, near, np.minimum(second, d))
    seam = np.exp(-(((second - near) / 1.9) ** 2))
    v = 0.84 + 0.09 * tone - 0.42 * seam + 0.04 * soft_noise(rng, h, w, 14, 4)
    return tinted(v, 0.8 * tone)


def main() -> None:
    out = sys.argv[sys.argv.index("--out") + 1]
    rng = np.random.default_rng(1228)
    tiles = {
        "lobed-a": puff(rng, LEAF, 84, (0.12, 0.18), lobes=0.3, thin=0.86, reach=0.39), "lobed-b": puff(rng, LEAF, 70, (0.13, 0.2), lobes=0.3, thin=0.86, reach=0.4),
        "round-a": puff(rng, LEAF, 104, (0.1, 0.145), thin=0.66, reach=0.4), "round-b": puff(rng, LEAF, 88, (0.11, 0.16), thin=0.62, reach=0.4),
        "leaflet": compound(rng), "bough-a": fir_bough(rng, 0.0), "bough-b": fir_bough(rng, 0.16), "needles": needles(rng),
        "rhodo": puff(rng, LEAF, 46, (0.21, 0.3), thin=0.34), "truss": truss(rng), "blossom": blossom_cloud(rng), "frond": frond(rng, LEAF),
    }
    size, half = tree_sheet.SIZE, CELL // 2
    sheet = np.zeros((size, size, 4))
    for name, (col, row) in tree_sheet.CELLS.items():
        small = half_size(tiles[name])
        sheet[row * half:(row + 1) * half, col * half:(col + 1) * half] = small
        print("TREES tile %s cover %.2f" % (name, small[..., 3].mean()))
    painted = {"ridged": bark, "patchy": patchy, "smooth": smooth, "plates": plates}
    for name, (top, high) in tree_sheet.BARKS.items():
        sheet[top:top + high, :, :3] = painted[name](rng, high, size)
        sheet[top:top + high, :, 3] = 1.0
    os.makedirs(out, exist_ok=True)
    img = bpy.data.images.new("trees", size, size, alpha=True)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(np.clip(sheet, 0.0, 1.0).astype(np.float32)[::-1].ravel())  # Blender's rows run bottom up
    img.filepath_raw = os.path.join(out, "trees.png")
    img.file_format = "PNG"
    img.save()


if __name__ == "__main__":
    main()
