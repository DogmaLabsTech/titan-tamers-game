"""Paints the stone the star places and Shellport's gorge are made of, into assets/story/paint/stone/<name>.png. Each picture
multiplies a model's vertex colours (rock_kit.py lays the faces on it, scripts/story/rock_import.gd puts it on), so it holds
light and shade only, with a little warmth and cool: a height map is carved first, then lit from the upper left as a painter
would, with worn bright edges and soft dark creases. Each stone has a character of its own:

- basalt: Ember Deep. Four faces of a column side by side (u), cracked across; on the right the broken tops (CAPS).
- slate: Thunder Shelf. The same places on the sheet, in leaves of slate with lichen; to their right the leaves the wind has combed.
- tide: Moonwater Cove. Bands the sea has worn round, with hollows. Tiles both ways.
- night: Star Garden. Broken planes of dark rock with star dust in them, tiling along u; over it veined marble, under it
  the moon trees' blossom (its upper half: a quarter marble, the rest rock; its lower half: blossom).
- old: Lantern Hollow. Dressed stone gone soft, with moss in its cracks; beside it the old trees' bark, and leaves on the
  right half.
- gorge: Shellport. Beds of river sandstone with joints and ledges, over them the moss of the ledges (GORGE_TALL, MOSS, FRINGE); tiles along u.

Run from the repo root in headless Blender (it has numpy; never a live window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_stone_paint.py -- --out assets/story/paint/stone [--only tide]
Every random choice comes from a fixed seed, so a rebuild paints the same picture.
"""

import os
import sys

import bpy
import numpy as np

SIDE = 1024
# The sheets of basalt and slate: four faces FACE px wide, then the tops, four of them CAP px across.
FACE, CAP = 192, 256
# How dark the night rock's picture is (garden_models.py brightens its colours by it).
NIGHT = 0.62


# ------------------------------------------------------------------ brushes (all tile both ways)
def blur(a: np.ndarray, size: float) -> np.ndarray:
    h, w = a.shape
    fy, fx = np.fft.fftfreq(h)[:, None] * size, np.fft.rfftfreq(w)[None, :] * size
    return np.fft.irfft2(np.fft.rfft2(a) * np.exp(-19.7 * (fy * fy + fx * fx)), s=(h, w))


def noise(rng, h: int, w: int, along: float, across: float) -> np.ndarray:
    """Soft noise, about -1 to 1, its blots `along` px long and `across` px high."""
    fy, fx = np.fft.fftfreq(h)[:, None] * across, np.fft.rfftfreq(w)[None, :] * along
    out = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((h, w))) * np.exp(-2.0 * (fy * fy + fx * fx)), s=(h, w))
    return np.clip(out / (out.std() * 2.2), -1.0, 1.0)


def eased(low: float, high: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def cells(rng, h: int, w: int, count: int, wide: float = 1.0, warp: float = 0.0) -> tuple:
    """Broken cells round `count` points (`wide`: how many times longer than high): (which cell, how far from its nearest
    edge in px, the way from its point: x, y)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    if warp:
        x = x + warp * noise(rng, h, w, 60, 60)
        y = y + warp * noise(rng, h, w, 60, 60)
    first = np.full((h, w), 1e9, np.float32)
    second = first.copy()
    which = np.zeros((h, w), int)
    px, py = rng.uniform(0, w, count), rng.uniform(0, h, count)
    ox, oy = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
    for k in range(count):
        dx = (x - px[k] + w / 2) % w - w / 2
        dy = (y - py[k] + h / 2) % h - h / 2
        d = np.hypot(dx / wide, dy)
        near = d < first
        second = np.where(near, first, np.minimum(second, d))
        first = np.where(near, d, first)
        which = np.where(near, k, which)
        ox, oy = np.where(near, dx, ox), np.where(near, dy, oy)
    return which, (second - first) * 0.5, ox, oy


def planes(rng, h: int, w: int, count: int, steep: float, wide: float = 1.0, warp: float = 6.0) -> np.ndarray:
    """Stone broken in flat planes: every cell leans its own way and stands at its own height."""
    which, _, ox, oy = cells(rng, h, w, count, wide, warp)
    lean = rng.uniform(-steep, steep, (count, 2))
    stand = rng.uniform(-1.0, 1.0, count) * steep * 26.0
    return stand[which] + lean[which, 0] * ox + lean[which, 1] * oy


def painted(height: np.ndarray, rough: float = 1.0, deep: float = 1.0, edge: float = 1.0) -> np.ndarray:
    """The light on a carved height map (px), 1 where it is plain: lit from the upper left, creases dark, worn edges bright."""
    soft = blur(height, 1.2)
    gx = (np.roll(soft, -1, 1) - np.roll(soft, 1, 1)) * 0.5
    gy = (np.roll(soft, -1, 0) - np.roll(soft, 1, 0)) * 0.5
    long = np.sqrt(gx * gx + gy * gy + 1.0)
    light = (-gx * -0.42 + -gy * -0.62 + 0.66) / long - 0.66    # row 0 is the top of the picture
    light = np.tanh(light * 1.9) * 0.24 * rough
    crease = np.zeros_like(height)
    worn = np.zeros_like(height)
    for size, share in ((3.0, 0.5), (9.0, 0.6), (26.0, 0.5)):
        out = (soft - blur(soft, size)) / (size * 0.55)
        crease += share * np.clip(-out, 0.0, 1.2)
        worn += share * np.clip(out, 0.0, 0.8) * (1.0 if size < 20 else 0.4)
    return 1.0 + light - 0.34 * deep * crease + 0.26 * edge * worn


def toned(v: np.ndarray, warm: np.ndarray, cool: tuple, bright: tuple) -> np.ndarray:
    """Light `v` as colour: its dark parts lean to `cool`, its bright ones to `bright` (RGB factors), `warm` shifts it softly."""
    dark = np.clip((0.92 - v) / 0.5, 0.0, 1.0)[..., None]
    high = np.clip((v - 1.0) / 0.3, 0.0, 1.0)[..., None]
    out = v[..., None] * (1.0 + dark * (np.array(cool) - 1.0) + high * (np.array(bright) - 1.0))
    return out * np.stack([1.0 + 0.045 * warm, np.ones_like(warm), 1.0 - 0.055 * warm], -1)


def brushwork(rng, h: int, w: int, along: float = 60, across: float = 34) -> np.ndarray:
    """The brush: broad quiet strokes, no grain a photo would have."""
    return 0.05 * noise(rng, h, w, along * 3, across * 3) + 0.03 * noise(rng, h, w, along, across) + 0.014 * noise(rng, h, w, along * 0.25, across * 0.25)


def calmed(v: np.ndarray, rng, keep: np.ndarray | float = 0.0, least: float = 0.38, blot: tuple = (300, 240)) -> np.ndarray:
    """The same light with rest in it: broad quiet parts between the worked ones, so that a wall is no net of cracks. `keep` (0 to 1):
    where the painting stays as strong as it is (edges)."""
    h, w = v.shape
    share = np.maximum(least + (0.86 - least) * eased(-0.1, 0.55, noise(rng, h, w, *blot)), keep)
    return 1.0 + (v - 1.0) * share


def foliage(rng, h: int, w: int, count: int, long: tuple, wide: float, way: float, spread: float, cool: tuple, bright: tuple, petals: int = 1) -> np.ndarray:
    """A crown seen close: leaves laid one over the other from the back to the front, each darker at its root and lighter at its
    tip, the ones behind in the shade of those before. `long` px (least, most), `wide` its share; they point `way` (radians, 0 down)
    give or take `spread`; `petals` above 1 lays blossoms of that many."""
    out = np.full((h, w), 0.5)
    mass = 0.5 + 0.5 * noise(rng, h, w, 190, 150)       # clumps that stand forward are lighter
    for n in range(count):
        t = n / count
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        size = rng.uniform(*long)
        tone = (0.60 + 0.42 * t) * (0.80 + 0.36 * mass[int(cy) % h, int(cx) % w]) * rng.uniform(0.93, 1.07)
        base = way + rng.normal(0, spread)
        for q in range(petals):
            a = base + 2 * np.pi * q / petals
            reach = int(size + 3)
            yy, xx = np.mgrid[-reach:reach + 1, -reach:reach + 1].astype(float)
            run = (xx * np.sin(a) + yy * np.cos(a)) / size          # 0 at the root, 1 at the tip
            off = (xx * np.cos(a) - yy * np.sin(a)) / (size * wide)
            edge = np.where((run > 0) & (run < 1), np.sin(np.pi * np.clip(run, 0, 1) ** 0.75) ** 0.8, 0.0)
            cover = eased(0.0, 0.16, edge - np.abs(off))
            body = tone * (0.74 + 0.38 * run + 0.07 * (off < 0) - 0.05 * np.exp(-((off / 0.07) ** 2)))
            shade = 0.24 * eased(-0.25, 0.1, edge * 1.35 - np.abs(off + 0.12)) * (cover < 0.99)
            rows, cols = (int(cy) + np.arange(-reach, reach + 1)) % h, (int(cx) + np.arange(-reach, reach + 1)) % w
            here = np.ix_(rows, cols)
            out[here] = out[here] * (1.0 - shade) * (1.0 - cover) + body * cover
    v = 0.43 + out * 0.77      # the gaps stay soft, so a crown is no black and white speckle from afar
    return toned(v, 0.9 * noise(rng, h, w, 150, 150), cool, bright)


# ------------------------------------------------------------------ the stones
def crack(height: np.ndarray, path: np.ndarray, at_x: np.ndarray, wide: float, deep: float) -> np.ndarray:
    return height - deep * np.exp(-((at_x - path) / wide) ** 2)


def column_sheet(rng, leaves: float, joints: int, cool: tuple, bright: tuple) -> np.ndarray:
    """Four column faces and four broken tops. `leaves`: how much the stone lies in thin leaves (slate) and not in one block."""
    h = SIDE
    out = np.zeros((SIDE, SIDE, 3))
    y = np.arange(h)[:, None].astype(float)
    for face in range(4):
        w = FACE
        x = np.arange(w)[None, :].astype(float)
        across = x / w
        # The block between two joints leans its own way; its edges are worn round, its corners knocked off.
        cuts = np.sort((np.arange(joints) + rng.uniform(-0.28, 0.28, joints)) * h / joints + rng.uniform(0, h / joints)) % h
        cuts.sort()
        bend = 7.0 * noise(rng, h, w * 4, 200, 400)[:, :w] + 9.0 * (across - 0.5) * rng.uniform(-1, 1)
        height = 3.0 * noise(rng, h, w * 4, 110, 200)[:, :w]
        gap = np.full((h, w), 1e9)
        block = np.zeros((h, w), int)
        for k, c in enumerate(cuts):
            d = (y - c - bend + h / 2) % h - h / 2
            gap = np.minimum(gap, np.abs(d))
            nxt = (cuts[(k + 1) % joints] - c) % h
            block = np.where(((y - c - bend) % h) < nxt, k, block)
        lean = rng.uniform(-0.03, 0.03, joints)
        height += lean[block] * (x - w / 2) + rng.uniform(-3.0, 3.0, joints)[block]
        side = np.minimum(x, w - 1 - x) + 4.0 * noise(rng, h, w * 4, 30, 34)[:, :w]
        height -= 15.0 * (1.0 - eased(0.0, 17.0, side))
        # Most joints run only part of the way across, so a face reads as one long column and not as bricks.
        across_it = np.where(rng.random(joints) < 0.4, 1.0, 0.0)[block]
        open_ = np.maximum(across_it, eased(0.0, 0.7, noise(rng, h, w * 4, 110, 60)[:, :w]))
        height -= 7.0 * open_ * (1.0 - eased(0.0, 6.0, gap + 2.0 * noise(rng, h, w * 4, 16, 16)[:, :w]))
        # Broad planes the stone has broken in, and here and there smaller ones between them: no grain, or it reads as wood.
        height += 0.8 * planes(rng, h, w * 4, 26, 0.13, 0.62, 16.0)[:, :w]
        height += 0.75 * planes(rng, h, w * 4, 150, 0.17, 0.8, 9.0)[:, :w] * eased(0.05, 0.3, noise(rng, h, w * 4, 150, 190)[:, :w])
        chips = planes(rng, h, w * 4, 260, 0.34, 1.0, 8.0)[:, :w]
        corner = np.maximum(np.clip(1.0 - side / 34.0, 0, 1) * np.clip(1.0 - gap / 60.0, 0, 1), 0.75 * np.clip(1.0 - side / 30.0, 0, 1) * eased(0.3, 0.6, noise(rng, h, w * 4, 60, 90)[:, :w]))
        bite = eased(0.12, 0.3, corner + 0.16 * noise(rng, h, w * 4, 50, 50)[:, :w])
        height = height * (1.0 - bite) + np.minimum(height, chips * 0.55 - 10.0) * bite
        if leaves:
            # Leaves of uneven thickness, some standing out.
            ends = np.sort(rng.uniform(0, h, 26))
            run = (y + 26.0 * noise(rng, h, w * 4, 300, 200)[:, :w] + 0.12 * (x - w / 2) * rng.uniform(-1, 1)) % h
            sheet = np.searchsorted(ends, run.ravel()).reshape(run.shape) % 26
            height += leaves * eased(-0.35, 0.25, noise(rng, h, w * 4, 200, 190)[:, :w]) * (rng.uniform(-5.5, 5.5, 26)[sheet])
        v = painted(height, 0.95, 1.0, 1.15)
        rim = np.exp(-((side - 13.0) / 4.5) ** 2) * (0.35 + 0.65 * noise(rng, h, w * 4, 30, 80)[:, :w])
        v = calmed(v, rng, 0.8 * np.clip(1.0 - side / 26.0, 0, 1), 0.36, (420, 260))
        v += 0.13 * np.clip(rim, 0, 1) * (x < w / 2) + 0.075 * np.clip(rim, 0, 1) * (x >= w / 2)
        v += brushwork(rng, h, w * 4, 40, 90)[:, :w] + rng.uniform(-0.025, 0.025, joints)[block]
        rgb = toned(v, 0.8 * noise(rng, h, w * 4, 160, 260)[:, :w], cool, bright)
        if leaves:
            # Lichen: round pale spots, gold and grey green.
            for tone, share in (((1.1, 1.02, 0.62), 0.74), ((0.86, 1.12, 0.98), 0.72)):
                spot = eased(share, share + 0.12, noise(rng, h, w * 4, 24, 24)[:, :w] * 0.62 + 0.5 * noise(rng, h, w * 4, 130, 130)[:, :w])
                rgb = rgb * (1.0 - 0.6 * spot[..., None]) + 0.6 * spot[..., None] * np.array(tone) * np.clip(v, 0.8, 1.2)[..., None]
        out[:, face * FACE:(face + 1) * FACE] = rgb
    for k in range(4):
        w = CAP
        yy, xx = np.mgrid[0:w, 0:w] - (w - 1) / 2.0
        far = np.hypot(xx, yy) / (w / 2.0)
        height = 0.4 * planes(rng, w, w, 4, 0.14, 1.0, 12.0) + 3.0 * noise(rng, w, w, 80, 80) - 6.0 * eased(0.8, 1.0, far)
        # One crack across it.
        way = rng.uniform(0, np.pi)
        line = xx * np.cos(way) + yy * np.sin(way) + 16.0 * noise(rng, w, w, 70, 70) + rng.uniform(-30, 30)
        height -= 7.0 * np.exp(-((line / 3.0) ** 2))
        v = 1.0 + (painted(height, 0.7, 0.9, 1.0) - 1.0) * np.maximum(0.45, eased(0.6, 0.95, far)) + brushwork(rng, w, w, 46, 46) + 0.05
        out[k * CAP:(k + 1) * CAP, 4 * FACE:] = toned(v, 0.7 * noise(rng, w, w, 90, 90), cool, bright)
    return out


def basalt(rng) -> np.ndarray:
    return column_sheet(rng, 0.0, 3, (0.96, 0.84, 1.1), (1.08, 0.98, 0.93))


def slate(rng) -> np.ndarray:
    stone = column_sheet(rng, 1.0, 3, (0.9, 0.93, 1.12), (1.04, 1.0, 0.97))
    return np.concatenate([stone, foliage(rng, SIDE, SIDE, 1700, (48, 100), 0.21, np.pi / 2, 0.24, (0.8, 0.94, 1.1), (1.06, 1.05, 0.9))], 1)


def tide(rng) -> np.ndarray:
    """Rock worn by the tide: a few broad bands that swell and pinch, soft hollows between them, hardly a line."""
    h = w = SIDE
    y = np.arange(h)[:, None].astype(float)
    count = 5
    run = y / h * count + 0.62 * noise(rng, h, w, 520, 420) + 0.1 * noise(rng, h, w, 150, 90)
    low = np.floor(run)
    t = run - low
    own = rng.uniform(-1, 1, count)[low.astype(int) % count]
    # Each band bellies out and is undercut at its foot (t grows downwards); here and there the undercut closes.
    shut = eased(-0.12, 0.5, noise(rng, h, w, 300, 170))      # more of them closed than open: rest between the lines
    height = (np.sin(np.clip(t * 1.08, 0, 1) * np.pi) ** 0.7) * 26.0 * (0.35 + 0.65 * shut) + own * 4.0 - 9.0 * shut * eased(0.84, 1.0, t)
    height += 16.0 * noise(rng, h, w, 260, 200) + 5.0 * noise(rng, h, w, 90, 60)
    _, _, ox, oy = cells(rng, h, w, 26, 1.5, 20.0)
    size = 62.0 + 26.0 * noise(rng, h, w, 260, 260)
    bowl = np.clip(1.0 - np.hypot(ox / 1.5, oy) / size, 0.0, 1.0)
    height -= 17.0 * eased(0.0, 0.5, noise(rng, h, w, 300, 300)) * bowl ** 0.7
    v = calmed(painted(height, 1.0, 0.7, 0.9), rng, 0.0, 0.5, (340, 260)) + brushwork(rng, h, w, 90, 40)
    rgb = toned(v, 0.9 * noise(rng, h, w, 300, 160), (0.88, 0.93, 1.14), (0.98, 1.03, 1.06))
    salt = eased(0.2, 0.8, noise(rng, h, w, 120, 26)) * np.exp(-((t - 0.3) / 0.16) ** 2)
    return rgb * (1.0 + 0.12 * salt[..., None])


def night(rng) -> np.ndarray:
    """Dark rock broken in planes with star dust in it, over a quarter of veined marble (the picture's top)."""
    w, high = SIDE, SIDE * 3 // 4
    h = SIDE
    height = planes(rng, h, w, 20, 0.36, 0.8, 18.0) + 0.45 * planes(rng, h, w, 110, 0.36, 0.8, 10.0) * eased(0.0, 0.4, noise(rng, h, w, 260, 260)) + 2.0 * noise(rng, h, w, 90, 90)
    v = calmed(painted(height, 1.0, 0.8, 1.2), rng, 0.0, 0.55) + brushwork(rng, h, w, 60, 60)
    rgb = toned(v, 0.9 * noise(rng, h, w, 200, 200), (0.86, 0.86, 1.18), (0.98, 1.02, 1.12))
    dust = np.zeros((h, w))
    band = eased(0.05, 0.75, noise(rng, h, w, 200, 130))
    for _ in range(620):
        px, py, r = int(rng.integers(0, w)), int(rng.integers(0, h)), rng.choice([1.0, 1.3, 1.7, 2.6], p=[0.45, 0.3, 0.19, 0.06])
        if rng.random() > band[py, px] + 0.08:
            continue
        yy, xx = np.mgrid[-7:8, -7:8]
        glow = np.exp(-(xx * xx + yy * yy) / (r * r)) + (0.5 * np.exp(-np.abs(xx * yy) / 1.2 - np.hypot(xx, yy) / 2.6) if r > 2 else 0.0)
        dust[(py + yy) % h, (px + xx) % w] = np.maximum(dust[(py + yy) % h, (px + xx) % w], glow)
    # The rock is painted dark (NIGHT) and its colours made up for it, so that the dust can shine.
    rgb = rgb * NIGHT
    rgb = rgb * (1.0 - dust[..., None]) + dust[..., None] * np.array([1.25, 1.33, 1.38])
    # The marble: pale, its veins grey blue with a thread of gold, a worn lip along its top.
    m = SIDE - high
    big = noise(rng, SIDE, w, 260, 150) + 0.45 * noise(rng, SIDE, w, 80, 60)
    vein = np.exp(-(big / 0.035) ** 2)
    thin = np.exp(-((noise(rng, SIDE, w, 150, 110) + 0.3 * noise(rng, SIDE, w, 40, 40)) / 0.02) ** 2)
    body = 0.97 + 0.05 * noise(rng, SIDE, w, 200, 120) + brushwork(rng, SIDE, w, 60, 40) * 0.7
    body = body - 0.2 * vein * eased(-0.3, 0.6, noise(rng, SIDE, w, 200, 200)) - 0.1 * thin
    marble = toned(body, 0.5 * noise(rng, SIDE, w, 240, 160), (0.84, 0.9, 1.1), (1.02, 1.0, 0.98))
    gold = thin * eased(0.2, 0.7, noise(rng, SIDE, w, 160, 160))
    marble = marble * (1.0 - 0.5 * gold[..., None]) + 0.5 * gold[..., None] * np.array([1.12, 0.92, 0.55])
    out = rgb.copy()
    out[:m] = marble[:m]
    blossom = foliage(rng, SIDE, SIDE, 430, (44, 66), 0.44, 0.0, 3.0, (0.84, 0.76, 1.1), (1.05, 1.0, 1.02), 5)
    return np.concatenate([out, blossom], 0)


def old(rng) -> np.ndarray:
    """Dressed stone, its tool marks worn soft, moss in its cracks; on the right half bark in long ropes."""
    h, w = SIDE, SIDE // 2
    height = 0.5 * planes(rng, h, w, 14, 0.22, 1.2, 26.0) + 5.0 * noise(rng, h, w, 120, 120) + 1.2 * noise(rng, h, w, 20, 9)
    _, near, _, _ = cells(rng, h, w, 7, 1.0, 40.0)
    seam = 1.0 - eased(0.0, 6.0, near + 2.0 * noise(rng, h, w, 20, 20))
    height -= 8.0 * seam
    v = calmed(painted(height, 0.9, 0.9, 1.0), rng, 0.0, 0.5) + brushwork(rng, h, w, 60, 50)
    stone = toned(v, 0.8 * noise(rng, h, w, 180, 180), (0.86, 0.96, 1.08), (1.0, 1.02, 1.0))
    moss = 0.85 * eased(0.62, 0.8, blur(seam, 9.0) * 1.3 + 0.3 * noise(rng, h, w, 34, 34) + 0.3 * noise(rng, h, w, 200, 200))
    leafy = (0.72 + 0.16 * noise(rng, h, w, 9, 9) + 0.12 * noise(rng, h, w, 40, 40))[..., None] * np.array([0.78, 1.08, 0.86])
    stone = stone * (1.0 - moss[..., None]) + leafy * moss[..., None]
    # Bark: ropes that part and join, a groove between them, cross cracks.
    x = np.arange(w)[None, :].astype(float)
    run = x / w * 7.0 + 0.62 * noise(rng, h, w, 260, 420) + 0.16 * noise(rng, h, w, 60, 130)
    t = run - np.floor(run)
    rope = np.sin(np.pi * t) ** 0.55
    height = 17.0 * rope + rng.uniform(-3, 3, 7)[np.floor(run).astype(int) % 7] + 2.2 * noise(rng, h, w, 12, 150)
    cross = 1.0 - eased(0.0, 0.05, np.abs(((np.arange(h)[:, None] / h * 9.0 + rng.uniform(0, 1, 7)[np.floor(run).astype(int) % 7] + 0.25 * noise(rng, h, w, 40, 200)) % 1.0) - 0.5))
    height -= 2.6 * cross * rope * eased(0.1, 0.5, noise(rng, h, w, 60, 160))
    v = painted(height, 1.0, 1.0, 1.1) + brushwork(rng, h, w, 24, 120)
    bark = toned(v, noise(rng, h, w, 120, 300), (0.9, 0.86, 1.12), (1.04, 1.0, 0.96))
    leaves = foliage(rng, SIDE, SIDE, 1300, (42, 74), 0.36, 0.0, 0.8, (0.78, 0.92, 1.12), (1.05, 1.06, 0.92))
    return np.concatenate([stone, bark, leaves], 1)


# The gorge's sheet, from its top: moss, moss hanging over the stone's edge, the stone (px).
GORGE_TALL, MOSS, FRINGE = 2048, 384, 256


def gorge(rng) -> np.ndarray:
    """River sandstone in beds thick and thin, each cut by its own upright joints, ledges between them, corners broken off; over
    it the moss of its ledges, and a strip where the moss hangs down over the stone."""
    h, w = GORGE_TALL, SIDE
    y = np.arange(h)[:, None].astype(float)
    x = np.arange(w)[None, :].astype(float)
    beds = 11
    thick = rng.uniform(0.55, 1.9, beds)
    tops = np.concatenate([[0.0], np.cumsum(thick) / thick.sum()]) * h
    run = (y + 30.0 * noise(rng, h, w, 460, 460) + 8.0 * noise(rng, h, w, 90, 90)) % h
    bed = np.clip(np.searchsorted(tops, run.ravel(), side="right").reshape(h, w) - 1, 0, beds - 1)
    into, left = run - tops[bed], tops[bed + 1] - run
    height = rng.uniform(-6, 6, beds)[bed] + 0.0
    joint = np.full((h, w), 1e9)
    block = np.zeros((h, w), int)
    bend = 26.0 * noise(rng, h, w, 120, 160)
    for b in range(beds):
        count = int(rng.integers(1, 4))
        cuts = np.sort((np.arange(count) + rng.uniform(-0.33, 0.33, count)) * w / count + rng.uniform(0, w)) % w
        cuts.sort()
        here = bed == b
        for k, c in enumerate(cuts):
            d = (x - c - bend + w / 2) % w - w / 2
            joint = np.where(here, np.minimum(joint, np.abs(d)), joint)
            nxt = (cuts[(k + 1) % count] - c) % w
            block = np.where(here & (((x - c - bend) % w) < nxt), b * 5 + k, block)
    height += rng.uniform(-4, 4, beds * 5)[block]
    rag = 4.0 * noise(rng, h, w, 40, 40)
    # Joints open and close along their way; under a ledge it is dark.
    wide_open = eased(-0.3, 0.3, noise(rng, h, w, 120, 200))
    height -= 12.0 * wide_open * (1.0 - eased(0.0, 10.0, joint + rag)) + 15.0 * eased(-0.5, 0.1, noise(rng, h, w, 260, 120)) * (1.0 - eased(0.0, 12.0, left + rag)) + 5.0 * (1.0 - eased(0.0, 14.0, into + rag))
    height += 0.85 * planes(rng, h, w, 46, 0.12, 1.3, 20.0) + 0.7 * planes(rng, h, w, 300, 0.15, 1.3, 10.0) * eased(0.0, 0.35, noise(rng, h, w, 180, 140))
    fine = (into / 24.0 + 0.8 * noise(rng, h, w, 300, 80)) % 1.0
    height += 2.4 * (fine - 0.5) * eased(0.1, 0.5, noise(rng, h, w, 260, 130))
    v = calmed(painted(height, 1.0, 0.95, 1.05), rng, 0.8 * np.clip(1.0 - np.minimum(left, into) / 26.0, 0, 1), 0.55, (320, 200)) + brushwork(rng, h, w, 90, 40) + rng.uniform(-0.035, 0.035, beds * 5)[block]
    rock = toned(v, 0.8 * noise(rng, h, w, 260, 150) + rng.uniform(-0.6, 0.6, beds)[bed], (0.9, 0.93, 1.1), (1.05, 1.01, 0.94))
    # Moss: soft cushions, lit on top, dark between. Its green comes from here: what lies on it has white for a colour.
    cushion = 9.0 * noise(rng, h, w, 74, 60) + 6.0 * noise(rng, h, w, 30, 26) + 1.6 * noise(rng, h, w, 9, 8)
    m = painted(cushion, 1.0, 1.0, 1.0) + 0.09 * noise(rng, h, w, 200, 150)
    warm = np.clip(0.5 + 0.7 * noise(rng, h, w, 200, 150), 0, 1)[..., None]
    moss = np.clip(m, 0.5, 1.4)[..., None] * (np.array([0.36, 0.56, 0.27]) * (1 - warm) + np.array([0.53, 0.66, 0.30]) * warm)
    out = rock.copy()
    out[:MOSS] = moss[:MOSS]
    # The fringe: tongues of moss of uneven length, their shadow on the stone under them.
    long = 70.0 + 95.0 * (0.5 + 0.5 * noise(rng, h, w, 150, 9000)[:1]) + 46.0 * noise(rng, h, w, 34, 9000)[:1] + 16.0 * noise(rng, h, w, 11, 9000)[:1]
    down = np.arange(FRINGE)[:, None].astype(float)
    cover = 1.0 - eased(-3.0, 3.0, down - long)
    shade = 0.42 * np.exp(-np.clip(down - long, 0, 200) / 16.0) * (down > long)
    tip = 1.0 - 0.3 * eased(-34.0, 0.0, down - long)
    strip = slice(MOSS, MOSS + FRINGE)
    out[strip] = rock[strip] * (1.0 - shade[..., None]) * (1.0 - cover[..., None]) + moss[strip] * tip[..., None] * cover[..., None]
    return out


STONES = {"basalt": (basalt, 61), "slate": (slate, 62), "tide": (tide, 63), "night": (night, 64), "old": (old, 65), "gorge": (gorge, 66)}
# What the pictures' plain stone is drawn at: rock_import.gd lifts the colours by the same (its LIFT).
PLAIN = 0.72


def save(rgb: np.ndarray, path: str) -> None:
    h, w, _ = rgb.shape
    image = bpy.data.images.new("stone", w, h, alpha=False)
    image.colorspace_settings.name = "sRGB"
    flat = np.ones((h, w, 4), np.float32)
    rgb = rgb.copy()
    rgb[:4, :4] = 1.0    # the plain corner (rock_kit.PLAIN)
    flat[..., :3] = np.clip(rgb * PLAIN, 0.0, 1.0)[::-1]
    image.pixels.foreach_set(flat.ravel())
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    print("STONE %s mean %.3f" % (path, float(np.clip(rgb, 0, 1.0 / PLAIN).mean())))


def main() -> None:
    own = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = own[own.index("--out") + 1]
    only = own[own.index("--only") + 1].split(",") if "--only" in own else list(STONES)
    os.makedirs(out, exist_ok=True)
    for name in only:
        paint, seed = STONES[name]
        save(paint(np.random.default_rng(seed)), os.path.join(out, name + ".png"))


main()
