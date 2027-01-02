#!/usr/bin/env python3
"""Paints assets/battle/arena/lawn_strokes.png: a tiling picture of short grass strokes for fight_lawn.gdshader.

Red: how light the stroke is there (dark at its root, light at its tip). Green: how much of the ground it covers.
The strokes point up in the picture, which is away from the fight's camera. Run: python3 scripts/battle/paint_lawn.py
"""
import struct
import zlib
from pathlib import Path

import numpy as np

SIZE = 1024
rng = np.random.default_rng(1222)
tone = np.full((SIZE, SIZE), 0.3)
cover = np.zeros((SIZE, SIZE))
yy, xx = np.mgrid[0:SIZE, 0:SIZE]


def stroke(x, y, length, width, lean, bend, light, firm):
    """One tapered, bent stroke from its root (x, y) upwards, over what is there, wrapped at the edges."""
    reach = int(length + width + 4)
    ys = np.arange(int(y) - reach, int(y) + 4)
    across = int(length * (abs(lean) + abs(bend)) + width + 3)
    xs = np.arange(int(x) - across, int(x) + across)
    gx, gy = np.meshgrid(xs, ys)
    t = np.clip((y - gy) / length, 0, 1)
    middle = x + (lean * t + bend * t * t) * length
    half = width * 0.5 * (1 - t) ** 0.6 * np.minimum(1, 0.55 + t * 3)
    inside = np.clip(half - np.abs(gx - middle) + 0.7, 0, 1) * ((y - gy) >= 0) * ((y - gy) <= length)
    rows, cols = gy % SIZE, gx % SIZE
    a = inside * firm
    shade = light * (0.21 + 1.02 * t) + 0.16 * ((gx - middle) < 0)
    tone[rows, cols] = tone[rows, cols] * (1 - a) + shade * a
    cover[rows, cols] = np.maximum(cover[rows, cols] * (1 - a * 0.3), a * (0.35 + 0.65 * np.minimum(1, t * 2.5)))


# In tufts, the far ones first, so a nearer one lies over them.
tufts = sorted(((rng.random() * SIZE, rng.random() * SIZE) for _ in range(900)), key=lambda p: p[1])
for tx, ty in tufts:
    # Bend neighbouring tufts together in broad sweeps that repeat at both edges.
    wave = np.sin((tx + 2 * ty) * np.pi * 2 / SIZE + np.sin(ty * np.pi * 6 / SIZE))
    light = rng.uniform(0.44, 1.0) + .20 * wave
    big = rng.uniform(0.78, 1.34)
    for _ in range(rng.integers(5, 9)):
        off = rng.normal(0, 11) * big
        stroke(tx + off, ty + rng.normal(0, 4), rng.uniform(34, 72) * big, rng.uniform(6, 11) * big,
               off * 0.022 + rng.normal(0, 0.1), rng.normal(0, 0.16) + off * 0.01 + .28 * wave, light * rng.uniform(0.85, 1.1), 0.95)

picture = np.zeros((SIZE, SIZE, 3), np.uint8)
picture[..., 0] = np.clip(tone * 255, 0, 255)
picture[..., 1] = np.clip(cover * 255, 0, 255)
rows = b"".join(b"\0" + picture[y].tobytes() for y in range(SIZE))


def chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


out = Path(__file__).resolve().parents[2] / "assets/battle/arena/lawn_strokes.png"
out.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
print(out, out.stat().st_size, "covered", round(float((cover > 0.4).mean()), 2))
