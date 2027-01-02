#!/usr/bin/env python3
"""Sculpts the foil of the sealed card pack: a soft pillow with folds fanning out from its two pressed ends and a few
long creases. The game keeps drawing the pack's printed picture (silver-crest.png); assets/pack/foil.gdshader lights
that picture by this one. Needs numpy and ImageMagick. From the repo root, a few seconds:
  python3 scripts/pack/art/paint_foil.py [assets/pack] [--preview <folder>]
Writes foil.png, 512x853: red and green are how far the surface leans to the right and up (0.5 = facing you),
blue is how open the place is (folds and edges are darker). --preview also writes the bare silver foil, to look at.
"""
import argparse
import math
import pathlib
import subprocess
import tempfile

import numpy as np

W, H = 768, 1280
OUT = "512x853!"
# The pressed ends, as shares of the height: the top one is PackView.STRIP_SHARE.
TOP, FOOT = 0.092, 0.076
RIBS = 40
rng = np.random.default_rng(1222)
u = (np.arange(W) + 0.5)[None, :] / W
v = (np.arange(H) + 0.5)[:, None] / H
# Across and down in the same unit (the pack's width).
X = np.broadcast_to(u, (H, W))
Y = np.broadcast_to(v * H / W, (H, W))
TOP_Y, FOOT_Y, TALL = TOP * H / W, (1.0 - FOOT) * H / W, H / W
# Distance into either pressed end, negative on the face.
SEAM = np.maximum(TOP_Y - Y, Y - FOOT_Y)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def fold(x0, y0, angle, long_, width, tall, sharp=1.0):
    """A ridge from (x0, y0) along `angle`, thin and high at its start, wide and gone at its end."""
    dx, dy = X - x0, Y - y0
    along = dx * math.cos(angle) + dy * math.sin(angle)
    across = -dx * math.sin(angle) + dy * math.cos(angle)
    across = across + 0.02 * np.sin(along * 9.0 + x0 * 40.0)
    t = np.clip(along / long_, 0.0, 1.0)
    wide = width * (0.4 + 1.9 * t)
    fade = smooth(-0.015, 0.02, along) * (1.0 - smooth(0.25, 1.0, t))
    return tall * fade * np.exp(-np.abs(across / wide) ** (1.4 + 0.6 * sharp))


def crease(x0, y0, x1, y1, tall, width=0.05):
    """A long soft crease: the foil bends along a line, a little higher on one side."""
    long_ = math.hypot(x1 - x0, y1 - y0)
    c, s = (x1 - x0) / long_, (y1 - y0) / long_
    along = ((X - x0) * c + (Y - y0) * s) / long_
    across = -(X - x0) * s + (Y - y0) * c
    fade = smooth(0.0, 0.3, along) * (1.0 - smooth(0.7, 1.0, along))
    return tall * fade * across / width * np.exp(-(across / width) ** 2)


def surface():
    inside = np.clip((Y - TOP_Y) / (FOOT_Y - TOP_Y), 0.0, 1.0)
    side = np.clip(1.0 - np.abs(2.0 * X - 1.0) ** 3.2, 0.0, 1.0) ** 0.62
    ends = np.clip(np.sin(math.pi * inside), 0.0, 1.0) ** 0.42
    z = 0.085 * side * ends
    # The five cards inside: a flat place with soft edges.
    z += 0.012 * smooth(0.06, 0.13, X) * (1 - smooth(0.87, 0.94, X)) * smooth(TOP_Y + 0.10, TOP_Y + 0.2, Y) * (1 - smooth(FOOT_Y - 0.2, FOOT_Y - 0.1, Y))
    for y0, way in ((TOP_Y, 1.0), (FOOT_Y, -1.0)):
        spots = np.linspace(0.06, 0.94, 10) + rng.uniform(-0.03, 0.03, 10)
        for k, x0 in enumerate(spots):
            fan = (x0 - 0.5) * -0.75 + rng.uniform(-0.16, 0.16)
            long_ = rng.uniform(0.2, 0.36) * (1.5 if k in (2, 7) else 1.0)
            z += fold(x0, y0, way * (math.pi / 2 + fan), long_, rng.uniform(0.018, 0.03), rng.uniform(0.006, 0.012))
            z -= fold(x0 + 0.045, y0, way * (math.pi / 2 + fan * 0.8), long_ * 0.8, 0.016, 0.005)
    for side_x, turn in ((0.0, 1.0), (1.0, -1.0)):
        for y0 in np.linspace(TOP_Y + 0.24, FOOT_Y - 0.24, 5) + rng.uniform(-0.07, 0.07, 5):
            angle = rng.uniform(-0.4, 0.4) + (0.0 if turn > 0 else math.pi)
            z += fold(side_x, y0, angle, rng.uniform(0.12, 0.24), 0.026, rng.uniform(0.003, 0.006), 0.4)
    z += crease(0.02, TOP_Y + 0.12, 0.44, TOP_Y + 0.62, 0.006)
    z += crease(0.98, TOP_Y + 0.3, 0.62, TOP_Y + 0.8, 0.005)
    z += crease(0.05, FOOT_Y - 0.1, 0.4, FOOT_Y - 0.52, 0.006)
    z += crease(0.97, FOOT_Y - 0.06, 0.55, FOOT_Y - 0.4, 0.007)
    # The pressed ends lie flat, with ribs from the sealing iron.
    flat = np.clip((TOP_Y - Y) / 0.012, 0, 1) + np.clip((Y - FOOT_Y) / 0.012, 0, 1)
    # Two rails pressed across the corrugations, with a diamond knurl between.
    rails = np.exp(-((SEAM - .026) / .007) ** 2) + np.exp(-((SEAM - .096) / .007) ** 2)
    knurl = np.cos(X * RIBS * math.tau) * np.cos(SEAM * RIBS * math.tau)
    middle = smooth(.031, .044, SEAM) * smooth(.091, .078, SEAM)
    ribs = .5 - .5 * np.cos(X * RIBS * math.tau)
    seal = .0032 * ribs * (1 - .75 * rails) + .007 * rails + .0032 * middle * knurl
    return z * (1 - flat) + flat * seal


def blur(a, r):
    k = np.exp(-(np.arange(-3 * r, 3 * r + 1) / r) ** 2 / 2)
    k /= k.sum()
    p = np.pad(a, 3 * r, mode="edge")
    p = np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 0, p)
    return np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 1, p)


def save(path, rgb, size):
    with tempfile.NamedTemporaryFile(suffix=".ppm") as f:
        f.write(b"P6 %d %d 255\n" % (rgb.shape[1], rgb.shape[0]))
        f.write((np.clip(rgb, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
        f.flush()
        subprocess.run(["magick", f.name, "-set", "colorspace", "RGB", "-colorspace", "RGB", "-resize", size, "-set", "colorspace", "sRGB", "-strip", str(path)], check=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out", nargs="?", default="assets/pack")
    p.add_argument("--preview")
    a = p.parse_args()
    z = blur(surface(), 2)
    dy, dx = np.gradient(z, 1.0 / W)
    n = np.stack([-dx, dy, np.ones_like(z)], axis=2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    open_ = np.clip(0.82 + (z - blur(z, 14)) * 26.0, 0.0, 1.0)
    # The underside of each rail is recessed into the seal.
    open_ -= .4 * (np.exp(-((SEAM - .017) / .005) ** 2) + np.exp(-((SEAM - .086) / .005) ** 2))
    save(pathlib.Path(a.out) / "foil.png", np.stack([n[..., 0] * 0.5 + 0.5, n[..., 1] * 0.5 + 0.5, open_], axis=2), OUT)
    if a.preview:
        rx, ry = 2 * n[..., 2] * n[..., 0], 2 * n[..., 2] * n[..., 1]
        lit = np.exp(-((rx + 0.38) / 0.17) ** 2) + 0.6 * np.exp(-((rx - 0.55) / 0.1) ** 2) + 0.45 * np.exp(-((ry - 0.45) / 0.2) ** 2)
        grey = np.clip((0.3 + 0.6 * lit) * (0.35 + 0.75 * open_), 0, 1)
        save(pathlib.Path(a.preview) / "foil-preview.png", np.repeat(grey[..., None], 3, 2), "768x1280")


main()
