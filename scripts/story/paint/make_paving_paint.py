"""Paints the paving every town's paths are laid with: one tall picture, assets/story/ground/paving_paint.png, whose
LAYERS square tiles lie one under the other (Godot reads it as one texture array: paving_paint.gdshaderinc):

  0 bricks        running bond, BRICKS_ALONG x BRICKS_ACROSS bricks twice as long as wide
  1 herringbone   bricks twice as long as wide, HERRING brick widths a side
  2 flagstones    FLAG_ROWS rows of hewn slabs of every length
  3 boards        BOARDS boards side by side, grain along x, with nails and butted ends
  4 gravel        worn stones in drifts on packed earth, GRAVEL_TILE metres a side
  5 stone         the plain face of stone, tar and concrete: soft mottling, pits, a hairline crack; STONE_TILE metres

Run from the repo root:  python3 scripts/story/paint/make_paving_paint.py     (needs numpy and pillow)
Self-made: every mark comes from a fixed seed, nothing is copied or sampled.

Each tile holds light and shape, not colour: a place gives its own colours (paving_colour()), so one picture serves
every town. The channels:
  R  how light the paint is: lit from the top left, a pale rim, a dark foot, brushed mottling; its mean is 0.5
  G  each piece's own number (which way its colour leans)
  B  1 on a piece, 0 in the joints
  A  how far in from the piece's edge (0 at the joint, 1 well inside): where moss and sand creep over it
Read through its smaller copies it comes out as one even colour far off, so bricks never shimmer.
"""

import math
import os
from multiprocessing import Pool

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "assets", "story", "ground", "paving_paint.png"))
SIZE = 1024
OVER = 2
BIG = SIZE * OVER
## Keep these the same in paving_paint.gdshaderinc.
BRICKS_ALONG, BRICKS_ACROSS = 10, 20
HERRING = 20
FLAG_ROWS = 7
BOARDS = 8
GRAVEL_TILE = 3.0
STONE_TILE = 3.0


def waves(seed, lowest, highest, fall=1.0, size=BIG, stretch=(1.0, 1.0)):
    """Tiling noise 0..1, evenly spread, from whole-number waves; `stretch` draws it out along x or y."""
    rng = np.random.default_rng(seed)
    fx = np.fft.rfftfreq(size) * size * stretch[0]
    fy = np.fft.fftfreq(size) * size * stretch[1]
    reach = np.hypot(fx[None, :], fy[:, None])
    keep = (reach >= lowest) & (reach <= highest)
    power = np.where(keep, 1.0 / np.maximum(reach, 1.0) ** fall, 0.0) * rng.normal(1.0, 0.3, reach.shape)
    field = np.fft.irfft2(power * np.exp(1j * rng.uniform(0, 2 * np.pi, reach.shape)), s=(size, size))
    field = (field - field.mean()) / field.std()
    # The bell curve spread flat (a smooth stand-in for the error function).
    return 0.5 + 0.5 * np.tanh(field * 0.85)


def smooth(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def strokes(field, tones):
    """The field in `tones` soft steps, as a loaded brush lays them, in place of a smooth blur."""
    at = field * tones
    return (np.floor(at) + smooth(0.32, 0.68, at - np.floor(at))) / tones


def grid():
    k = (np.arange(BIG) + 0.5) / BIG
    return np.meshgrid(k, k)


def pick(ids, seed, count=1):
    """`count` steady random numbers 0..1 for each piece number in `ids`."""
    table = np.random.default_rng(seed).uniform(0, 1, (int(ids.max()) + 1, count))
    return [table[ids, k] for k in range(count)]


def box_edge(fu, fv, long, wide, round_by):
    """How far in from the edge of a round-cornered piece `long` x `wide` a point is; fu, fv run from 0 to 1."""
    qx = np.abs(fu - 0.5) * long - long / 2 + round_by
    qy = np.abs(fv - 0.5) * wide - wide / 2 + round_by
    return -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - round_by)


def slope(height, reach):
    """The light on a height field from the top left."""
    dx = np.roll(height, -reach, 1) - np.roll(height, reach, 1)
    dy = np.roll(height, -reach, 0) - np.roll(height, reach, 0)
    return dx * 0.6 + dy * 0.8


def paint_pieces(ids, fu, fv, long, wide, seed, joint, rim, chip, brush, tilt=0.12, round_by=0.12):
    """Pieces of stone or clay with soft, uneven, chipped edges. Lengths are in piece widths (`wide` = 1 for a brick);
    `joint` is half the gap, `rim` how far the worn edge rounds over, `chip` how ragged the outline is, `brush` the
    direction the paint is drawn in (a stretch for waves())."""
    ragged = (waves(seed + 1, 6, 30, 0.7) - 0.5) * chip + (waves(seed + 2, 30, 70, 0.6) - 0.5) * chip * 0.3
    own, lean, lean2, big = pick(ids, seed, 4)
    edge = box_edge(fu, fv, long, wide, round_by) + ragged - joint * (0.7 + 0.7 * big)
    top = smooth(0.0, 0.035, edge)
    inside = np.clip(edge / rim, 0, 1)
    dome = np.sqrt(np.clip(1 - (1 - inside) ** 2, 0, 1)) * top
    # Broad brush marks and finer ones, a few pits, and each piece laid at its own slight tilt.
    broad = strokes(waves(seed + 3, 5, 34, 0.8, stretch=brush), 4) - 0.5
    fine = waves(seed + 4, 30, 110, 0.6, stretch=brush) - 0.5
    pits = smooth(0.93, 0.98, waves(seed + 5, 30, 80, 0.4)) * inside
    light = 0.54 + broad * 0.2 + fine * 0.06 - pits * 0.12
    light += ((fu - 0.5) * (lean - 0.5) + (fv - 0.5) * (lean2 - 0.5)) * tilt * 2 + (own - 0.5) * 0.1
    light += np.clip(slope(dome, 3 * OVER) * 0.4, -0.3, 0.26)
    # The joint: dark under the top-left edge of a piece, sandy light in the middle.
    sand = 0.36 + (waves(seed + 6, 40, 130, 0.5) - 0.5) * 0.16 + np.clip(slope(dome, 4 * OVER) * 0.25, -0.12, 0.1)
    return finish(light * top + sand * (1 - top), own, top, inside)


def finish(light, own, top, inside):
    """Small again, with the light's mean at 0.5."""
    out = []
    for field in (light, own, top, inside):
        out.append(np.clip(field, 0, 1).reshape(SIZE, OVER, SIZE, OVER).mean(axis=(1, 3)))
    out[0] = np.clip(out[0] - out[0].mean() + 0.5, 0, 1)
    return np.stack(out, axis=-1)


def bricks():
    x, y = grid()
    row = np.floor(y * BRICKS_ACROSS)
    u = x * BRICKS_ALONG + 0.5 * np.mod(row, 2)
    col = np.floor(u)
    ids = (np.mod(col, BRICKS_ALONG) + row * BRICKS_ALONG).astype(int)
    return paint_pieces(ids, u - col, y * BRICKS_ACROSS - row, 2.0, 1.0, 100, 0.045, 0.16, 0.06, (0.6, 1.4))


def herringbone():
    x, y = grid()
    p, q = x * HERRING, y * HERRING
    i, j = np.floor(p), np.floor(q)
    k = np.mod(i - j, 4)
    flat = k < 2
    ci = np.where(flat, i - k, i)
    cj = np.where(flat, j, np.where(k == 3, j, j - 1))
    fu, fv = p - ci, q - cj
    # Every brick as if it lay along x.
    a = np.where(flat, fu / 2, fv / 2)
    b = np.where(flat, fv, fu)
    ids = (np.mod(ci, HERRING) + np.mod(cj, HERRING) * HERRING).astype(int)
    return paint_pieces(ids, a, b, 2.0, 1.0, 200, 0.045, 0.16, 0.06, (1.0, 1.0))


def flagstones():
    x, y = grid()
    rng = np.random.default_rng(300)
    # The rows are not all as deep, and no joint runs on from one row into the next.
    deep = rng.uniform(0.8, 1.2, FLAG_ROWS)
    lines = np.concatenate([[0.0], np.cumsum(deep / deep.sum())])
    row = np.clip(np.searchsorted(lines, y, side="right") - 1, 0, FLAG_ROWS - 1)
    fu, fv = np.zeros_like(x), (y - lines[row]) / (lines[row + 1] - lines[row])
    long, ids = np.ones_like(x), np.zeros_like(row)
    count = 0
    for r in range(FLAG_ROWS):
        parts = rng.uniform(0.75, 1.55, 6)
        cuts = np.concatenate([[0.0], np.cumsum(parts / parts.sum())])
        at = np.mod(x + rng.uniform(0, 1), 1.0)
        c = np.clip(np.searchsorted(cuts, at, side="right") - 1, 0, 5)
        here = row == r
        wide = cuts[c + 1] - cuts[c]
        fu = np.where(here, (at - cuts[c]) / wide, fu)
        long = np.where(here, wide * FLAG_ROWS, long)
        ids = np.where(here, count + c, ids)
        count += 6
    return paint_pieces(ids, fu, fv, long, (lines[row + 1] - lines[row]) * FLAG_ROWS, 310, 0.018, 0.07, 0.045, (1.0, 1.0),
                        tilt=0.16, round_by=0.06)


def boards():
    x, y = grid()
    rng = np.random.default_rng(400)
    row = np.floor(y * BOARDS).astype(int)
    shift = rng.uniform(0, 1, BOARDS)[row]
    at = np.mod(x + shift, 1.0)
    fv = y * BOARDS - row
    long = float(BOARDS)
    out_ids = row
    ragged = (waves(401, 3, 12, 0.8, stretch=(1.0, 0.2)) - 0.5) * 0.025
    edge = np.minimum(box_edge(at, fv, long, 1.0, 0.03) + ragged - 0.03 * (0.6 + 0.8 * pick(out_ids, 402)[0]), 1)
    top = smooth(0.0, 0.03, edge)
    inside = np.clip(edge / 0.1, 0, 1)
    own, lean = pick(out_ids, 403, 2)
    # Grain: long drawn waves, bent round a knot here and there, each board its own.
    warp = (waves(404, 2, 8, 1.0) - 0.5) * 0.7
    lines = np.sin((fv * (5 + 5 * lean) + warp * 3.0 + own * 9.0) * 2 * math.pi) * 0.5 + 0.5
    streaks = strokes(waves(405, 20, 120, 0.5, stretch=(1.0, 0.06)), 3) - 0.5
    broad = waves(406, 3, 20, 0.8, stretch=(1.0, 0.3)) - 0.5
    light = 0.52 + (lines - 0.5) * 0.12 + streaks * 0.16 + broad * 0.12 + (own - 0.5) * 0.16
    dome = np.sqrt(np.clip(1 - (1 - inside) ** 2, 0, 1)) * top
    light += np.clip(slope(dome, 3 * OVER) * 0.45, -0.26, 0.24)
    for end in (0.012, 0.988, 0.5):
        for v in (0.24, 0.76):
            nail = np.hypot((at - end) * long, fv - v)
            light = np.where(nail < 0.045, 0.24, light) + 0.18 * np.clip(1 - np.abs(nail - 0.06) / 0.02, 0, 1) * (fv < v)
    return finish(light * top + 0.12 * (1 - top), own, top, inside)


def gravel():
    """Trodden gravel: worn stones of three sizes in drifts, half sunk, with calm packed earth between them."""
    rng = np.random.default_rng(500)
    light = 0.46 + (strokes(waves(501, 5, 40, 0.9), 4) - 0.5) * 0.16 + (waves(503, 40, 120, 0.5) - 0.5) * 0.07
    own = np.full((BIG, BIG), 0.5)
    top = np.zeros((BIG, BIG))
    inside = np.zeros((BIG, BIG))
    px = BIG / GRAVEL_TILE
    where = waves(502, 2, 9, 1.0)
    taken = np.zeros((BIG, BIG), bool)
    for low, high, count in ((0.034, 0.056, 110), (0.02, 0.034, 1700), (0.012, 0.02, 5200)):
        for _ in range(count):
            x, y = rng.uniform(0, BIG, 2)
            r = rng.uniform(low, high) * px
            # The stones lie in drifts; between them the ground is trodden smooth.
            if rng.random() > smooth(0.12, 0.6, where[int(y), int(x)]) + 0.1:
                continue
            turn, flat = rng.uniform(0, math.pi), rng.uniform(0.66, 0.94)
            reach = int(r * 1.5) + 3
            ys, xs = np.arange(int(y) - reach, int(y) + reach + 1), np.arange(int(x) - reach, int(x) + reach + 1)
            gx, gy = np.meshgrid(xs - x, ys - y)
            at = np.ix_(ys % BIG, xs % BIG)
            u = (gx * math.cos(turn) + gy * math.sin(turn)) / r
            v = (-gx * math.sin(turn) + gy * math.cos(turn)) / (r * flat)
            a = np.arctan2(v, u)
            d = (np.abs(u) ** 2.5 + np.abs(v) ** 2.5) ** 0.4 * (1 + 0.07 * np.sin(3 * a + turn * 5) + 0.04 * np.sin(5 * a + turn * 11))
            # Side by side, never heaped: each keeps its own bit of ground.
            if taken[at][d < 1.12].any():
                continue
            taken[at] |= d < 1.0
            # A soft shade down and right of it.
            s = np.hypot(gx - r * 0.16, gy - r * 0.22) / r
            light[at] -= 0.13 * np.clip((1.3 - s) / 0.4, 0, 1)
            cover = np.clip((1 - d) * r * 0.5 + 0.5, 0, 1)
            # Two soft tones: a flat lit top, a shaded side.
            side = np.clip(0.5 + (gx * 0.6 + gy * 0.8) / r * 1.3 * np.clip(d * 1.4 - 0.3, 0, 1), 0, 1)
            lit = 0.62 - 0.2 * smooth(0.5, 0.95, side) + 0.07 * smooth(0.5, 0.1, side) + rng.uniform(-0.05, 0.05)
            light[at] = light[at] * (1 - cover) + lit * cover
            own[at] = own[at] * (1 - cover) + rng.uniform(0, 1) * cover
            top[at] = np.maximum(top[at], cover)
            inside[at] = np.maximum(inside[at], cover * np.clip(r / (0.05 * px), 0, 1))
    return finish(light, own, top, inside)


def stone():
    broad = waves(601, 2, 9, 1.0) - 0.5
    patches = strokes(waves(602, 6, 40, 0.9), 4) - 0.5
    fine = waves(603, 40, 160, 0.5) - 0.5
    pits = smooth(0.92, 0.98, waves(604, 30, 80, 0.4))
    chips = smooth(0.88, 0.96, waves(605, 60, 150, 0.2))
    # A few hairline cracks: short, forking walks that wander as they go.
    rng = np.random.default_rng(606)
    drawn = Image.new("L", (BIG, BIG), 0)
    pen = ImageDraw.Draw(drawn)

    def walk(x, y, way, steps, wide):
        for _ in range(steps):
            way += rng.normal(0, 0.42)
            nx, ny = x + math.cos(way) * 34, y + math.sin(way) * 34
            for dx in (-BIG, 0, BIG):
                for dy in (-BIG, 0, BIG):
                    pen.line([x + dx, y + dy, nx + dx, ny + dy], fill=255, width=wide)
            x, y = nx % BIG, ny % BIG
            if steps > 8 and rng.random() < 0.09:
                walk(x, y, way + rng.choice((-0.9, 0.9)), 5, max(wide - 1, 2))

    for _ in range(4):
        walk(rng.uniform(0, BIG), rng.uniform(0, BIG), rng.uniform(0, 6.28), 17, 4)
    crack = np.asarray(drawn.filter(ImageFilter.GaussianBlur(1.2))).astype(float) / 255.0
    light = 0.5 + broad * 0.1 + patches * 0.15 + fine * 0.09 - pits * 0.1 + chips * 0.1 - crack * 0.26
    light += np.roll(crack, 3 * OVER, (0, 1)) * 0.1 * (1 - crack)
    return finish(light, waves(608, 60, 170, 0.2), 1 - crack, 0.5 + broad)


def small(sheet):
    """Whole steps the eye can't tell apart, so the file stays small: 64 for the light, 16 for the rest."""
    steps = np.array([63.0, 15.0, 15.0, 15.0])
    return np.round(np.round(sheet * steps) / steps * 255).astype(np.uint8)


MAKERS = (bricks, herringbone, flagstones, boards, gravel, stone)


def make(k):
    return MAKERS[k]()


if __name__ == "__main__":
    with Pool(min(len(MAKERS), 3)) as pool:
        tiles = pool.map(make, range(len(MAKERS)), chunksize=1)
    Image.fromarray(small(np.concatenate(tiles, axis=0)), "RGBA").save(OUT, optimize=True)
    print("%s %d KB, means %s" % (os.path.basename(OUT), os.path.getsize(OUT) // 1024,
                                  [[round(float(c), 2) for c in t.mean(axis=(0, 1))] for t in tiles]))
