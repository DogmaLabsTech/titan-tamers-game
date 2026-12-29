"""Paints the sheets every building is drawn with, into assets/story/buildings/paint/:
- house-colour.png: the trim sheet, 13 bands of painted building stuff (siding, brick, stone, shingles, wood...), each
  running on for ever along x. Most are pale, so a part's own vertex colour tints them; brick and stone bring their own colours
  (tint them near white). house-normal.png: the same bands' shallow relief.
- house-window.png and house-window-light.png: window panes by day (sky on the glass, curtains behind) and what shines
  through them at night, eight kinds.
- house-leaves.png: leaf and flower cards, cut out.

Run from the repo root (numpy; Blender's own Python, or bpy as a package):
  python3 scripts/story/blender/house_paint.py --out assets/story/buildings/paint [--only colour,window,leaves]
Painted, not photographic (docs/art-style.md): soft edges lit from above, colour that wanders a little, no dirt, no wear.
Every random choice comes from a fixed seed, so a rebuild paints the same pictures. house_kit.py lays the parts on the bands.
"""

import argparse
import os
import sys

import bpy
import numpy as np

SIZE = 2048
## Pixels per metre of wall.
TEXEL = 320
## Each band's edge pixels are repeated this far past it, so far-off (smaller) copies do not mix with the next band.
GUTTER = 3
## {band: height in pixels}, top to bottom.
HEIGHTS = {"siding": 240, "batten": 144, "brick": 250, "block": 240, "stone": 240, "shingle": 240, "scale": 128,
           "plaster": 144, "trim": 64, "grain": 96, "metal": 48, "louvre": 80, "plain": 32}
BANDS = {}
_row = GUTTER
for _name, _high in HEIGHTS.items():
    BANDS[_name] = (_row, _high)
    _row += _high + 2 * GUTTER
assert _row <= SIZE, _row
## Bands whose top and bottom meet, so a wall runs on over several of them. The others are one board across.
TILES = ("siding", "batten", "brick", "block", "stone", "shingle", "scale", "plaster")


def rgb(code: str) -> np.ndarray:
    return np.array([int(code[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def noise(rng, h: int, w: int, across: float, down: float) -> np.ndarray:
    """Soft noise, about -1 to 1, tiling both ways, its blots `across` px wide and `down` px high."""
    wave = np.fft.rfft2(rng.standard_normal((h, w)))
    fy = np.fft.fftfreq(h)[:, None] * down
    fx = np.fft.rfftfreq(w)[None, :] * across
    out = np.fft.irfft2(wave * np.exp(-2.0 * (fy * fy + fx * fx)), s=(h, w))
    return np.clip(out / (out.std() * 2.0 + 1e-9), -1.3, 1.3)


def ease(low: float, high: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def mix(a: np.ndarray, b: np.ndarray, t: np.ndarray) -> np.ndarray:
    return a + (b - a) * t[..., None]


def warmed(value: np.ndarray, warm: np.ndarray) -> np.ndarray:
    """Grey `value` as colour: warmer (more red, less blue) where `warm` is high, cooler where it is low."""
    return np.stack([value * (1.0 + 0.045 * warm), value * (1.0 + 0.004 * warm), value * (1.0 - 0.06 * warm)], axis=-1)


def grid(h: int, w: int) -> tuple:
    y, x = np.mgrid[0:h, 0:w].astype(float)
    return y + 0.5, x + 0.5


def strokes(rng, h: int, w: int, along: float = 60, across: float = 9) -> np.ndarray:
    """The brush: broad soft strokes with a little bristle."""
    return 0.6 * noise(rng, h, w, along, across) + 0.3 * noise(rng, h, w, along * 0.4, across * 0.35) + 0.25 * noise(rng, h, w, 140, 60)


def wood(rng, h: int, w: int, deep: float = 1.0) -> tuple:
    """(value, warmth, height) of planed wood, its grain along x."""
    y, x = grid(h, w)
    bend = 5.0 * noise(rng, h, w, 220, 60)
    for _ in range(max(w * h // 60000, 1)):
        kx, ky, size = rng.uniform(0, w), rng.uniform(0.25, 0.75) * h, rng.uniform(4, 7)
        dx = (x - kx + w / 2) % w - w / 2
        bend += np.sign(y - ky) * size * 1.5 * np.exp(-(dx / (size * 3.4)) ** 2) * np.exp(-np.abs(y - ky) / (size * 2.0))
    rows = noise(rng, h, w, 1100, 3.4)
    yy = np.clip(np.round(y - 0.5 - bend), 0, h - 1).astype(int)
    lines = np.take_along_axis(rows, yy, axis=0)
    dark = ease(0.5, 1.1, -lines)
    value = 0.9 + 0.045 * lines * deep - 0.12 * dark * deep + 0.03 * noise(rng, h, w, 160, 20)
    return value, 0.5 * noise(rng, h, w, 260, 40) + 0.8 * dark, 0.5 + 0.12 * lines - 0.3 * dark


# ---------------------------------------------------------------- the bands: each gives (colour, height 0..1, depth in px)
def siding(rng, h: int, w: int) -> tuple:
    """Lap boards, four high: each leans out to a round lower lip that shades the next."""
    n = 4
    each = h // n
    colour, high = [], []
    for _ in range(n):
        y, x = grid(each, w)
        wob = 0.9 * noise(rng, each, w, 150, 400)
        t = np.clip((y + wob) / each, 0.0, 1.0)
        v = 0.905 + 0.035 * t
        warm = 0.5 * noise(rng, each, w, 300, 60)
        # Boards butt together here and there, and each length has a tone of its own.
        cuts = np.sort(rng.uniform(0, w, 3))
        piece = np.searchsorted(cuts, x[0]) % 3
        v += (rng.uniform(-0.028, 0.028, 3)[piece])[None, :]
        warm += (rng.uniform(-0.7, 0.7, 3)[piece])[None, :]
        v += 0.03 * strokes(rng, each, w, 120, 8)
        near = np.min(np.abs((x[0][None, :] - cuts[:, None] + w / 2) % w - w / 2), axis=0)
        seam = np.exp(-((near / 1.6) ** 2))[None, :] * ease(0.08, 0.2, t)
        lip = np.exp(-(((t - 0.925) / 0.035) ** 2))
        under = 1.0 - ease(0.0, 0.17, t)
        edge = ease(0.955, 0.995, t)
        v = v + 0.085 * lip - 0.26 * under - 0.3 * edge - 0.2 * seam
        colour.append(warmed(v, warm + 0.9 * under))
        high.append(ease(0.0, 0.93, t) * 0.75 + 0.25 * np.sqrt(np.clip(1 - ((t - 0.86) / 0.14).clip(0, 1) ** 2, 0, 1)) - 0.15 * seam)
    return np.concatenate(colour), np.concatenate(high), 7.0


def batten(rng, h: int, w: int) -> tuple:
    """Upright boards with a batten over each joint."""
    n = 24
    y, x = grid(h, w)
    at = x / w * n
    k = np.floor(at).astype(int) % n
    f = (at - np.floor(at)) * w / n
    wide = w / n
    grainy = 0.6 * noise(rng, h, w, 6.0, 900) + 0.3 * noise(rng, h, w, 20, 100)
    v = 0.9 + 0.035 * grainy + rng.uniform(-0.04, 0.04, n)[k] + 0.02 * noise(rng, h, w, 60, 120)
    warm = rng.uniform(-0.6, 0.6, n)[k] + 0.4 * noise(rng, h, w, 80, 200)
    off = np.abs(f - wide / 2 + 0.7 * noise(rng, h, w, 40, 120))
    strip = 1.0 - ease(9.0, 11.0, off)
    side = np.exp(-(((off - 12.5) / 2.6) ** 2))
    lit = np.exp(-(((off - 8.0) / 1.8) ** 2)) * strip
    v = v + 0.035 * strip - 0.24 * side + 0.05 * lit
    return warmed(v, warm + side), 0.25 + 0.75 * strip * (1 - 0.25 * (off / 10.0).clip(0, 1) ** 2) + 0.05 * grainy, 6.0


def rounded(x: np.ndarray, y: np.ndarray, half_x: np.ndarray, half_y, r: float) -> np.ndarray:
    """How far inside a rounded box each point is (px, below 0 outside)."""
    qx, qy = np.abs(x) - half_x + r, np.abs(y) - half_y + r
    return r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def courses(rng, h: int, w: int, rows: list, wide: tuple, gap: float, r: float, tones: list, joint: str, each_even: bool) -> tuple:
    """Stones or bricks in rows: (colour, height, where the joints are)."""
    y, x = grid(h, w)
    wx = x + 1.6 * noise(rng, h, w, 26, 26)
    wy = y + 1.3 * noise(rng, h, w, 34, 20)
    colour = np.tile(rgb(joint), (h, w, 1)) * (1.0 + 0.05 * noise(rng, h, w, 9, 9) + 0.05 * noise(rng, h, w, 60, 30))[..., None]
    high = 0.06 + 0.04 * noise(rng, h, w, 7, 7)
    inside_all = np.zeros((h, w))
    top = 0.0
    for r_i, tall in enumerate(rows):
        if each_even:
            count = int(round(w / wide[0]))
            starts = (np.arange(count) + 0.5 * (r_i % 2)) * w / count
            sizes = np.full(count, w / count)
        else:
            cuts = [0.0]
            while cuts[-1] < w - wide[1] * 1.2:
                cuts.append(cuts[-1] + rng.uniform(*wide))
            cuts = np.array(cuts) + rng.uniform(0, w)
            sizes = np.diff(np.append(cuts, cuts[0] + w))
            starts = cuts
        band = (y > top - 3) & (y < top + tall + 3)
        ys = slice(max(int(top) - 3, 0), min(int(top + tall) + 4, h))
        for s, size in zip(starts, sizes):
            mid = s + size / 2
            dx = (wx[ys] - mid + w / 2) % w - w / 2
            dy = wy[ys] - (top + tall / 2)
            d = rounded(dx, dy, size / 2 - gap / 2, tall / 2 - gap / 2, r)
            cover = ease(-0.6, 0.9, d)
            tone = rgb(tones[rng.integers(len(tones))]) * rng.uniform(0.93, 1.06)
            rim_top = np.exp(-(((d - 2.2) / 2.0) ** 2)) * ease(0.0, -0.8, dy / tall * 2)
            rim_low = np.exp(-(((d - 1.6) / 2.6) ** 2)) * ease(0.1, 0.9, dy / tall * 2)
            face = 1.0 + 0.05 * (-dy / tall) + 0.16 * rim_top - 0.16 * rim_low
            colour[ys] = mix(colour[ys], tone[None, None, :] * face[..., None], cover)
            high[ys] = high[ys] * (1 - cover) + cover * (0.55 + 0.4 * ease(0, 7, d) + 0.1 * rng.uniform(-1, 1))
            inside_all[ys] = np.maximum(inside_all[ys], cover)
        top += tall
    brush = 0.05 * strokes(rng, h, w, 34, 10) + 0.025 * noise(rng, h, w, 6, 5)
    colour = colour * (1.0 + brush * (0.4 + 0.6 * inside_all))[..., None]
    # The joint is deepest just under a stone.
    shade = np.clip(np.roll(inside_all, 3, axis=0) - inside_all, 0, 1)
    colour *= (1.0 - 0.3 * shade)[..., None]
    return colour, high + 0.05 * noise(rng, h, w, 12, 10) * inside_all, inside_all


def brick(rng, h: int, w: int) -> tuple:
    tones = ["b85c42", "b05038", "c06a4c", "a84a36", "bd6246", "b4553e", "9e4634", "c87a58"]
    c, high, _ = courses(rng, h, w, [h / 10] * 10, (78.8, 0), 4.6, 3.5, tones, "dcc8ac", True)
    return c, high, 5.0


def block(rng, h: int, w: int) -> tuple:
    tones = ["d8cbb2", "cfc0a6", "e0d5bf", "c9bda8", "d4c4a4", "ccc4b6", "dccdb0"]
    c, high, _ = courses(rng, h, w, [75, 90, 75], (90, 190), 5.0, 7.0, tones, "a3937c", False)
    return c, high, 6.0


def stone(rng, h: int, w: int) -> tuple:
    """Rounded field stones fitted together."""
    cells = 150
    pts = np.stack([rng.uniform(0, w, cells), rng.uniform(0, h, cells)], axis=1)
    y, x = grid(h, w)
    for _ in range(3):
        near, _ = _cells(x[::4, ::4], y[::4, ::4] * 1.0, pts, h, w)
        for k in range(cells):
            hit = near == k
            if hit.any():
                dx = (x[::4, ::4][hit] - pts[k, 0] + w / 2) % w - w / 2
                dy = (y[::4, ::4][hit] - pts[k, 1] + h / 2) % h - h / 2
                pts[k] = (pts[k] + [dx.mean(), dy.mean()]) % [w, h]
    wx, wy = x + 4.0 * noise(rng, h, w, 40, 40), y + 4.0 * noise(rng, h, w, 40, 40)
    near, edge = _cells(wx, wy, pts, h, w)
    tones = np.array([rgb(t) for t in ["b4a996", "a39b8f", "c2b49b", "9c9a98", "b8ab9c", "a89a84", "aeaeb0", "c8bca6"]])
    pick = rng.integers(len(tones), size=cells)
    light = rng.uniform(0.93, 1.07, cells)
    dy = (wy - pts[near, 1] + h / 2) % h - h / 2
    dx = (wx - pts[near, 0] + w / 2) % w - w / 2
    cover = ease(1.8, 4.4, edge)
    face = 1.0 - 0.0045 * dy - 0.0012 * dx + 0.13 * np.exp(-(((edge - 7) / 3.5) ** 2)) * ease(4, -14, dy) - 0.13 * np.exp(-(((edge - 5) / 4) ** 2)) * ease(-2, 16, dy)
    colour = tones[pick[near]] * (light[near] * face)[..., None]
    colour = colour * (1.0 + 0.06 * strokes(rng, h, w, 30, 14) + 0.02 * noise(rng, h, w, 5, 5))[..., None]
    joint = rgb("7d7264") * (1.0 + 0.08 * noise(rng, h, w, 10, 10))[..., None]
    return mix(joint, colour, cover), 0.05 + 0.95 * np.sqrt(ease(1.0, 20.0, edge)) * cover, 9.0


def _cells(x: np.ndarray, y: np.ndarray, pts: np.ndarray, h: int, w: int) -> tuple:
    """Each point's nearest stone and how far it is from that stone's edge (px)."""
    first, second = np.full(x.shape, 1e9), np.full(x.shape, 1e9)
    who = np.zeros(x.shape, dtype=int)
    for k, (px, py) in enumerate(pts):
        dx = (x - px + w / 2) % w - w / 2
        dy = ((y - py + h / 2) % h - h / 2) * 1.28
        d = np.hypot(dx, dy)
        closer = d < first
        second = np.where(closer, first, np.minimum(second, d))
        who = np.where(closer, k, who)
        first = np.where(closer, d, first)
    return who, (second - first) * 0.62


def shingle(rng, h: int, w: int) -> tuple:
    """Three courses of split shingles, their thick lower ends uneven, each shading the course below."""
    n = 3
    each = h // n
    y, x = grid(h, w)
    value, warm, high = np.zeros((h, w)), np.zeros((h, w)), np.zeros((h, w))
    # Painted from the top course down, each one's ends reaching over the next (it wraps).
    lay = []
    for r in range(n):
        cuts = [0.0]
        while cuts[-1] < w - 105:
            cuts.append(cuts[-1] + rng.uniform(52, 104))
        cuts = np.array(cuts) + rng.uniform(0, w)
        sizes = np.diff(np.append(cuts, cuts[0] + w))
        lay.append((cuts, sizes, rng.uniform(-6, 5, len(cuts)), rng.uniform(-0.08, 0.06, len(cuts)), rng.uniform(-0.8, 0.8, len(cuts))))
    grainy = 0.55 * noise(rng, h, w, 7.0, 500) + 0.25 * noise(rng, h, w, 22, 90)
    wob = 1.2 * noise(rng, h, w, 14, 60)
    low_edge = np.zeros((n, w))
    look = []
    for r in range(n):
        cuts, sizes, ends, tone, hue = lay[r]
        k = np.searchsorted(cuts, (x[0] - cuts[0]) % w + cuts[0], side="right") - 1
        f = ((x[0] - cuts[0]) % w + cuts[0]) - cuts[k]
        side = np.minimum(f, sizes[k] - f)
        round_end = 5.0 * (1.0 - ease(0.0, 9.0, side))
        low_edge[r] = (r + 1) * each - 7 + ends[k] - round_end
        look.append((side, tone[k], hue[k]))
    for r in range(n):
        above = (r - 1) % n
        yy = y - (h if False else 0.0)
        top = low_edge[above] - (h if r == 0 else 0)
        end = low_edge[r]
        inside = (yy >= top[None, :]) & (yy < end[None, :])
        if r == n - 1:
            pass
        side, tone, hue = look[r]
        down = yy - top[None, :]
        t = np.clip(down / np.maximum(end - top, 1)[None, :], 0, 1)
        v = 0.86 + tone[None, :] + 0.05 * grainy + 0.05 * t
        gap = 1.0 - ease(1.2, 3.4, side[None, :] + wob)
        lip = np.exp(-(((end[None, :] - yy - 4.5) / 3.0) ** 2))
        under = 1.0 - ease(0.0, 15.0, down)
        v = v + 0.11 * lip * (1 - gap) - 0.3 * under - 0.34 * gap
        value = np.where(inside, v, value)
        warm = np.where(inside, hue[None, :] * 1.1 + 0.4 * under + 0.3 * grainy, warm)
        high = np.where(inside, 0.2 + 0.75 * t - 0.45 * gap + 0.05 * grainy, high)
    # What hangs over the bottom edge of the band is the last course's; the rows under it belong to the first.
    left = value == 0
    if left.any():
        end = low_edge[n - 1]
        down = y - end[None, :]
        side, tone, hue = look[0]
        v = 0.86 + tone[None, :] + 0.05 * grainy - 0.3 * (1.0 - ease(0.0, 15.0, down)) - 0.34 * (1.0 - ease(1.2, 3.4, side[None, :] + wob))
        value, warm, high = np.where(left, v, value), np.where(left, hue[None, :], warm), np.where(left, 0.2, high)
    return warmed(value, warm), high, 9.0


def scale(rng, h: int, w: int) -> tuple:
    """Two rows of fish-scale shingles."""
    y, x = grid(h, w)
    each, wide = h // 2, 64.0
    value, warm, high = np.full((h, w), -1.0), np.zeros((h, w)), np.zeros((h, w))
    count = int(w / wide)
    tone = rng.uniform(-0.06, 0.05, (2, count))
    hue = rng.uniform(-0.1, 1, (2, count))
    for row in (2, 1, 0, -1):          # the lowest first: each row lies over the one below
        r = row % 2
        fx = x / wide + 0.5 * r
        k = np.floor(fx).astype(int) % count
        dx = (fx - np.floor(fx) - 0.5) * wide
        end = (row + 1) * each + 8.0
        d = np.minimum(29.5 - np.abs(dx), 1e9)
        dy = y - (end - 32)
        round_d = np.where(dy > 0, 31.0 - np.hypot(dx, dy), 31.0 - np.abs(dx))
        inside = (round_d > 0) & (y < end) & (y > end - 2.2 * each)
        lip = np.exp(-(((round_d - 4.0) / 2.6) ** 2)) * ease(-6, 14, dy)
        gap = 1.0 - ease(0.4, 2.4, round_d)
        top = y - (end - each - 6)
        v = 0.89 + tone[r][k] + 0.1 * lip - 0.24 * gap + 0.04 * np.clip(dy / 32, -1, 1)
        value = np.where(inside, v, value)
        warm = np.where(inside, hue[r][k], warm)
        high = np.where(inside, np.clip(0.3 + 0.6 * (dy + 40) / 72, 0, 1) - 0.4 * gap, high)
    # The shade each row throws on the one under it.
    cover = np.where(value < 0, 0.0, 1.0)
    value = np.where(value < 0, 0.6, value)
    drop = np.clip(np.roll(high, 6, axis=0) - high, 0, 1)
    value = value - 0.4 * drop
    value += 0.03 * noise(rng, h, w, 5, 120)
    return warmed(value, warm), high * cover, 8.0


def plaster(rng, h: int, w: int) -> tuple:
    """Lime plaster laid on by hand: broad soft sweeps of the trowel."""
    a, b = noise(rng, h, w, 70, 26), noise(rng, h, w, 34, 40)
    v = 0.93 + 0.035 * a + 0.022 * b + 0.012 * noise(rng, h, w, 7, 5) + 0.02 * noise(rng, h, w, 200, 70)
    lip = np.clip(np.roll(a, 2, axis=0) - a, -0.2, 0.2)
    return warmed(v + 0.12 * lip, 0.8 * noise(rng, h, w, 160, 70)), 0.5 + 0.3 * a + 0.2 * b, 2.2


def trim(rng, h: int, w: int) -> tuple:
    """One painted board: a light upper edge, a soft dark lower one, the brush along it."""
    y, _ = grid(h, w)
    v, warm, high = wood(rng, h, w, 0.35)
    t = y / h
    v = v + 0.03 + 0.05 * np.exp(-(((t - 0.09) / 0.05) ** 2)) - 0.11 * ease(0.86, 1.0, t) - 0.08 * (1 - ease(0.0, 0.05, t))
    return warmed(v, 0.5 * warm), 0.6 + 0.1 * high - 0.5 * ease(0.93, 1.0, t) - 0.5 * (1 - ease(0.0, 0.07, t)), 3.0


def grain(rng, h: int, w: int) -> tuple:
    """One plank of bare wood."""
    y, _ = grid(h, w)
    v, warm, high = wood(rng, h, w, 1.15)
    t = y / h
    v = v + 0.06 * np.exp(-(((t - 0.07) / 0.04) ** 2)) - 0.2 * ease(0.9, 1.0, t) - 0.14 * (1 - ease(0.0, 0.04, t))
    return warmed(v, warm), high - 0.4 * ease(0.94, 1.0, t) - 0.4 * (1 - ease(0.0, 0.06, t)), 4.0


def metal(rng, h: int, w: int) -> tuple:
    v = 0.93 + 0.03 * noise(rng, h, w, 180, 10) + 0.02 * noise(rng, h, w, 40, 4)
    return warmed(v, -0.5 + 0.5 * noise(rng, h, w, 200, 30)), np.full((h, w), 0.5), 1.0


def louvre(rng, h: int, w: int) -> tuple:
    """A shutter lying on its side: its height along x, its two stiles along the band's edges, slats between."""
    y, x = grid(h, w)
    period = w / 114.0
    f = (x / period) % 1.0
    t = y / h
    stile = np.maximum(1.0 - ease(0.13, 0.155, t), ease(0.845, 0.87, t))
    v = 0.93 - 0.3 * ease(0.68, 0.98, f) + 0.06 * np.exp(-(((f - 0.12) / 0.12) ** 2)) - 0.1 * f
    v = v * (1 - stile) + stile * (0.95 + 0.03 * noise(rng, h, w, 200, 8))
    inner = np.exp(-(((t - 0.165) / 0.018) ** 2)) + np.exp(-(((t - 0.835) / 0.018) ** 2))
    v = v - 0.2 * inner - 0.12 * ease(0.95, 1.0, t) - 0.06 * (1 - ease(0.0, 0.04, t)) + 0.02 * noise(rng, h, w, 60, 6)
    return warmed(v, 0.4 * noise(rng, h, w, 200, 40)), (1 - f) * 0.5 * (1 - stile) + 0.85 * stile, 4.0


def plain(rng, h: int, w: int) -> tuple:
    v = 0.945 + 0.02 * noise(rng, h, w, 120, 40) + 0.012 * noise(rng, h, w, 20, 8)
    return warmed(v, 0.5 * noise(rng, h, w, 160, 30)), np.full((h, w), 0.5), 0.0


PAINTERS = {"siding": siding, "batten": batten, "brick": brick, "block": block, "stone": stone, "shingle": shingle, "scale": scale,
            "plaster": plaster, "trim": trim, "grain": grain, "metal": metal, "louvre": louvre, "plain": plain}


def relief(high: np.ndarray, depth: float, wrap: bool) -> np.ndarray:
    """A normal picture (OpenGL's way up: green points up the picture) of `high` standing `depth` px tall."""
    pad = high if not wrap else np.concatenate([high[-2:], high, high[:2]])
    if not wrap:
        pad = np.concatenate([high[:1], high[:1], high, high[-1:], high[-1:]])
    soft = (np.roll(pad, 1, 1) + 2 * pad + np.roll(pad, -1, 1)) / 4
    soft[1:-1] = (soft[:-2] + 2 * soft[1:-1] + soft[2:]) / 4
    gx = (np.roll(soft, -1, 1) - np.roll(soft, 1, 1)) / 2 * depth
    gy = np.gradient(soft, axis=0) * depth
    gx, gy = gx[2:-2], gy[2:-2]
    n = np.stack([-gx, gy, np.ones_like(gx)], axis=-1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5


def sheet(out: str) -> None:
    colour = np.full((SIZE, SIZE, 3), 0.9)
    normal = np.tile(np.array([0.5, 0.5, 1.0]), (SIZE, SIZE, 1))
    for i, (name, (top, tall)) in enumerate(BANDS.items()):
        c, high, depth = PAINTERS[name](np.random.default_rng(100 + i), tall, SIZE)
        n = relief(high, depth, name in TILES)
        for picture, part in ((colour, c), (normal, n)):
            picture[top:top + tall] = part
            for g in range(1, GUTTER + 1):
                picture[top - g] = part[-g] if name in TILES else part[0]
                picture[top + tall + g - 1] = part[g - 1] if name in TILES else part[-1]
        print("HOUSE-PAINT band %-8s rows %d..%d mean %.3f" % (name, top, top + tall, c.mean()))
    save("house-colour", colour, out)
    save("house-normal", normal, out)


# ---------------------------------------------------------------- windows
PANE = 512
## The kinds of window, in the sheet's order (4 across, 2 down).
PANES = ["lamp", "plant", "cafe", "cat", "books", "shop", "hall", "works"]


def disc(x, y, cx, cy, rx, ry, soft=0.02) -> np.ndarray:
    return 1.0 - ease(1.0 - soft / rx, 1.0 + soft / rx, np.hypot((x - cx) / rx, (y - cy) / ry))


def slab(x, y, x0, x1, y0, y1, soft=0.004) -> np.ndarray:
    return ease(x0 - soft, x0 + soft, x) * (1 - ease(x1 - soft, x1 + soft, x)) * ease(y0 - soft, y0 + soft, y) * (1 - ease(y1 - soft, y1 + soft, y))


def curtain(x, y, side: int, wide: float, tie: float) -> tuple:
    """A curtain hanging at one side (-1 left, 1 right), gathered in at height `tie` (0: straight): (cover, its folds)."""
    u = x if side < 0 else 1.0 - x
    if tie > 0:
        reach = wide * np.where(y < tie, 1.0 - 0.72 * ease(0.0, 1.0, y / tie) ** 1.6, 0.28 + 0.34 * ease(0.0, 1.0, (y - tie) / (1.0 - tie)))
    else:
        reach = np.full_like(y, wide)
    cover = 1.0 - ease(-0.006, 0.006, u - reach - 0.006 * np.sin(y * 9.0))
    folds = np.sin(u / np.maximum(reach, 0.02) * 15.0 + 0.6 * np.sin(y * 4.0))
    return cover, folds


def pane(rng, kind: str) -> tuple:
    """One window: (by day, the light that shines through it at night)."""
    n = PANE
    y, x = grid(n, n)
    x, y = x / n, y / n
    # The room behind: dark and cool by day; by night a warm wall, brightest round its lamp.
    day = mix(np.tile(rgb("7597a4"), (n, n, 1)), np.tile(rgb("566d78"), (n, n, 1)), ease(0.1, 0.95, y))
    lamp_at = {"lamp": (0.66, 0.56), "plant": (0.4, 0.4), "cafe": (0.5, 0.25), "cat": (0.62, 0.5), "books": (0.3, 0.45),
               "shop": (0.5, 0.05), "hall": (0.5, 0.36), "works": (0.5, 0.75)}[kind]
    far = np.hypot((x - lamp_at[0]) * 1.0, y - lamp_at[1])
    glow = 0.2 + 0.8 * np.exp(-((far / 0.46) ** 2))
    night = mix(np.tile(rgb("c9702c"), (n, n, 1)), np.tile(rgb("ffd58a"), (n, n, 1)), glow ** 1.3) * (0.42 + 0.58 * glow)[..., None]
    mottle = 1.0 + 0.04 * noise(rng, n, n, 60, 60)[..., None]

    def put(cover, by_day: str, by_night: str, shade=1.0) -> None:
        nonlocal day, night
        s = shade[..., None] if isinstance(shade, np.ndarray) else shade
        day = mix(day, rgb(by_day)[None, None, :] * s, cover)
        night = mix(night, rgb(by_night)[None, None, :] * s, cover)

    def drapes(cloth: str, lit: str, wide: float, tie: float) -> None:
        for side in (-1, 1):
            cover, folds = curtain(x, y, side, wide, tie)
            put(cover, cloth, lit, 0.86 + 0.13 * folds - 0.12 * y)
        if tie > 0:
            for side in (-1, 1):
                u = x if side < 0 else 1 - x
                put(slab(u, y, -0.1, wide * 0.31, tie - 0.018, tie + 0.018), "b98a4a", "b5712c")

    def pot(cx: float, foot: float, size: float) -> None:
        for _ in range(26):
            a, r = rng.uniform(-2.9, -0.2), rng.uniform(0.3, 1.0) * size
            lx, ly = cx + np.cos(a) * r * 0.9, foot - size * 0.75 + np.sin(a) * r
            put(disc(x, y, lx, ly, size * rng.uniform(0.14, 0.24), size * rng.uniform(0.1, 0.17)), ["3f7a3a", "55944a", "6cab56"][rng.integers(3)],
                ["4a4a1c", "5c5a20", "3c3a16"][rng.integers(3)])
        put(slab(x, y, cx - size * 0.36, cx + size * 0.36, foot - size * 0.62, foot), "c0714a", "6d3416")
        put(slab(x, y, cx - size * 0.42, cx + size * 0.42, foot - size * 0.72, foot - size * 0.56), "d38560", "8a451e")

    def shelf(at: float, things: int, colours: list) -> None:
        put(slab(x, y, 0.03, 0.97, at, at + 0.022), "7a5a3c", "7a3f16")
        cx = 0.08
        while cx < 0.92:
            wide = rng.uniform(0.045, 0.085)
            tall = rng.uniform(0.09, 0.17)
            c = colours[rng.integers(len(colours))]
            dim = rgb(c) * rgb("f0a050")
            code = "".join("%02x" % int(v * 255) for v in dim)
            put(slab(x, y, cx, cx + wide, at - tall, at), c, code, 1.0 - 0.25 * ease(cx, cx + wide, x))
            if things == 1:
                put(slab(x, y, cx + wide * 0.15, cx + wide * 0.85, at - tall - 0.02, at - tall), "d8b46a", "b87a30")
            cx += wide + rng.uniform(0.012, 0.05)

    if kind == "lamp":
        side = 1.0 - 0.3 * np.abs((x - 0.645) / 0.06)
        put(disc(x, y, 0.66, 0.78, 0.05, 0.085, 0.01), "5f96a8", "7a4a22", side)        # a round pottery foot
        put(slab(x, y, 0.65, 0.67, 0.6, 0.72), "b08a4e", "7a4216")
        put(slab(x, y, 0.3, 1.02, 0.86, 0.89), "9a7048", "8a4c1c", 1.08 - 0.1 * x)
        put(slab(x, y, 0.33, 0.99, 0.89, 1.1), "7a5636", "5e2e10", 1.0 - 0.3 * (y - 0.89))
        for bx, code, tall in ((0.42, "c8584a", 0.045), (0.42, "e0b458", 0.022)):
            put(slab(x, y, bx - 0.055, bx + 0.05, 0.86 - tall, 0.86), code, "9a5420")
        t = (y - 0.42) / 0.2
        shade = ease(0, 0.03, t) * (1 - ease(0.97, 1.0, t)) * (1 - ease(-0.006, 0.006, np.abs(x - 0.66) - (0.065 + 0.065 * t)))
        put(shade, "f6e2b4", "fff2c8", 1.06 - 0.9 * np.abs(x - 0.645) - 0.12 * (1 - t))
        put(shade * (1 - ease(0.02, 0.07, t)), "c79a5a", "e0a050")
        drapes("f4ead8", "f7b765", 0.36, 0.62)
    elif kind == "plant":
        put(slab(x, y, 0.58, 0.8, 0.2, 0.42), "7f5f3e", "7a4018")
        put(slab(x, y, 0.6, 0.78, 0.22, 0.4), "93b7c4", "d99a50")
        pot(0.42, 0.985, 0.3)
        drapes("f1dcd0", "f5a860", 0.27, 0.0)
    elif kind == "cafe":
        shelf(0.4, 1, ["d96c5a", "f0c25a", "7fb48a", "7fa6cc", "f2ead8"])
        fold = np.sin(x * 46.0 + 0.8 * np.sin(y * 7))
        hem = 0.965 + 0.012 * np.cos(x * 70)
        put(slab(x, y, -0.1, 1.1, 0.52, 2.0) * (1 - ease(hem - 0.004, hem + 0.004, y)), "f7f1e4", "f9c277", 0.9 + 0.09 * fold - 0.08 * y)
        put(slab(x, y, -0.1, 1.1, 0.5, 0.522), "c79a52", "a8641f")
        for k in range(12):
            put(disc(x, y, (k + 0.5) / 12, 0.9, 0.016, 0.016), "d9826e", "c76a34")
    elif kind == "cat":
        put(slab(x, y, -0.1, 1.1, -0.1, 0.34), "efe3cb", "eaa757", 0.94 + 0.05 * np.sin(y * 60))
        put(slab(x, y, -0.1, 1.1, 0.335, 0.36), "c9b48c", "b06c28")
        put(disc(x, y, 0.5, 0.38, 0.018, 0.03), "b98a4a", "8a4c1a")
        body = np.maximum(disc(x, y, 0.36, 0.86, 0.13, 0.17), disc(x, y, 0.33, 0.67, 0.085, 0.08))
        for ear in (-1, 1):
            body = np.maximum(body, disc(x, y, 0.33 + ear * 0.052, 0.6, 0.026, 0.045))
        tail = np.exp(-(((np.hypot(x - 0.53, y - 0.9) - 0.09) / 0.018) ** 2)) * ease(0.88, 0.9, 1.8 - y)
        put(np.maximum(body, np.clip(tail * 1.4, 0, 1)), "4b3a3a", "2a1208")
        put(np.maximum(disc(x, y, 0.302, 0.665, 0.011, 0.014), disc(x, y, 0.358, 0.665, 0.011, 0.014)), "e8d06a", "ffd860")
    elif kind == "books":
        for at in (0.3, 0.58, 0.86):
            shelf(at, 0, ["a8483c", "3f6c8c", "d8b25a", "5a8a5c", "8a5f8c", "e6dcc4", "c8794a"])
        drapes("dfe6da", "eeb060", 0.2, 0.0)
    elif kind == "shop":
        for at in (0.36, 0.64, 0.92):
            shelf(at, 1, ["e4604e", "f5c04c", "62b58a", "5a9bd6", "e88bb0", "f4ead6", "9a78c8"])
        for cx in (0.2, 0.5, 0.8):
            put(slab(x, y, cx - 0.003, cx + 0.003, -0.1, 0.07), "3a3a3c", "4a2a12")
            put(disc(x, y, cx, 0.09, 0.05, 0.03), "f3e2b4", "fff4d0")
    elif kind == "hall":
        put(slab(x, y, 0.3, 0.7, 0.55, 1.1), "4a3a34", "9c5a26")
        put(slab(x, y, 0.497, 0.503, -0.1, 0.27), "2a2a2c", "4a2a12")
        put(disc(x, y, 0.5, 0.33, 0.085, 0.075), "f2deb0", "fff3cc")
    elif kind == "works":
        for cx in (0.2, 0.52, 0.83):
            put(slab(x, y, cx - 0.02, cx + 0.02, -0.1, 1.1), "3a3f48", "8a451a")
        put(slab(x, y, -0.1, 1.1, 0.3, 0.335), "3a3f48", "8a451a")
        put(disc(x, y, 0.5, 0.9, 0.3, 0.2, 0.2), "7c5a48", "ffc060")
    # The sky on the glass: bright at the top, two broad slanting streaks. Only by day.
    slant = x + 0.55 * y
    streak = np.maximum(ease(0.36, 0.44, slant) * (1 - ease(0.6, 0.7, slant)), 0.7 * ease(0.76, 0.8, slant) * (1 - ease(0.85, 0.9, slant)))
    sky = 0.3 * (1 - ease(0.0, 0.8, y)) + 0.24 * streak * (1 - 0.6 * y)
    day = day + (rgb("cfe9f4")[None, None, :] - day) * sky[..., None]
    # The frame's soft shade over the glass's edges, deepest at the top.
    rim = np.minimum(np.minimum(x, 1 - x), np.minimum(y * 0.6, (1 - y) * 1.6))
    day *= (0.62 + 0.38 * ease(0.0, 0.075, rim))[..., None]
    night *= (0.6 + 0.4 * ease(0.0, 0.09, rim))[..., None]
    # The game's own light brings the amber (DayCycle, HearthScenery): here it is only a little warm.
    grey = (night * np.array([0.35, 0.5, 0.15])).sum(-1, keepdims=True)
    night = (grey + (night - grey) * 0.5) * (0.7 + 1.0 * grey) * np.array([1.0, 1.04, 0.55])
    return day * mottle, night * mottle


def windows(out: str) -> None:
    day, night = np.zeros((PANE * 2, PANE * 4, 3)), np.zeros((PANE * 2, PANE * 4, 3))
    for i, kind in enumerate(PANES):
        r, c = (i // 4) * PANE, (i % 4) * PANE
        d, l = pane(np.random.default_rng(300 + i), kind)
        day[r:r + PANE, c:c + PANE], night[r:r + PANE, c:c + PANE] = d, l
    save("house-window", day, out)
    save("house-window-light", (night[::2, ::2] + night[1::2, ::2] + night[::2, 1::2] + night[1::2, 1::2]) / 4, out)


# ---------------------------------------------------------------- leaves
LEAF = 256
## The leaf sheet's cards, 4 across and 4 down. Green is as painted; tint a card by its vertex colour near white.
LEAVES = ["bush", "bush2", "ivy", "strand", "fern", "tuft", "lavender", "pink", "daisy", "geranium", "hydrangea", "hosta",
          "autumn", "rose", "moss", "sprig"]


class Card:
    """One leaf card, painted leaf over leaf at twice its size."""

    def __init__(self, seed: int) -> None:
        self.n = LEAF * 2
        self.rgb = np.tile(rgb("3c6b26"), (self.n, self.n, 1))
        self.a = np.zeros((self.n, self.n))
        self.rng = np.random.default_rng(seed)

    def leaf(self, cx: float, cy: float, long: float, wide: float, turn: float, code: str, light: float = 1.0, notch: float = 0.0) -> None:
        """A pointed leaf from (cx, cy) growing `turn` (0 right, pi/2 up), sizes as shares of the card."""
        n = self.n
        ends = [cx, cx + np.cos(turn) * long, cy, cy - np.sin(turn) * long]
        pad = wide + 0.01
        x0, x1 = int(max(min(ends[:2]) - pad, 0) * n), int(min(max(ends[:2]) + pad, 1) * n)
        y0, y1 = int(max(min(ends[2:]) - pad, 0) * n), int(min(max(ends[2:]) + pad, 1) * n)
        if x1 <= x0 or y1 <= y0:
            return
        y, x = np.mgrid[y0:y1, x0:x1].astype(float)
        dx, dy = x / n - cx, -(y / n - cy)
        u = (dx * np.cos(turn) + dy * np.sin(turn)) / long
        v = (-dx * np.sin(turn) + dy * np.cos(turn)) / (wide / 2)
        shape = np.sqrt(np.clip(np.sin(np.pi * np.clip(u, 0, 1) ** 0.72), 0, 1)) * (1 + notch * np.cos(u * 22))
        d = (shape - np.abs(v)) * wide / 2 * n
        cover = np.clip(d + 0.5, 0, 1) * ((u > 0) & (u < 1))
        # Lit from above: the half that faces up is lighter, a pale rib, a dark rim under each leaf.
        up = v * np.cos(turn)
        lit = light * (0.86 + 0.16 * up + 0.14 * u) + 0.12 * np.exp(-((v / 0.13) ** 2)) - 0.18 * np.exp(-((d / 2.5) ** 2))
        c = rgb(code)[None, None, :] * lit[..., None]
        part = self.rgb[y0:y1, x0:x1]
        self.rgb[y0:y1, x0:x1] = part + (c - part) * cover[..., None]
        self.a[y0:y1, x0:x1] = np.maximum(self.a[y0:y1, x0:x1], cover)

    def bloom(self, cx: float, cy: float, r: float, code: str, heart: str, petals: int = 5) -> None:
        a0 = self.rng.uniform(0, 6.3)
        for k in range(petals):
            self.leaf(cx, cy, r, r * 0.95 * 5 / max(petals, 5), a0 + 6.2832 * k / petals, code, self.rng.uniform(0.95, 1.1))
        self.leaf(cx - r * 0.24, cy, r * 0.48, r * 0.46, 0.0, heart, 1.05)

    def puff(self, cx: float, cy: float, r: float, count: int, size: tuple, codes: list, wide: float = 0.5, notch: float = 0.0) -> None:
        """A round clump of leaves, the deep ones first, pointing out and down."""
        for k in range(count):
            deep = k / count
            a, q = self.rng.uniform(0, 6.283), np.sqrt(self.rng.uniform(0, 1)) * r * (1.0 - 0.12 * deep)
            x, y = cx + np.cos(a) * q, cy - np.sin(a) * q * 0.92
            turn = np.arctan2(cy - y + 0.02, x - cx) * 0.75 + self.rng.uniform(-0.7, 0.7)
            long = self.rng.uniform(*size)
            high = (cy - y) / r
            x, y = x - np.cos(turn) * long * 0.45, y + np.sin(turn) * long * 0.45
            self.leaf(x, y, long, long * wide, turn, codes[self.rng.integers(len(codes))], 0.5 + 0.42 * deep + 0.16 * high, notch)

    def done(self) -> np.ndarray:
        n = LEAF
        c = (self.rgb.reshape(n, 2, n, 2, 3) * self.a.reshape(n, 2, n, 2, 1)).sum((1, 3))
        a = self.a.reshape(n, 2, n, 2).sum((1, 3))
        solid = np.where(a[..., None] > 0.02, c / np.maximum(a[..., None], 1e-6), 0)
        # The colour runs on under the cut edge, so far-off copies keep no dark rim.
        known = (a > 0.02).astype(float)
        fill = solid * known[..., None]
        for _ in range(24):
            total = sum(np.roll(known, s, ax) for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
            spread = sum(np.roll(fill, s, ax) for s, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
            new = (known == 0) & (total > 0)
            fill[new] = spread[new] / total[new][:, None]
            known[new] = 1.0
        fill[known == 0] = rgb("3c6b26")
        return np.dstack([fill, a / 4])


GREENS = ["4f8a2c", "5e9c34", "6fae3c", "437a28", "7cba46"]
DEEP = ["2f6228", "3a7030", "447e36", "2a5626"]


def card(kind: str, seed: int) -> np.ndarray:
    c = Card(seed)
    r = c.rng
    if kind in ("bush", "bush2"):
        c.puff(0.5, 0.52, 0.4, 230, (0.09, 0.15), GREENS if kind == "bush" else DEEP + GREENS[:2], 0.56)
    elif kind == "autumn":
        c.puff(0.5, 0.52, 0.4, 230, (0.09, 0.15), ["c8622a", "dd8432", "b84a28", "e8a63c"], 0.6)
    elif kind == "ivy":
        for k in range(150):
            deep = k / 150
            long = r.uniform(0.09, 0.15)
            c.leaf(r.uniform(0.06, 0.94), r.uniform(0.05, 0.86), long, long * 0.85, r.uniform(-2.4, -0.7), DEEP[r.integers(4)] if deep < 0.6 else GREENS[r.integers(5)],
                   0.55 + 0.45 * deep, 0.12)
    elif kind == "strand":
        for s in range(5):
            x, long = 0.14 + s * 0.18 + r.uniform(-0.03, 0.03), r.uniform(0.6, 0.95)
            for k in range(26):
                t = k / 26 * long
                size = r.uniform(0.075, 0.115) * (1.15 - 0.5 * t)
                c.leaf(x + 0.03 * np.sin(t * 9 + s), t, size, size * 0.8, -1.57 + (1 if k % 2 else -1) * r.uniform(0.3, 1.0), (DEEP + GREENS)[r.integers(9)], 0.7 + 0.3 * r.uniform(0, 1), 0.1)
    elif kind == "fern":
        for s in range(15):
            a = 3.05 - 2.96 * s / 14 + r.uniform(-0.05, 0.05)
            long = r.uniform(0.42, 0.54)
            for k in range(3, 22):
                t = k / 22
                px = 0.5 + np.cos(a) * long * t
                py = 0.62 - np.sin(a) * long * t * 0.95 + 0.42 * long * t * t
                size = 0.1 * (1 - t) ** 0.6 + 0.018
                for side in (-1, 1):
                    c.leaf(px, py, size, size * 0.36, a + side * 1.0 - 0.6 * t * np.sign(np.cos(a)), GREENS[(s + k) % 5], 0.68 + 0.3 * t)
    elif kind in ("tuft", "lavender"):
        for k in range(46):
            x = 0.5 + r.uniform(-0.2, 0.2)
            a = 1.571 - (x - 0.5) * 3.6 + r.uniform(-0.22, 0.22)
            c.leaf(x, 0.99, r.uniform(0.45, 0.9) if kind == "tuft" else r.uniform(0.35, 0.6), 0.05, a, GREENS[r.integers(5)], 0.6 + 0.4 * k / 46)
        if kind == "lavender":
            for k in range(17):
                x = 0.5 + r.uniform(-0.22, 0.22)
                a = 1.571 - (x - 0.5) * 2.4
                long = r.uniform(0.55, 0.88)
                for j in range(11):
                    t = 0.55 + 0.45 * j / 11
                    c.leaf(x + np.cos(a) * long * t, 0.99 - np.sin(a) * long * t, 0.06, 0.036, a + (1 if j % 2 else -1) * 0.9, ["8a6cc8", "a184dc", "b79cec"][r.integers(3)], 0.85 + 0.2 * t)
    elif kind in ("pink", "daisy", "geranium", "hydrangea", "rose"):
        c.puff(0.5, 0.6, 0.37, 170, (0.09, 0.15), GREENS if kind != "rose" else DEEP + GREENS[:3], 0.58)
        looks = {"pink": (17, 0.05, ["f27fb2", "f9a6cb", "e8609c"], "ffe08a", 5), "daisy": (15, 0.058, ["fff8ea", "fffdf6"], "f4b832", 10),
                 "geranium": (11, 0.044, ["e2402e", "f05a40", "cf3328"], "f8c058", 5), "hydrangea": (7, 0.04, ["7fa6ec", "9ab8f4", "a99af0"], "f0f4ff", 4),
                 "rose": (13, 0.055, ["f6b6c4", "fbd3d8", "ef97ac"], "f7d98a", 6)}[kind]
        for k in range(looks[0]):
            a, q = r.uniform(0, 6.283), np.sqrt(r.uniform(0, 1)) * 0.33
            x, y = 0.5 + np.cos(a) * q, 0.5 - np.sin(a) * q * 0.85
            many = {"geranium": 8, "hydrangea": 17}.get(kind, 1)
            for _ in range(many):
                spread = 0.0 if many == 1 else (0.055 if kind == "geranium" else 0.08)
                c.bloom(x + r.uniform(-1, 1) * spread, y + r.uniform(-1, 1) * spread * 0.8, looks[1] * r.uniform(0.8, 1.1) * (0.8 if many > 1 else 1), looks[2][r.integers(len(looks[2]))], looks[3], looks[4])
    elif kind == "hosta":
        for k in range(34):
            deep = k / 34
            a = r.uniform(0.25, 2.9)
            c.leaf(0.5 + r.uniform(-0.1, 0.1), 0.97, r.uniform(0.35, 0.56) * (1.1 - 0.4 * deep), r.uniform(0.15, 0.21), a, (DEEP[1:3] + GREENS[:4])[r.integers(6)], 0.6 + 0.42 * deep)
    elif kind == "moss":
        c.puff(0.5, 0.5, 0.42, 520, (0.035, 0.06), ["7a9a3c", "8fae48", "68883a", "a2bf56"], 0.7)
    elif kind == "sprig":
        for k in range(9):
            a = 1.571 + (k - 4) * 0.2 + r.uniform(-0.06, 0.06)
            long = r.uniform(0.6, 0.86)
            for j in range(2, 13):
                t = j / 13
                for side in (-1, 1):
                    c.leaf(0.5 + np.cos(a) * long * t, 0.98 - np.sin(a) * long * t, 0.1 * (1.1 - 0.6 * t), 0.045, a + side * 0.7, GREENS[(j + k) % 5], 0.65 + 0.38 * t)
    return c.done()


def leaves(out: str) -> None:
    sheet_ = np.zeros((LEAF * 4, LEAF * 4, 4))
    for i, kind in enumerate(LEAVES):
        r, col = (i // 4) * LEAF, (i % 4) * LEAF
        sheet_[r:r + LEAF, col:col + LEAF] = card(kind, 500 + i)
    save("house-leaves", sheet_, out)


def save(name: str, picture: np.ndarray, out: str) -> None:
    h, w = picture.shape[:2]
    alpha = picture.shape[2] == 4
    img = bpy.data.images.new(name, w, h, alpha=alpha)
    img.colorspace_settings.name = "sRGB"
    full = np.ones((h, w, 4), dtype=np.float32)
    full[..., :picture.shape[2]] = np.clip(picture, 0.0, 1.0)
    img.pixels.foreach_set(np.flipud(full).ravel())     # Blender's rows run bottom up
    img.filepath_raw = os.path.join(out, name + ".png")
    img.file_format = "PNG"
    img.save()
    print("HOUSE-PAINT %s.png %dx%d" % (name, w, h))


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="colour,window,leaves")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    if "colour" in a.only:
        sheet(a.out)
    if "window" in a.only:
        windows(a.out)
    if "leaves" in a.only:
        leaves(a.out)


if __name__ == "__main__":
    main()
