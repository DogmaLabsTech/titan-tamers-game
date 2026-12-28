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
BRASS_DARK = (183, 103, 37)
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
    radial_gap = np.abs(((r - 1.3) / 0.6) % 1.0 - 0.5) > 0.46
    along = (a + math.pi) / (2 * math.pi) * flags_in_ring + ring * 0.37
    side_gap = np.abs(along % 1.0 - 0.5) > 0.5 - 0.035 * 0.7 / np.maximum(r, 0.5)
    gap = (radial_gap | side_gap) & (r > 1.3)
    colour[gap] = MORTAR
    # Flagstones catch light along their inner edge, with a thin shade at the joint.
    band = (r - 1.3) / 0.6 % 1
    lip = np.exp(-((band - 0.078) / 0.038) ** 2) - np.exp(-((band - 0.919) / 0.056) ** 2)
    brush = 3 * np.sin(dx * 0.048 + np.sin(dy * 0.06)) + 2 * np.sin(dy * 0.11)
    colour += (lip * 21 + brush - 10 * shade)[..., None]
    noise = rng.normal(0, 3, (size, size, 1))
    colour = colour + noise
    img[..., :3] = colour
    img[..., 3] = 255
    # the soot-brick kerb ring at the edge (4.7 to 5 m)
    kerb = r > 4.7
    bricks = np.floor((a + math.pi) / (2 * math.pi) * 150)
    kerb_shade = ((np.sin(bricks * 3.1) * 999.0) % 1.0)[..., None] * 18.0
    img[kerb, :3] = (np.array(SOOT_BRICK, np.float32)[None, None, :] + kerb_shade)[kerb]
    kerb_gap = kerb & (np.abs(((a + math.pi) / (2 * math.pi) * 150) % 1.0 - 0.5) > 0.44)
    img[kerb_gap, :3] = MORTAR
    # Inlaid brass and enamel, picking up the welcome arch and the compass rose.
    for radius, half, tone in ((4.65, 0.042, BRASS), (4.56, 0.036, SOOT_BRICK),
                               (1.45, 0.115, (50, 85, 91)), (1.58, 0.027, BRASS)):
        img[np.abs(r - radius) < half, :3] = tone
    img[(np.abs(r - 1.45) + np.abs(np.sin(a * 16)) * 0.26) < 0.079, :3] = (248, 203, 115)
    # outside: see-through, soft edge
    img[..., 3] = np.clip((5.0 - r) / 0.05, 0, 1) * 255
    # the compass's stone disc (radius 1.3 m)
    inner = r <= 1.3
    img[inner, :3] = np.array((58, 92, 97), np.float32) + rng.normal(0, 4, (int(inner.sum()), 1))
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA")
    draw = ImageDraw.Draw(out)
    px = c / 5.0  # pixels per metre
    draw.ellipse([c - 1.3 * px, c - 1.3 * px, c + 1.3 * px, c + 1.3 * px], outline=BRASS_DARK, width=6)
    draw.ellipse([c - 1.15 * px, c - 1.15 * px, c + 1.15 * px, c + 1.15 * px], outline=BRASS, width=3)
    # the 8-point star: long points north, east, south and west, short ones between
    for k in range(8):
        ang = k * math.pi / 4 - math.pi / 2  # k = 0 is north (up in the picture: -z)
        long = 1.06 if k % 2 == 0 else 0.74
        tip = (c + math.cos(ang) * long * px, c + math.sin(ang) * long * px)
        left = (c + math.cos(ang - 0.42) * 0.42 * px, c + math.sin(ang - 0.42) * 0.42 * px)
        right = (c + math.cos(ang + 0.42) * 0.42 * px, c + math.sin(ang + 0.42) * 0.42 * px)
        draw.polygon([left, tip, (c, c)], fill=BRASS)
        draw.polygon([(c, c), tip, right], fill=BRASS_DARK)
    draw.ellipse([c - 0.1 * px, c - 0.1 * px, c + 0.1 * px, c + 0.1 * px], fill=SOOT_BRICK)
    draw.ellipse([c - 5, c - 5, c + 5, c + 5], fill=(255, 221, 125))
    # "N" past the north point, as three strokes
    nx, ny, h, w = c, c - 1.22 * px + 0.0, 0.16 * px, 0.11 * px
    ny += h * 0.15
    stroke = max(int(0.03 * px), 3)
    draw.line([(nx - w / 2, ny + h / 2), (nx - w / 2, ny - h / 2)], fill=(255, 233, 166), width=stroke)
    draw.line([(nx - w / 2, ny - h / 2), (nx + w / 2, ny + h / 2)], fill=(255, 233, 166), width=stroke)
    draw.line([(nx + w / 2, ny + h / 2), (nx + w / 2, ny - h / 2)], fill=(255, 233, 166), width=stroke)
    return out


def drain(width: int = 256, height: int = 160) -> Image.Image:
    """An iron grate in a stone frame, long along x."""
    out = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle([0, 0, width - 1, height - 1], radius=10, fill=LIMESTONE_DARK + (255,))
    d.line((10, 3, width - 11, 3), fill=LIMESTONE, width=4)
    d.line((10, height - 4, width - 11, height - 4), fill=MORTAR, width=5)
    d.rectangle([14, 14, width - 15, height - 15], fill=(20, 18, 18, 255))
    for x in range(22, width - 18, 16):
        d.rectangle([x, 18, x + 7, height - 19], fill=IRON + (255,))
        d.rectangle([x, 18, x + 2, height - 19], fill=(103, 109, 119))
    d.rectangle([14, height // 2 - 4, width - 15, height // 2 + 4], fill=IRON + (255,))
    d.line((14, height // 2 - 4, width - 15, height // 2 - 4), fill=(126, 117, 102), width=2)
    for x in (8, width - 9):
        for y in (8, height - 9):
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=IRON)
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
    # A broken reflection along the far lip and two arcs from a drop.
    rings = np.hypot(xx - 150, (yy - 135) * 1.6)
    img[r < 0.77, :3] = (68, 105, 124)
    img[(r < 0.78) & (yy < 102 + 5 * np.sin(xx * 0.07)), :3] = (107, 146, 157)
    img[(np.abs(r - 0.72) < 0.022) & (yy < 102), :3] = (218, 225, 205)
    img[(np.minimum(abs(rings - 28), abs(rings - 47)) < 2.6) & (xx < 169), :3] = (184, 209, 205)
    img[..., 3] = alpha * 255
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGBA").filter(ImageFilter.GaussianBlur(1.0))


def main() -> None:
    circle().save(HERE / "circle.png", optimize=True)
    drain().save(HERE / "drain.png", optimize=True)
    puddle().save(HERE / "puddle.png", optimize=True)


if __name__ == "__main__":
    main()
