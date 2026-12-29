"""Paints the sheet the towns' props wear (assets/story/paint/props.png): bands of 1024 px that tile along their length and
that the props' vertex colours multiply, so one picture serves them all: weathered paint, metal, boards, wood grain, stone,
cloth and leaves. scripts/story/trim_dress.gd (BANDS: keep the rows the same) lays each part of a prop on the band that suits
it when Godot imports it. The corner is white: a mesh without a place on the sheet (UV 0, 0) draws its plain colours.

Run from the repo root in headless Blender (it has numpy; never a live window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_prop_paint.py -- --out assets/story/paint
Every random choice comes from a fixed seed, so a rebuild paints the same picture.
"""

import os
import sys

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, "..", "..", "..", "assets", "story", "places", "shellport", "blender"))
from paint_kit import boards, eased, grain, soft_noise, stone, tinted  # noqa: E402

SIDE = 1024
BANDS = {
    "paint": (16, 80), "metal": (96, 64), "board": (160, 128), "grain": (288, 128), "stone": (416, 128), "block": (544, 128),
    "brick": (672, 144), "cloth": (816, 40), "leaf": (856, 64), "shingle": (920, 64), "rib": (984, 24),
}


def paint(rng, h: int, w: int) -> np.ndarray:
    """Paint: quiet brushwork and a few pale worn flecks (any stronger and it reads as dirt)."""
    v = 0.9 + 0.022 * soft_noise(rng, h, w, 120, 60) + 0.014 * soft_noise(rng, h, w, 34, 9) + 0.008 * soft_noise(rng, h, w, 6, 4)
    worn = eased(0.75, 0.9, soft_noise(rng, h, w, 14, 7) + 0.3 * soft_noise(rng, h, w, 90, 50))
    return tinted(v + 0.05 * worn, 0.35 * soft_noise(rng, h, w, 140, 80))


def metal(rng, h: int, w: int) -> np.ndarray:
    """Brushed metal: long fine streaks along it, soft bright bands, a little tarnish."""
    y = np.arange(h)[:, None] / h
    sheen = 0.2 * eased(0.03, 0.0, np.abs(y - 0.3) - 0.05) + 0.07 * np.exp(-(((y - 0.74) / 0.05) ** 2)) - 0.12 * eased(0.8, 1.0, y)
    v = 0.8 + sheen + 0.03 * soft_noise(rng, h, w, 420, 2.2)
    return tinted(np.broadcast_to(v, (h, w)), np.full((h, w), -0.6))


def bricks(rng, h: int, w: int) -> np.ndarray:
    """Courses of brick with pale joints, each brick a tone of its own: six courses, twenty-two bricks along."""
    high, wide = h // 6, w / 22
    y, x = np.mgrid[0:h, 0:w].astype(float)
    x += 0.7 * soft_noise(rng, h, w, 14, 14)
    y += 0.7 * soft_noise(rng, h, w, 14, 14)
    row = np.floor(y / high).astype(int) % 6
    along = (x + (row % 2) * wide / 2) % w
    col = np.floor(along / wide).astype(int) % 22
    tone = (rng.uniform(-0.06, 0.05, (6, 22)) - 0.13 * (rng.random((6, 22)) < 0.12))[row, col]
    dy, dx = np.minimum(y % high, high - y % high), np.minimum(along % wide, wide - along % wide)
    joint = 1.0 - eased(0.8, 2.4, np.minimum(dx, dy))
    top = np.exp(-(((y % high) - 3.6) / 1.4) ** 2)
    v = 0.86 + tone + 0.05 * top + 0.02 * soft_noise(rng, h, w, 7, 5)
    return tinted(v * (1.0 - joint) + 0.72 * joint, 0.8 * joint)


def cloth(rng, h: int, w: int) -> np.ndarray:
    """Cloth: broad soft folds (a weave shimmers far off and shows as squares close up)."""
    return tinted(0.9 + 0.075 * soft_noise(rng, h, w, 60, 400), 0.3 * soft_noise(rng, h, w, 90, 60))


def blocks(rng, h: int, w: int) -> np.ndarray:
    """Dressed stone: three courses of long blocks, each a tone of its own, light on its upper edge, with darker joints."""
    high = h // 3
    y, x = np.mgrid[0:h, 0:w].astype(float)
    x += 1.6 * soft_noise(rng, h, w, 22, 22)
    y += 1.2 * soft_noise(rng, h, w, 22, 22)
    v = np.zeros((h, w))
    dx = np.full((h, w), 99.0)
    row = np.clip(np.floor(y / high).astype(int), 0, 2)
    for k in range(3):
        cuts = np.cumsum(rng.uniform(62, 118, 40))
        cuts = np.concatenate([[0.0], cuts[cuts < w - 60]])
        at = (x + k * 37.0) % w
        which = np.searchsorted(cuts, at, side="right") - 1
        ends = np.append(cuts, w)
        tone = rng.uniform(-0.06, 0.04, len(cuts))
        gap = np.minimum(at - cuts[which], ends[which + 1] - at)
        v = np.where(row == k, tone[which], v)
        dx = np.where(row == k, gap, dx)
    into = y - row * high
    joint = 1.0 - eased(1.0, 3.2, np.minimum(dx, np.minimum(into, high - into)))
    lip = np.exp(-(((into - 5.0) / 2.0) ** 2)) * eased(3.0, 7.0, dx)
    v = 0.88 + v + 0.06 * lip + 0.025 * soft_noise(rng, h, w, 30, 16) + 0.012 * soft_noise(rng, h, w, 5, 4)
    return tinted(v * (1.0 - joint) + 0.6 * joint, 0.4 * joint + 0.3 * soft_noise(rng, h, w, 90, 60))


def shingles(rng, h: int, w: int) -> np.ndarray:
    """Roof shingles: four rows of tabs, each row's lower edge shading the next."""
    high, wide = h // 4, w // 32
    y, x = np.mgrid[0:h, 0:w].astype(float)
    row = (y // high).astype(int)
    along = (x + (row % 2) * wide / 2) % w
    tone = rng.uniform(-0.07, 0.05, (4, 32))[row, (along // wide).astype(int)]
    into = y - row * high
    side = np.minimum(along % wide, wide - along % wide)
    shade = 0.26 * np.exp(-(into / 2.4) ** 2) + 0.16 * (1.0 - eased(0.4, 1.8, side)) * eased(2.0, 6.0, into)
    lip = 0.07 * eased(high - 4.0, high - 1.0, into)
    return tinted(0.88 + tone + lip - shade + 0.015 * soft_noise(rng, h, w, 6, 6), np.zeros((h, w)))


def ribs(rng, h: int, w: int) -> np.ndarray:
    """A train car's pressed steel side: upright ribs, each with its lit and its shaded edge (the same all the way up)."""
    x = np.arange(w)[None, :] % 64
    v = 0.88 + 0.09 * np.exp(-(((x - 20.0) / 3.0) ** 2)) - 0.2 * np.exp(-(((x - 42.0) / 3.5) ** 2)) - 0.05 * eased(20.0, 24.0, x) * (1.0 - eased(38.0, 42.0, x))
    return tinted(np.broadcast_to(v, (h, w)), np.zeros((h, w)))


def calm(rng, h: int, w: int) -> np.ndarray:
    """Natural rock, quieter than Shellport's cliffs: these are small things seen close."""
    band = stone(rng, h, w)
    return band.mean() + (band - band.mean()) * 0.7


def leaves(rng, h: int, w: int) -> np.ndarray:
    """Clipped leafage: small rounded leaves over one another, each light at its upper edge."""
    y, x = np.mgrid[0:h, 0:w].astype(float)
    v = np.full((h, w), 0.6)
    for k in range(w * h // 170):
        px, py, size, tone = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(9, 14), rng.uniform(-0.08, 0.1)
        x0, y0 = int(px), int(py)
        ys, xs = np.arange(y0 - 14, y0 + 15) % h, np.arange(x0 - 14, x0 + 15) % w
        dy, dx = np.mgrid[-14:15, -14:15].astype(float)
        turn = rng.uniform(-0.8, 0.8)
        a, b = dx * np.cos(turn) + dy * np.sin(turn), -dx * np.sin(turn) + dy * np.cos(turn)
        inside = (np.abs(a) / size) ** 1.6 + (np.abs(b) / (size * 0.62)) ** 1.6 < 1.0
        lit = 0.82 + tone - 0.016 * dy - 0.07 * np.exp(-(b / 1.3) ** 2)
        block = v[np.ix_(ys, xs)]
        v[np.ix_(ys, xs)] = np.where(inside, lit, np.where((np.abs(a) / size) ** 1.6 + (np.abs(b - 1.5) / (size * 0.68)) ** 1.6 < 1.15, block * 0.86, block))
    return tinted(v, 0.5 * soft_noise(rng, h, w, 40, 40))


def main() -> None:
    out = sys.argv[sys.argv.index("--out") + 1]
    os.makedirs(out, exist_ok=True)
    rng = np.random.default_rng(2812)
    how = {"paint": paint, "metal": metal, "board": boards, "grain": grain, "stone": calm, "block": blocks, "brick": bricks, "cloth": cloth, "leaf": leaves, "shingle": shingles, "rib": ribs}
    sheet = np.ones((SIDE, SIDE, 4))
    for name, (top, high) in BANDS.items():
        band = how[name](rng, high, SIDE)
        # A little stronger than Shellport's (these multiply plainer models), its light parts near white; wood and brick are
        # strong enough as they are.
        band = 0.95 + (band - np.percentile(band, 80)) * (1.05 if name in ("grain", "board", "brick") else 1.35)
        sheet[top:top + high, :, :3] = np.clip(band, 0.0, 1.0)
        print("PROPS band %s rows %d-%d mean %.2f" % (name, top, top + high, sheet[top:top + high, :, :3].mean()))
    img = bpy.data.images.new("props", SIDE, SIDE)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(sheet.astype(np.float32)[::-1].ravel())  # Blender's rows run bottom up
    img.filepath_raw = os.path.join(out, "props.png")
    img.file_format = "PNG"
    img.save()


if __name__ == "__main__":
    main()
