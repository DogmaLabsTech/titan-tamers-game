"""Paints the pictures Shellport's own models wear, into assets/story/places/shellport/paint/:

- trim.png: one sheet of painted bands (rows of 1024 px that tile along their length) the vertex
  colours multiply: brushwork, boards with worn edges, wood grain, shingles, stone, cut stones, leaves,
  bark. shell_kit.py (TRIM) lays each part of a model on the band that suits it.
- falls.png: the streaks and the lace of the falls and of white water (falls.gdshader).
- plants.png: leaf puffs, hemlock boughs, blossom, a fern frond, cattails (cut out where see-through) and
  three barks: every tree and plant is one mesh with this one picture (build_plants.py, CELLS).

Run from the repo root in headless Blender (it has numpy):
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/shellport/blender/build_paint.py -- \
      --out assets/story/places/shellport [--only trim,plants]
Every random choice comes from a fixed seed, so a rebuild paints the same pictures.
"""

import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as kit  # noqa: E402
from paint_kit import boards, brushed, eased, grain, soft_noise, stone, tinted  # noqa: E402

SIDE = 1024


# ===================================================================== the trim sheet
def shingles(rng, h: int, w: int) -> np.ndarray:
    """One course of wooden shingles (row 0 its upper edge): each its own tone, dark gaps, a ragged foot
    with a light lip and the shadow it throws on the course below."""
    out = np.zeros((h, w, 3))
    base = grain(rng, w, h).transpose(1, 0, 2)
    x0 = 0
    edges = []
    while x0 < w - 30:
        wide = int(rng.uniform(44, 78))
        if w - (x0 + wide) < 44:
            wide = w - x0
        edges.append((x0, wide))
        x0 += wide
    y = np.arange(h)[:, None].astype(float)
    for x0, wide in edges:
        x = np.arange(wide)[None, :].astype(float)
        foot = h - rng.uniform(6, 20) + 2.0 * np.sin(x / wide * math.pi + rng.uniform(-0.6, 0.6))
        tone = rng.uniform(0.84, 1.1)
        side = np.minimum(x, wide - 1 - x)
        v = tone * (1.0 - 0.5 * (1.0 - eased(0.5, 3.5, side)))
        v = v * (0.61 + 0.39 * eased(0.0, h * 0.55, y))  # the course above shades its upper part
        v = v + 0.21 * np.exp(-(((y - foot + 5.0) / 3.0) ** 2))
        v = np.where(y > foot, 0.4, v)
        warm = rng.uniform(-0.5, 0.9)
        out[:, x0:x0 + wide] = base[:, x0:x0 + wide] / 0.88 * tinted(v, np.full_like(v, warm))
    return out * 0.93


def pebbled(rng, h: int, w: int) -> np.ndarray:
    """A shore's gravel: small rounded stones lying close, light on top, dark between."""
    v = np.full((h, w), 0.6)
    warm = np.zeros((h, w))
    for size, count in ((6.5, w * h // 90), (3.6, w * h // 34)):
        for _ in range(count):
            cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), size * rng.uniform(0.7, 1.2)
            x0, y0, n = int(cx) - 9, int(cy) - 9, 19
            yy, xx = np.arange(y0, y0 + n) % h, np.arange(x0, x0 + n) % w
            gx, gy = np.meshgrid(np.arange(x0, x0 + n) - cx, np.arange(y0, y0 + n) - cy)
            far = np.hypot(gx, gy * 1.3) / r
            spot = np.ix_(yy, xx)
            shade = 0.93 * rng.uniform(0.84, 1.08) - 0.12 * gy / r - 0.1 * far * far
            v[spot] = np.where(far < 1.0, shade, np.where(far < 1.25, v[spot] * 0.93, v[spot]))
            warm[spot] = np.where(far < 1.0, rng.uniform(-1.5, 1.5), warm[spot])
    return tinted(v, warm)


def cut_stones(rng, h: int, w: int) -> np.ndarray:
    """Eight square faces of cut stone: worn light upper edge, dark foot and sides, chips and mottling."""
    out = np.zeros((h, w, 3))
    face = stone(rng, h, w)
    y, x = np.mgrid[0:h, 0:h].astype(float)
    for k in range(w // h):
        wob = 2.5 * soft_noise(rng, h, h, 26, 26)
        side = np.minimum(np.minimum(x, h - 1 - x), np.minimum(y, h - 1 - y)) + wob
        corner = np.hypot(np.maximum(np.abs(x - h / 2) - h / 2 + 22, 0), np.maximum(np.abs(y - h / 2) - h / 2 + 22, 0))
        body = eased(1.0, 9.0, side) * (1.0 - eased(18.0, 25.0, corner + wob))
        light = np.exp(-(((y - 14.0 - wob * 1.5) / 6.0) ** 2)) * body
        v = (0.46 + 0.54 * body) * (1.05 - 0.2 * (y / h)) + 0.1 * light
        out[:, k * h:(k + 1) * h] = face[:, k * h:(k + 1) * h] * v[..., None]
    return out * 1.06


def leafage(rng, h: int, w: int) -> np.ndarray:
    """A thick cover of small leaves or moss: overlapping dabs, light at their tips."""
    v = np.full((h, w), 0.62)
    for k in range(w * h // 34):
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(5.0, 9.5)
        a = rng.uniform(-0.9, 0.9) - math.pi / 2
        x0, y0 = int(cx) - 14, int(cy) - 14
        yy, xx = np.arange(y0, y0 + 28) % h, np.arange(x0, x0 + 28) % w
        gx, gy = np.meshgrid(np.arange(x0, x0 + 28) - cx, np.arange(y0, y0 + 28) - cy)
        u = (gx * math.cos(a) + gy * math.sin(a)) / r
        t = (-gx * math.sin(a) + gy * math.cos(a)) / (r * 0.5)
        inside = u * u + t * t < 1.0
        part = v[np.ix_(yy, xx)]
        shade = 0.84 + 0.17 * u - 0.06 * np.sign(t) + rng.uniform(-0.09, 0.09)
        v[np.ix_(yy, xx)] = np.where(inside, shade, part * np.where((u * u + (t - 0.4) ** 2) < 1.5, 0.95, 1.0))
    return tinted(v, 0.8 * soft_noise(rng, h, w, 60, 40))


def bark(rng, h: int, w: int) -> np.ndarray:
    """Bark along x: ridges that run together and part, dark cracks between."""
    y = np.arange(h)[:, None].astype(float)
    warp = 3.4 * soft_noise(rng, h, w, 60, 16)
    ridge = np.sin((y / h * 9.0 + warp * 0.35) * math.tau)
    broken = eased(-0.5, 0.4, soft_noise(rng, h, w, 34, 9))
    crack = eased(0.45, 1.0, -ridge) * broken
    v = 0.9 + 0.07 * ridge - 0.38 * crack + 0.05 * soft_noise(rng, h, w, 40, 14)
    return tinted(v, 0.7 * soft_noise(rng, h, w, 90, 30) + 0.4 * crack)


def trim(out: str) -> None:
    rng = np.random.default_rng(1222)
    paint = {"plain": brushed, "gravel": pebbled, "board": boards, "grain": grain, "shingle": shingles, "stone": stone, "block": cut_stones,
             "leaf": leafage, "bark": bark}
    sheet = np.zeros((SIDE, SIDE, 3))
    for name, (top, high) in kit.TRIM.items():
        band = np.clip(paint[name](rng, high, SIDE), 0.0, 1.0)
        # Keep the tile edges continuous. The noon light tends to flatten pale wood.
        if name in ("board", "block", "shingle", "grain", "stone"):
            band = np.clip((band - 0.77) * 1.29 + 0.73, 0, 1)
        sheet[top:top + high] = band
        print("SHELL trim %s rows %d-%d mean %.2f" % (name, top, top + high, band.mean()))
    save("trim", sheet, out)


# ===================================================================== falling water
def falls(out: str) -> None:
    """What falls.gdshader slides over the falls and the foam (256 x 512, tiles both ways): long broad streaks
    (red), fine threads (green), and white water's lace of round holes (blue)."""
    rng = np.random.default_rng(1224)
    h, w = 512, 256
    broad = 0.5 + 0.42 * soft_noise(rng, h, w, 15, 260) + 0.12 * soft_noise(rng, h, w, 40, 90)
    fine = 0.5 + 0.34 * soft_noise(rng, h, w, 4.5, 170) + 0.2 * soft_noise(rng, h, w, 10, 70)
    y, x = np.mgrid[0:h, 0:w].astype(float)
    x += 5.0 * soft_noise(rng, h, w, 30, 30)
    y += 5.0 * soft_noise(rng, h, w, 30, 30)
    # Narrow highlights follow the falling ribbons. The gaps stay open when viewed from town.
    ribbon = np.sin(x * math.tau * 8 / w + 0.65 * np.sin(y * math.tau * 2 / h))
    broad = 0.398 + (broad - 0.5) * 1.18 + 0.14 * ribbon
    fine = 0.423 + (fine - 0.5) * 1.14 + 0.17 * np.maximum(ribbon, 0) ** 6
    near, second = np.full((h, w), 1e9), np.full((h, w), 1e9)
    for _ in range(150):
        px, py, size = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.7, 1.35)
        d = np.hypot((x - px + w / 2) % w - w / 2, (y - py + h / 2) % h - h / 2) / size
        near, second = np.minimum(near, d), np.where(d < near, near, np.minimum(second, d))
    lace = 0.79 * np.exp(-(((second - near) / 4.2) ** 2)) + 0.21 * (0.5 + 0.5 * soft_noise(rng, h, w, 26, 26))
    save("falls", np.clip(np.stack([broad, fine, lace], axis=-1), 0.0, 1.0), out)


# ===================================================================== the plants' sheet
CELL = 512  # painted at twice the size and shrunk, so every edge is smooth
SYCAMORE = ((0.12, 0.27, 0.09), (0.29, 0.48, 0.17), (0.58, 0.73, 0.32))
BIRCH = ((0.19, 0.33, 0.08), (0.44, 0.6, 0.17), (0.78, 0.85, 0.36))
RHODO = ((0.06, 0.19, 0.12), (0.16, 0.36, 0.2), (0.38, 0.58, 0.32))
HEMLOCK = ((0.04, 0.16, 0.12), (0.12, 0.32, 0.23), (0.34, 0.54, 0.34))
FERN = ((0.09, 0.27, 0.07), (0.26, 0.52, 0.14), (0.58, 0.76, 0.29))
PINK = ((0.62, 0.17, 0.4), (0.91, 0.45, 0.66), (1.0, 0.78, 0.88))
WHITE = ((0.72, 0.6, 0.68), (0.95, 0.89, 0.92), (1.0, 0.99, 0.98))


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
    k = light + 0.57 * (t - 0.42) + 0.115 * np.sign(across) * (1 if d[0] > 0 else -1)
    k = k + vein * np.exp(-((across / max(wide * 0.05, 1.2)) ** 2)) * (t > 0.05) * (t < 0.9) - 0.13 * np.exp(-rim * 8.0)
    # Branching veins in the broad leaves only. Keep fine needles solid.
    if wide > 32 and vein > 0:
        branch = np.sin(math.pi * (t * 4.0 - np.abs(across) / wide * 1.8))
        k += 0.11 * np.exp(-14 * branch ** 2) * rim
    leaf = ramp(three, k)
    leaf[..., 0] += 0.072 * np.clip(t, 0, 1) ** 2
    leaf[..., 2] += 0.044 * (1 - np.clip(t, 0, 1))
    part[inside, :3] = leaf[inside]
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


def frond(rng) -> np.ndarray:
    """A fern frond from the tile's foot to its top."""
    tile = np.zeros((CELL, CELL, 4))
    for k in range(20):
        t = k / 19
        y = CELL * (0.97 - 0.86 * t)
        long = CELL * 0.3 * math.sin(math.pi * min(0.16 + 0.84 * t, 1.0) ** 0.72) + 10
        for side in (-1, 1):
            dab(tile, (CELL * 0.5, y), -math.pi / 2 + side * (1.25 - 0.45 * t), long, 21 - 9 * t, FERN,
                0.22 + 0.5 * t + rng.uniform(-0.07, 0.07), lobes=0.22, blunt=0.55)
    dab(tile, (CELL * 0.5, CELL * 0.99), -math.pi / 2, CELL * 0.94, 9, FERN, 0.62, blunt=0.3, vein=0.0)
    return tile


def reeds(rng) -> np.ndarray:
    """A clump of cattails: long blades that bend, brown heads over them."""
    tile = np.zeros((CELL, CELL, 4))
    for k in range(15):
        lean = rng.uniform(-0.42, 0.42)
        dab(tile, (CELL * (0.5 + 0.1 * lean + rng.uniform(-0.1, 0.1)), CELL * 0.99), -math.pi / 2 + lean, CELL * rng.uniform(0.6, 0.92),
            rng.uniform(17, 25), FERN, 0.25 + rng.uniform(-0.1, 0.3), blunt=0.5, drop=0.01)
    brown = ((0.2, 0.09, 0.04), (0.42, 0.22, 0.1), (0.66, 0.4, 0.2))
    for x, top, lean in ((0.36, 0.14, -0.1), (0.53, 0.05, 0.02), (0.67, 0.2, 0.14)):
        foot = (CELL * 0.5, CELL * 0.98)
        dab(tile, foot, math.atan2(CELL * top - foot[1], CELL * x - foot[0]), math.hypot(CELL * x - foot[0], CELL * top - foot[1]), 7, FERN, 0.6, blunt=0.2)
        dab(tile, (CELL * x - 4 * lean, CELL * (top + 0.2)), -math.pi / 2 + lean, CELL * 0.19, 24, brown, 0.45, blunt=0.28, vein=0.3)
    return tile


def tuft(rng, flowers: bool) -> np.ndarray:
    """A tuft of long meadow grass; with `flowers`, purple joe-pye heads and yellow daisies over it."""
    tile = np.zeros((CELL, CELL, 4))
    grass = ((0.15, 0.34, 0.1), (0.38, 0.6, 0.18), (0.75, 0.84, 0.38))
    for k in range(44 if not flowers else 30):
        lean = rng.uniform(-0.75, 0.75)
        dab(tile, (CELL * (0.5 + 0.2 * lean + rng.uniform(-0.1, 0.1)), CELL * 0.99), -math.pi / 2 + lean, CELL * rng.uniform(0.4, 0.85) * (1.0 - 0.3 * abs(lean)),
            rng.uniform(13, 20), grass, 0.3 + rng.uniform(-0.12, 0.3), blunt=0.5, drop=0.01, vein=0.06)
    if flowers:
        for x, y, r, kind in ((0.3, 0.2, 0.075, 0), (0.44, 0.09, 0.085, 0), (0.62, 0.17, 0.075, 0), (0.22, 0.42, 0.055, 1), (0.5, 0.34, 0.06, 1), (0.77, 0.36, 0.06, 1),
                              (0.68, 0.52, 0.05, 1), (0.37, 0.56, 0.05, 1)):
            foot = (CELL * (0.5 + (x - 0.5) * 0.4), CELL * 0.98)
            dab(tile, foot, math.atan2(CELL * y - foot[1], CELL * x - foot[0]), math.hypot(CELL * x - foot[0], CELL * y - foot[1]), 7, FERN, 0.45, blunt=0.2)
            if kind == 0:
                for j in range(46):
                    a = j * 2.39996
                    q = math.sqrt(j / 46)
                    at = (CELL * (x + r * q * math.cos(a) * 1.2), CELL * (y + r * q * math.sin(a) * 0.8))
                    dab(tile, at, a, 13, 12, ((0.45, 0.22, 0.5), (0.72, 0.45, 0.74), (0.92, 0.74, 0.92)), 0.75 - 0.55 * q * math.sin(a) + rng.uniform(-0.1, 0.1), drop=0.1, vein=0.0)
            else:
                for j in range(11):
                    a = j * math.tau / 11
                    dab(tile, (CELL * x, CELL * y), a, CELL * r, 15, ((0.8, 0.45, 0.08), (0.97, 0.74, 0.17), (1.0, 0.9, 0.5)), 0.6 - 0.2 * math.sin(a), blunt=0.5, drop=0.05, vein=0.0)
                dab(tile, (CELL * x - 9, CELL * y), 0.0, 18, 18, ((0.2, 0.1, 0.05), (0.36, 0.2, 0.1), (0.5, 0.3, 0.16)), 0.5, blunt=0.5, drop=0.0, vein=0.0)
    return tile


def pale_bark(rng, h: int, w: int) -> np.ndarray:
    """A sycamore's bark along x: cream, shedding in patches of olive, tan and grey with crisp edges."""
    n = soft_noise(rng, h, w, 46, 34)
    n2 = soft_noise(rng, h, w, 34, 26)
    col = np.tile(np.array((0.93, 0.89, 0.79)), (h, w, 1)) * (0.95 + 0.05 * soft_noise(rng, h, w, 30, 10))[..., None]
    for field, low, tone in ((n, 0.28, (0.7, 0.71, 0.55)), (-n, 0.42, (0.77, 0.66, 0.5)), (n2, 0.5, (0.55, 0.56, 0.47))):
        inside = eased(low, low + 0.05, field)[..., None]
        rim = np.exp(-(((field - low + 0.02) / 0.035) ** 2))[..., None]
        col = (col * (1 - inside) + np.array(tone) * inside) * (1 - 0.2 * rim)
    return col


def peeling_bark(rng, h: int, w: int) -> np.ndarray:
    """A river birch's bark along x: cream-pink, curling away in short dark-edged strips across the trunk."""
    col = np.tile(np.array((0.92, 0.8, 0.71)), (h, w, 1)) * (0.93 + 0.07 * soft_noise(rng, h, w, 12, 60))[..., None]
    strips = soft_noise(rng, h, w, 9, 30)
    inner = eased(0.3, 0.42, strips)[..., None]
    edge = np.exp(-(((strips - 0.3) / 0.07) ** 2))[..., None]
    col = col * (1 - 0.65 * inner) + np.array((0.7, 0.46, 0.34)) * 0.65 * inner
    return col * (1 - 0.35 * edge)


def plants(out: str) -> None:
    rng = np.random.default_rng(1223)
    tiles = {"sycamore-a": puff(rng, SYCAMORE, 92, (0.115, 0.17), lobes=0.24, thin=0.8, reach=0.39), "sycamore-b": puff(rng, SYCAMORE, 80, (0.12, 0.18), lobes=0.24, thin=0.8, reach=0.4),
             "birch": puff(rng, BIRCH, 78, (0.11, 0.16), thin=0.62), "bough-a": bough(rng, HEMLOCK, 0.35), "bough-b": bough(rng, HEMLOCK, 0.6),
             "rhodo": puff(rng, RHODO, 44, (0.21, 0.3), thin=0.36), "fern": frond(rng), "reeds": reeds(rng), "meadow": tuft(rng, True), "tuft": tuft(rng, False)}
    for name, three in (("pink", PINK), ("white", WHITE)):
        tile = puff(rng, RHODO, 40, (0.2, 0.28), thin=0.36)
        blossom(rng, tile, three, 5 if name == "pink" else 7, 0.25, 0.2 if name == "pink" else 0.15)
        tiles[name] = tile
    sheet = np.zeros((SIDE, SIDE, 4))
    half = CELL // 2
    for name, (col, row) in kit.CELLS.items():
        t = tiles[name]
        a = t[..., 3:4].reshape(half, 2, half, 2, 1).mean(axis=(1, 3))
        rgb = (t[..., :3] * t[..., 3:4]).reshape(half, 2, half, 2, 3).mean(axis=(1, 3))
        solid = t[..., 3] > 0.5
        fill = t[solid, :3].mean(axis=0)
        rgb = np.where(a > 0.02, rgb / np.maximum(a, 0.02), fill)
        sheet[row * half:(row + 1) * half, col * half:(col + 1) * half] = np.concatenate([rgb, a], axis=-1)
        print("SHELL plants %s cover %.2f" % (name, a.mean()))
    painted = {"sycamore": pale_bark, "birch": peeling_bark,
               "hemlock": lambda r, h, w: bark(r, h, w) * np.array((0.52, 0.38, 0.27)) * 1.1}
    for name, (top, high) in kit.BARKS.items():
        sheet[top:top + high, :, :3] = painted[name](rng, high, SIDE)
        sheet[top:top + high, :, 3] = 1.0
    save("plants", sheet, out)


def save(name: str, pixels: np.ndarray, out: str) -> None:
    h, w, c = pixels.shape
    img = bpy.data.images.new(name, w, h, alpha=(c == 4))
    img.colorspace_settings.name = "sRGB"
    flat = np.ones((h, w, 4), dtype=np.float32)
    flat[..., :c] = np.clip(pixels, 0.0, 1.0)
    img.pixels.foreach_set(flat[::-1].ravel())  # Blender's rows run bottom up
    img.filepath_raw = os.path.join(out, name + ".png")
    img.file_format = "PNG"
    img.save()


def main() -> None:
    a = kit.args()
    out = os.path.join(a.out, "paint")
    os.makedirs(out, exist_ok=True)
    only = [n for n in a.only.split(",") if n]
    for name, paint in (("trim", trim), ("falls", falls), ("plants", plants)):
        if not only or name in only:
            paint(out)


main()
