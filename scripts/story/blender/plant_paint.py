"""The brushes the towns' leaf pictures share (Shellport's build_paint.py, build_tree_picture.py here): one painted
leaf, puffs of leaves, boughs, blossom, a frond, bark, all in numpy. A tile is CELL px square, RGBA, row 0 at its
top, painted at twice its size in the picture and shrunk (half_size), so every edge is smooth."""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 3, "assets", "story", "places", "shellport", "blender")))
from paint_kit import eased, soft_noise, tinted  # noqa: E402

CELL = 512


def bark(rng, h: int, w: int) -> np.ndarray:
    """Bark along x: ridges that run together and part, dark cracks between."""
    y = np.arange(h)[:, None].astype(float)
    warp = 3.4 * soft_noise(rng, h, w, 60, 16)
    ridge = np.sin((y / h * 9.0 + warp * 0.35) * math.tau)
    broken = eased(-0.5, 0.4, soft_noise(rng, h, w, 34, 9))
    crack = eased(0.45, 1.0, -ridge) * broken
    v = 0.9 + 0.07 * ridge - 0.38 * crack + 0.05 * soft_noise(rng, h, w, 40, 14)
    return tinted(v, 0.7 * soft_noise(rng, h, w, 90, 30) + 0.4 * crack)


def ramp(three: tuple, k: np.ndarray) -> np.ndarray:
    k = np.clip(k, 0.0, 1.0)[..., None]
    a, b, c = (np.array(t) for t in three)
    return np.where(k < 0.5, a + (b - a) * k * 2.0, b + (c - b) * (k * 2.0 - 1.0))


def dab(tile: np.ndarray, base: tuple, turn: float, length: float, wide: float, three: tuple, light: float, lobes: float = 0.0,
        blunt: float = 0.7, drop: float = 0.05, vein: float = 0.16) -> None:
    """One leaf (or petal) painted onto `tile` (row 0 at the top) from `base` (px) towards `turn` (0 right, up
    is -pi/2), darkening what lies under it; `lobes` cuts its edge like a sycamore's leaf."""
    reach = int(length * 1.2 + wide) + 8
    h, w = tile.shape[:2]
    x0, x1 = max(int(base[0]) - reach, 0), min(int(base[0]) + reach, w)
    y0, y1 = max(int(base[1]) - reach, 0), min(int(base[1]) + reach, h)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
    part = tile[y0:y1, x0:x1]
    d = (math.cos(turn), math.sin(turn))

    def shape(grow: float, down: float) -> tuple:
        px, py = xx - base[0], yy - base[1] - down
        t = ((px * d[0] + py * d[1]) / length - 0.5) / grow + 0.5
        across = (-px * d[1] + py * d[0]) / grow
        half = wide * 0.5 * np.sin(np.clip(t, 0, 1) ** 0.85 * np.pi) ** blunt
        if lobes:
            half = half * (1.0 - lobes * (0.5 + 0.5 * np.cos(np.clip(t, 0, 1) * math.tau * 2.6)))
        return t, across, np.maximum(half, 1e-3), (t > 0) & (t < 1) & (np.abs(across) < half)

    for grow, dim in ((1.35, 0.93), (1.22, 0.9), (1.1, 0.86)):
        under = shape(grow, drop * length)[3]
        part[under & (part[..., 3] > 0.5), :3] *= dim
    t, across, half, inside = shape(1.0, 0.0)
    rim = np.clip(1.0 - np.abs(across) / half, 0, 1)
    k = light + 0.4 * (t - 0.45) + 0.09 * np.sign(across) * (1 if d[0] > 0 else -1)
    k = k + vein * np.exp(-((across / max(wide * 0.05, 1.2)) ** 2)) * (t > 0.05) * (t < 0.9) - 0.13 * np.exp(-rim * 8.0)
    part[inside, :3] = ramp(three, k)[inside]
    part[inside, 3] = 1.0


def puff(rng, three: tuple, leaves: int, size: tuple, lobes: float = 0.0, thin: float = 0.55, reach: float = 0.37) -> np.ndarray:
    """A round puff of overlapping leaves hanging away from its top, lighter towards the sky."""
    tile = np.zeros((CELL, CELL, 4))
    phase = rng.uniform(0, math.tau, 3)
    top = np.array([rng.uniform(-0.05, 0.05), -0.17])
    todo = []
    for k in range(leaves):
        a = k * 2.39996 + rng.uniform(-0.3, 0.3)
        share = math.sqrt((k + 0.5) / leaves)
        r = share * reach * (1.0 + 0.1 * math.sin(3 * a + phase[0]) + 0.08 * math.sin(5 * a + phase[1]))
        at = np.array([math.cos(a), math.sin(a)]) * r
        todo.append((float(np.linalg.norm(at - top)), at))
    todo.sort(key=lambda item: -item[0])
    for far, at in todo:
        away = at - top
        turn = math.atan2(away[1], away[0]) + rng.uniform(-0.6, 0.6)
        length = rng.uniform(*size) * CELL
        mid = (at + 0.5) * CELL
        base = (mid[0] - math.cos(turn) * length * 0.5, mid[1] - math.sin(turn) * length * 0.5)
        dab(tile, base, turn, length, length * rng.uniform(thin * 0.88, thin * 1.12), three,
            0.44 - at[1] * 1.05 + (0.4 - far) * 0.35 + rng.uniform(-0.15, 0.15), lobes=lobes)
    return tile


def bough(rng, three: tuple, droop: float) -> np.ndarray:
    """A hemlock's bough seen from above: a stem from the foot of the tile to its top, feathery side twigs
    of short needles that hang, light new growth at every tip."""
    tile = np.zeros((CELL, CELL, 4))
    twigs = []
    for k in range(17):
        t = k / 16
        for side in (-1, 1):
            root = np.array([CELL * (0.5 + 0.03 * math.sin(t * 5.0)), CELL * (0.96 - 0.8 * t)])
            long = CELL * (0.44 * (1.0 - t) ** 0.75 + 0.07) * rng.uniform(0.85, 1.08) * (0.72 if k < 2 else 1.0)
            twigs.append((t, root, side, long))
    for t, root, side, long in twigs:
        way = -math.pi / 2 + side * (1.12 - 0.35 * t) + rng.uniform(-0.1, 0.1)
        steps = max(int(long / 13), 3)
        p = root.copy()
        for s in range(steps):
            share = s / (steps - 1)
            bend = way + side * droop * share
            for lean in (-0.75, 0.75):
                dab(tile, tuple(p), bend + lean + rng.uniform(-0.15, 0.15), 34 * (1.0 - 0.35 * share), 10.5, three,
                    0.12 + 0.6 * share + 0.14 * t + rng.uniform(-0.1, 0.1), blunt=0.45, vein=0.05)
            p += np.array([math.cos(bend), math.sin(bend)]) * long / steps
        dab(tile, tuple(p), way + side * droop, 34, 11, three, 0.95, blunt=0.45, vein=0.05)
    return tile


def blossom(rng, tile: np.ndarray, three: tuple, trusses: int, spread: float, size: float) -> None:
    """Round heads of five-petalled flowers over a leafy tile."""
    for k in range(trusses):
        a = k * 2.39996 + rng.uniform(-0.3, 0.3)
        r = spread * math.sqrt((k + 0.4) / trusses)
        head = np.array([0.5 + r * math.cos(a), 0.47 + r * math.sin(a) * 0.9]) * CELL
        blooms = []
        for j in range(9):
            b = j * 2.39996
            q = head + np.array([math.cos(b), math.sin(b)]) * size * CELL * 0.62 * math.sqrt(j / 9)
            blooms.append((q[1], q))
        for _y, q in sorted(blooms, key=lambda item: item[0]):
            turn = rng.uniform(0, math.tau)
            lift = 0.62 - 0.9 * (q[1] - head[1]) / (size * CELL) * 0.5 + rng.uniform(-0.08, 0.08)
            for petal in range(5):
                dab(tile, tuple(q), turn + petal * math.tau / 5, size * CELL * 0.42, size * CELL * 0.34, three, lift, blunt=0.5, drop=0.12, vein=0.0)
            dab(tile, (q[0] - 4, q[1]), 0.0, 9, 9, ((0.75, 0.5, 0.2), (0.95, 0.8, 0.4), (1, 0.95, 0.7)), 0.7, drop=0.0, vein=0.0)


def frond(rng, three: tuple) -> np.ndarray:
    """A fern frond from the tile's foot to its top."""
    tile = np.zeros((CELL, CELL, 4))
    for k in range(20):
        t = k / 19
        y = CELL * (0.97 - 0.86 * t)
        long = CELL * 0.3 * math.sin(math.pi * min(0.16 + 0.84 * t, 1.0) ** 0.72) + 10
        for side in (-1, 1):
            dab(tile, (CELL * 0.5, y), -math.pi / 2 + side * (1.25 - 0.45 * t), long, 21 - 9 * t, three,
                0.22 + 0.5 * t + rng.uniform(-0.07, 0.07), lobes=0.22, blunt=0.55)
    dab(tile, (CELL * 0.5, CELL * 0.99), -math.pi / 2, CELL * 0.94, 9, three, 0.62, blunt=0.3, vein=0.0)
    return tile


def half_size(tile: np.ndarray) -> np.ndarray:
    """A tile at half its size, its see-through part filled with the tile's own mean colour (so no dark line shows at an edge)."""
    half = CELL // 2
    a = tile[..., 3:4].reshape(half, 2, half, 2, 1).mean(axis=(1, 3))
    rgb = (tile[..., :3] * tile[..., 3:4]).reshape(half, 2, half, 2, 3).mean(axis=(1, 3))
    solid = tile[..., 3] > 0.5
    fill = tile[solid, :3].mean(axis=0)
    return np.concatenate([np.where(a > 0.02, rgb / np.maximum(a, 0.02), fill), a], axis=-1)
