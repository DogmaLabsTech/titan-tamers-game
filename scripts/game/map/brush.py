"""Repaints a picture with brush strokes: broad ones first, finer ones only where the picture needs them, each lying
along the shapes under it, with bristles and a little thickness that catches the light. Used by paint_map.py.
"""
import subprocess

import numpy as np

TURNS = 36
KINDS = 5


def load(path, channels=4):
    """A picture file as floats 0 to 1 (ImageMagick reads it)."""
    size = subprocess.run(["magick", "identify", "-format", "%w %h", path], capture_output=True, text=True, check=True).stdout.split()
    w, h = int(size[0]), int(size[1])
    kind = {1: "gray", 3: "rgb", 4: "rgba"}[channels]
    raw = subprocess.run(["magick", path, "-depth", "8", f"{kind}:-"], capture_output=True, check=True).stdout
    image = np.frombuffer(raw, np.uint8).reshape(h, w, channels).astype(np.float32) / 255
    return image[..., 0] if channels == 1 else image


def save(path, image, *how):
    h, w = image.shape[:2]
    kind = "gray" if image.ndim == 2 else {3: "rgb", 4: "rgba"}[image.shape[2]]
    raw = (np.clip(image, 0, 1) * 255 + .5).astype(np.uint8).tobytes()
    subprocess.run(["magick", "-size", f"{w}x{h}", "-depth", "8", f"{kind}:-", *how, path], input=raw, check=True)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _box(a, r, axis):
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode="edge"), axis, dtype=np.float64)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis)
    lo = np.take(c, np.arange(0, n), axis)
    return ((hi - lo) / (2 * r + 1)).astype(np.float32)


def blur(a, r):
    """A soft blur of about `r` pixels (three box blurs)."""
    r = int(round(r))
    if r < 1:
        return a
    for _ in range(2):
        a = _box(_box(a, r, 0), r, 1)
    return a


def spread(image, alpha, reach=60):
    """Carries the colours out past the picture's own edge, so a stroke at the edge never picks up black."""
    colour, weight = image * alpha[..., None], alpha.copy()
    out = image.copy()
    have = alpha > .98
    r = 2
    while r < reach:
        c, w = blur(colour, r), blur(weight, r)
        fill = ~have & (w > .004)
        out[fill] = c[fill] / w[fill][:, None]
        have |= fill
        r *= 2
    rest = ~have
    if rest.any():
        out[rest] = image[alpha > .5].mean(0) if (alpha > .5).any() else 0
    return out


def lay_of(image, r):
    """The way strokes should run at every pixel (along the edges and folds), and how sure that is (0 to 1)."""
    grey = blur(image @ np.array([.3, .55, .15], np.float32), max(1, r * .4))
    gy, gx = np.gradient(grey)
    a, b, c = blur(gx * gx, r), blur(gx * gy, r), blur(gy * gy, r)
    turn = .5 * np.arctan2(2 * b, a - c) + np.pi / 2
    sure = np.sqrt((a - c) ** 2 + 4 * b * b) / (a + c + 1e-7)
    return turn, sure


def _stamps(rng, long, wide):
    """One brush at every turn, a few of each: [how much paint, how thick it lies]."""
    out = []
    r = int(np.ceil(np.hypot(long, wide) / 2)) + 1
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    for k in range(KINDS):
        hairs = rng.random(max(5, int(wide / 1.6)))
        bend = rng.uniform(-.28, .28)
        row = []
        for i in range(TURNS):
            t = i * np.pi / TURNS
            a = x * np.cos(t) + y * np.sin(t)
            b = -x * np.sin(t) + y * np.cos(t) + bend * a * a / long
            streak = np.interp((b / wide + .5) * (len(hairs) - 1), np.arange(len(hairs)), hairs).astype(np.float32)
            end = 1 - np.abs(a) / (long / 2)
            paint = step(0, .30, end + (streak - .5) * .45) * step(1.04, .70, np.abs(b) / (wide / 2)) * (.70 + .30 * streak)
            row.append((paint.astype(np.float32), ((streak - .5) * paint + .35 * step(.55, .95, np.abs(b) / (wide / 2)) * paint).astype(np.float32)))
        out.append(row)
    return r, out


def paint(image, sizes, seed=5, detail=None, loose=.030, lay=None):
    """The picture (h, w, 3) painted over. sizes: [(long, wide, how thick they lie, the error that asks for one)].
    detail (h, w): above 0 asks for the finest strokes there whatever the error. Gives the painting and its relief."""
    rng = np.random.default_rng(seed)
    h, w = image.shape[:2]
    canvas = blur(image, sizes[0][1])
    relief = np.zeros((h, w), np.float32)
    for turn_no, (long, wide, much, ask) in enumerate(sizes):
        target = blur(image, wide * .22)
        # Pick up a little of the original edge colour on the last pass. Small roofs
        # otherwise borrow the green of the trees on either side of them.
        if detail is not None and turn_no == len(sizes) - 1:
            target += (image - target) * (.36 * detail)[..., None]
        turn, sure = lay_of(image, max(2, wide * .8)) if lay is None else lay
        r, stamps = _stamps(rng, long, wide)
        gap = max(2.0, np.sqrt(long * wide / much) * .62)
        ys, xs = np.meshgrid(np.arange(0, h, gap), np.arange(0, w, gap), indexing="ij")
        ys = np.clip(ys + rng.uniform(-gap, gap, ys.shape) * .6, 0, h - 1).astype(int).ravel()
        xs = np.clip(xs + rng.uniform(-gap, gap, xs.shape) * .6, 0, w - 1).astype(int).ravel()
        if ask > 0:
            off = blur(np.abs(canvas - target).max(2), max(1, wide * .3))
            want = off[ys, xs] > ask
            if detail is not None and turn_no == len(sizes) - 1:
                want |= detail[ys, xs] > .5
            ys, xs = ys[want], xs[want]
        order = rng.permutation(len(ys))
        ys, xs = ys[order], xs[order]
        wander = rng.normal(0, .16, len(ys)) + (1 - sure[ys, xs]) * rng.normal(0, .5, len(ys))
        which = np.round((turn[ys, xs] + wander) / np.pi * TURNS).astype(int) % TURNS
        kinds = rng.integers(0, KINDS, len(ys))
        colours = target[ys, xs] * (1 + rng.normal(0, loose, (len(ys), 1))) + rng.normal(0, loose * .4, (len(ys), 3))
        thick = .5 + .5 * min(1, wide / 12)
        for y, x, i, k, colour in zip(ys.tolist(), xs.tolist(), which.tolist(), kinds.tolist(), colours.astype(np.float32)):
            mask, lie = stamps[k][i]
            y0, y1, x0, x1 = max(0, y - r), min(h, y + r + 1), max(0, x - r), min(w, x + r + 1)
            cut = slice(y0 - y + r, y1 - y + r), slice(x0 - x + r, x1 - x + r)
            m = mask[cut]
            spot = canvas[y0:y1, x0:x1]
            spot += (colour - spot) * m[..., None]
            low = relief[y0:y1, x0:x1]
            low += (lie[cut] * thick - low) * m
    return np.clip(canvas, 0, 1), relief


def lit(canvas, relief, much=.35):
    """The paint's own thickness catching a light from the upper left."""
    dy, dx = np.gradient(blur(relief, 1))
    return np.clip(canvas * (1 + np.clip((dx + dy) * much, -.10, .10))[..., None], 0, 1)
