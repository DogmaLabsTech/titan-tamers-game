"""Makes Cinder Hollow's ground-mark pictures,
drawn from scratch with numpy and Pillow (no photos, nothing downloaded), for place.gd's ground marks:

- circle.png: the Circle, 10 m across: pale limestone flags laid in rings, a soot-brick kerb ring and,
  in the middle, the brass-and-stone compass (an 8-point star with "N"). See-through outside the ring.
- drain.png: an iron drain grate at the kerb.
- puddle.png: a shallow puddle, darker in the middle with a pale sheen.

Run (from the repo root):  python3 assets/story/places/cinder-hollow/textures/make_textures.py
Fixed seed: the same pictures every run.
"""

from __future__ import annotations

import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = pathlib.Path(__file__).resolve().parent
rng = np.random.default_rng(1217)

LIMESTONE = (205, 187, 156)
LIMESTONE_DARK = (178, 160, 130)
MORTAR = (150, 134, 112)
SOOT_BRICK = (74, 42, 36)
BRASS = (217, 164, 65)
BRASS_DARK = (150, 104, 36)
IRON = (46, 49, 56)


def circle(size: int = 1024) -> Image.Image:
    """The Circle's paving, `size` pixels for 10 m (radius 5 m: the edge of the picture)."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2.0
    dx, dy = xx - c, yy - c
    r = np.hypot(dx, dy) / c * 5.0  # metres from the middle
    a = np.arctan2(dy, dx)
    img = np.zeros((size, size, 4), np.float32)
    # rings of flags 0.6 m wide, each ring cut into flags about 0.7 m long
    ring = np.floor((r - 1.3) / 0.6)
    flags_in_ring = np.maximum(np.floor(2 * math.pi * (1.3 + (ring + 0.5) * 0.6) / 0.7), 6)
    flag = np.floor((a + math.pi) / (2 * math.pi) * flags_in_ring + ring * 0.37)
    shade = (np.sin(flag * 12.9898 + ring * 78.233) * 43758.5453) % 1.0
    base = np.array(LIMESTONE, np.float32)
    dark = np.array(LIMESTONE_DARK, np.float32)
    colour = base[None, None, :] * (1 - shade[..., None] * 0.6) + dark[None, None, :] * (shade[..., None] * 0.6)
    # how far in from its joints a point of a flag lies (m), the outline hewn by hand: it wanders a little
    along = (a + math.pi) / (2 * math.pi) * flags_in_ring + ring * 0.37
    across = ((r - 1.3) / 0.6) % 1.0
    long = 2 * math.pi * (1.3 + (ring + 0.5) * 0.6) / flags_in_ring
    wander = 0.012 * np.sin(xx * 0.11 + yy * 0.05) + 0.009 * np.sin(yy * 0.17 - xx * 0.08 + 1.0)
    radial_edge = (0.5 - np.abs(across - 0.5)) * 0.6
    side_edge = (0.5 - np.abs(along % 1.0 - 0.5)) * long
    edge = np.minimum(radial_edge, side_edge) + wander
    # lit from the top left: a pale rim there, a dark one at the bottom right
    near_x, near_y = np.gradient(np.clip(edge, 0.0, 0.07), axis=1), np.gradient(np.clip(edge, 0.0, 0.07), axis=0)
    lit = np.clip((near_x * 0.6 + near_y * 0.8) / 0.0098, -1.0, 1.0)
    colour = colour * (1.0 + 0.13 * lit - 0.05 * np.clip(1 - edge / 0.1, 0, 1))[..., None]
    top = np.clip((edge - 0.016) / 0.016, 0, 1)[..., None]
    joint = np.array(MORTAR, np.float32) * 0.62
    colour = np.where((r > 1.3)[..., None], joint * (1 - top) + colour * top, colour)
    # rubbed pale where people cross, towards the compass
    colour = colour * (1.0 + 0.07 * np.clip(1 - np.abs(r - 2.2) / 1.6, 0, 1))[..., None]
    img[..., :3] = colour
    img[..., 3] = 255
    # the soot-brick kerb ring at the edge (4.7 to 5 m)
    kerb = r > 4.7
    bricks = np.floor((a + math.pi) / (2 * math.pi) * 150)
    kerb_shade = ((np.sin(bricks * 3.1) * 999.0) % 1.0)[..., None] * 18.0
    img[kerb, :3] = (np.array(SOOT_BRICK, np.float32)[None, None, :] + kerb_shade)[kerb]
    kerb_gap = kerb & (np.abs(((a + math.pi) / (2 * math.pi) * 150) % 1.0 - 0.5) > 0.44)
    img[kerb_gap, :3] = MORTAR
    # outside: see-through, soft edge
    img[..., 3] = np.clip((5.0 - r) / 0.05, 0, 1) * 255
    # the compass's stone disc (radius 1.3 m)
    inner = r <= 1.3
    img[inner, :3] = np.array((222, 208, 180), np.float32)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")
    draw = ImageDraw.Draw(out)
    px = c / 5.0  # pixels per metre
    draw.ellipse([c - 1.3 * px, c - 1.3 * px, c + 1.3 * px, c + 1.3 * px], outline=BRASS_DARK, width=6)
    draw.ellipse([c - 1.15 * px, c - 1.15 * px, c + 1.15 * px, c + 1.15 * px], outline=BRASS, width=3)
    # the 8-point star: long points north, east, south and west, short ones between
    for k in range(8):
        ang = k * math.pi / 4 - math.pi / 2  # k = 0 is north (up in the picture: -z)
        long = 1.05 if k % 2 == 0 else 0.62
        tip = (c + math.cos(ang) * long * px, c + math.sin(ang) * long * px)
        left = (c + math.cos(ang - 0.42) * 0.22 * px, c + math.sin(ang - 0.42) * 0.22 * px)
        right = (c + math.cos(ang + 0.42) * 0.22 * px, c + math.sin(ang + 0.42) * 0.22 * px)
        draw.polygon([left, tip, (c, c)], fill=BRASS)
        draw.polygon([(c, c), tip, right], fill=BRASS_DARK)
    draw.ellipse([c - 0.1 * px, c - 0.1 * px, c + 0.1 * px, c + 0.1 * px], fill=SOOT_BRICK)
    # "N" past the north point, as three strokes
    nx, ny, h, w = c, c - 1.22 * px + 0.0, 0.16 * px, 0.11 * px
    ny += h * 0.15
    stroke = max(int(0.03 * px), 3)
    draw.line([(nx - w / 2, ny + h / 2), (nx - w / 2, ny - h / 2)], fill=SOOT_BRICK, width=stroke)
    draw.line([(nx - w / 2, ny - h / 2), (nx + w / 2, ny + h / 2)], fill=SOOT_BRICK, width=stroke)
    draw.line([(nx + w / 2, ny + h / 2), (nx + w / 2, ny - h / 2)], fill=SOOT_BRICK, width=stroke)
    return out


def drain(width: int = 256, height: int = 160) -> Image.Image:
    """An iron grate in a stone frame, long along x."""
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([0, 0, width - 1, height - 1], radius=10, fill=LIMESTONE_DARK + (255,))
    d.rectangle([14, 14, width - 15, height - 15], fill=(20, 18, 18, 255))
    for x in range(22, width - 18, 16):
        d.rectangle([x, 18, x + 7, height - 19], fill=IRON + (255,))
    d.rectangle([14, height // 2 - 4, width - 15, height // 2 + 4], fill=IRON + (255,))
    return out


def puddle(size: int = 256) -> Image.Image:
    """A soft, uneven puddle: see-through dark water, a pale sheen on one side. Round in its square
    image: the mark's own size in place.gd gives it its long shape."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2.0
    a = np.arctan2(yy - c, xx - c)
    wobble = 1.0 + 0.12 * np.sin(3 * a + 0.7) + 0.08 * np.sin(5 * a + 2.1)
    r = np.hypot(xx - c, yy - c) / (c * 0.92 * wobble)
    alpha = np.clip((1.0 - r) / 0.25, 0, 1) * 0.85
    img = np.zeros((size, size, 4), np.float32)
    img[..., 0], img[..., 1], img[..., 2] = 52, 66, 72
    sheen = np.clip(1.0 - np.hypot(xx - c * 0.7, yy - c * 0.75) / (c * 0.5), 0, 1) ** 2
    img[..., :3] += sheen[..., None] * np.array((150, 140, 120), np.float32)
    img[..., 3] = alpha * 255
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(1.5))


def main() -> None:
    circle().save(HERE / "circle.png", optimize=True)
    drain().save(HERE / "drain.png", optimize=True)
    puddle().save(HERE / "puddle.png", optimize=True)


if __name__ == "__main__":
    main()
