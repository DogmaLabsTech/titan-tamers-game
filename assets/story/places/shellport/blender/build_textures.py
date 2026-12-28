"""Paints Shellport's ground marks as small
PNG pictures with see-through edges, into assets/story/places/shellport/marks/: the gorge trail's
trodden earth, the plank door walks, puddles, the drain grate and the shoals' shallow water.
place.gd lays each on the ground as a "ground" mark (a flat quad).

Run from the repo root in headless Blender (it has numpy):
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/shellport/blender/build_textures.py -- \
      --out assets/story/places/shellport
Every random choice comes from a fixed seed, so a rebuild paints the same pictures.
"""

import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as kit  # noqa: E402
from paint_kit import boards, eased, soft_noise  # noqa: E402


def rgb(hex_code: str) -> np.ndarray:
    return np.array(kit.colour(hex_code), dtype=np.float32)


def field(h: int, w: int, across: float, deep: float) -> tuple:
    """Each pixel's place in metres from the middle of a picture laid `across` x `deep` m: (x, y)."""
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    return (xs + 0.5) / w * across - across / 2, (ys + 0.5) / h * deep - deep / 2


def pebbles(rng: np.random.Generator, h: int, w: int, count: int, size: tuple, flat: float = 0.75) -> tuple:
    """Scattered rounded stones: (cover 0 to 1, light 0 to 1, tone -1 to 1) per pixel; `size` px."""
    cover, light, tone = np.zeros((h, w)), np.zeros((h, w)), np.zeros((h, w))
    for _ in range(count):
        r = rng.uniform(*size)
        cx, cy, a, t = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 3.14), rng.uniform(-1, 1)
        x0, x1, y0, y1 = int(max(cx - r - 2, 0)), int(min(cx + r + 3, w)), int(max(cy - r - 2, 0)), int(min(cy + r + 3, h))
        ys, xs = np.mgrid[y0:y1, x0:x1]
        dx, dy = xs - cx, ys - cy
        u, v = dx * np.cos(a) + dy * np.sin(a), (-dx * np.sin(a) + dy * np.cos(a)) / flat
        d = np.hypot(u, v) / r
        inside = np.clip((1.0 - d) * r, 0, 1)
        cover[y0:y1, x0:x1] = np.maximum(cover[y0:y1, x0:x1], inside)
        light[y0:y1, x0:x1] = np.where(inside > 0.5, np.clip(0.62 - dy / r * 0.42 - d * d * 0.18, 0, 1), light[y0:y1, x0:x1])
        tone[y0:y1, x0:x1] = np.where(inside > 0.5, t, tone[y0:y1, x0:x1])
    return cover, light, tone


def laid(col: np.ndarray, cover: np.ndarray, over: np.ndarray) -> np.ndarray:
    return col * (1.0 - cover[..., None]) + over * cover[..., None]


def save(name: str, rgba: np.ndarray, out: str) -> None:
    h, w = rgba.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.colorspace_settings.name = "sRGB"
    # Blender's rows run bottom up.
    img.pixels.foreach_set(np.flipud(np.clip(rgba, 0.0, 1.0)).astype(np.float32).ravel())
    img.filepath_raw = os.path.join(out, name + ".png")
    img.file_format = "PNG"
    img.save()
    print("SHELL marks/%s.png %dx%d" % (name, w, h))


def gravel(out: str) -> None:
    """The gorge trail's trodden earth (512 x 192 for a strip about 9 x 3.6 m): warm brown, paler where feet
    have worn it, small stones pressed in, its edge broken by the grass, its ends melting away."""
    rng = np.random.default_rng(11)
    h, w = 192, 512
    x, y = field(h, w, 9.0, 3.6)
    big, small = soft_noise(rng, h, w, 60, 40), soft_noise(rng, h, w, 14, 12)
    out_way = np.abs(y) + 0.2 * big + 0.14 * small + 0.05 * soft_noise(rng, h, w, 4, 4)
    worn = 1.0 - eased(0.2, 1.0, out_way + 0.25 * soft_noise(rng, h, w, 90, 14))
    col = rgb("9c8260") + (rgb("c8b084") - rgb("9c8260")) * worn[..., None]
    col = col * (1.0 + 0.07 * small + 0.05 * soft_noise(rng, h, w, 34, 5))[..., None]
    cover, light, tone = pebbles(rng, h, w, 210, (1.6, 5.0))
    # Broad bands of compressed earth. A cluster of larger stones near each bank.
    tracks = np.exp(-((np.abs(y + 0.11 * big) - 0.48) / 0.25) ** 2)
    col *= (0.91 + 0.15 * tracks - 0.08 * small)[..., None]
    chips, lit, tint = pebbles(np.random.default_rng(125), h, w, 95, (3.5, 8.5))
    chips *= eased(0.58, 1.13, out_way)
    col = laid(col * (1 - 0.4 * np.roll(chips, 2, axis=0)[..., None]), chips,
               rgb("bc9678") * (0.52 + 0.74 * lit + 0.15 * tint)[..., None])
    shade = np.roll(cover, 2, axis=0)
    col = col * (1.0 - 0.25 * shade[..., None])
    stones = (rgb("8f8a80") + (rgb("c9b28c") - rgb("8f8a80")) * (0.5 + 0.5 * tone[..., None])) * (0.72 + 0.5 * light[..., None])
    col = laid(col, cover, stones)
    # Darker, damper earth in a thin line where the grass begins.
    along = np.abs(x)
    rim = np.exp(-(((out_way - 1.36) / 0.1) ** 2)) * (1.0 - eased(3.0, 3.5, along))
    col = col * (1.0 - 0.28 * rim[..., None])
    # Its ends melt into the next stretch of the trail, which lies over them.
    a = (1.0 - eased(1.42, 1.5, out_way)) * (1.0 - eased(3.5, 4.35, along + 0.2 * small))
    save("gravel", np.dstack([col, a]), out)


def planks(out: str) -> None:
    """A boardwalk of planks laid across the walk with a dark gap between each (128 x 256 for 1.2 x
    2 m)."""
    rng = np.random.default_rng(12)
    h, w = 256, 128
    tones = [rgb("a98f6a"), rgb("977c58"), rgb("b49a72"), rgb("a0865f")]
    rows = np.concatenate([boards(rng, 64, w) for _ in range(h // 64)])
    col = np.zeros((h, w, 3))
    for y in range(h):
        col[y] = tones[(y // 32) * 7 % 4] * rows[y] / 0.86
    # Sunlit board lips with paired, recessed iron nail heads.
    yy, xx = np.mgrid[:h, :w]
    col *= (1.04 - 0.27 * (yy % 32 < 2) + 0.16 * (yy % 32 == 3))[..., None]
    for end in (10, w - 11):
        d = np.hypot(xx - end, yy % 32 - 16)
        col[d < 3.1] *= 0.48
        col[d < 2.2] = rgb("514438")
        col[(d < 2) & (yy % 32 < 16)] = rgb("e6c798")
    save("planks", np.dstack([col, np.ones((h, w))]), out)


def puddle(out: str) -> None:
    """A shallow puddle holding the sky (128 px): a wobbling outline, a dark wet rim on the stones round it,
    the sky paler towards the far side, and a soft cloud's reflection."""
    rng = np.random.default_rng(13)
    h = w = 128
    x, y = field(h, w, 2.0, 2.0)
    d = np.hypot(x, y) + 0.13 * soft_noise(rng, h, w, 26, 26) + 0.03 * soft_noise(rng, h, w, 9, 9)
    t = np.clip(y * 0.5 + 0.5, 0, 1)[..., None]
    col = rgb("7fa9ad") * (1 - t) + rgb("4d7478") * t
    cloud = eased(0.15, 0.7, soft_noise(rng, h, w, 34, 14)) * (1.0 - eased(0.4, 0.66, d))
    col = laid(col, cloud * 0.4, np.tile(rgb("eef5f4"), (h, w, 1)))
    glint = np.exp(-(((d - 0.6) / 0.035) ** 2)) * (1.0 - eased(-0.5, 0.1, y))
    col = laid(col, glint * 0.7, np.tile(rgb("f4fafa"), (h, w, 1)))
    ripple = np.hypot((x + 0.16) * 0.68, (y - 0.12) * 1.5)
    arc = np.exp(-((ripple - 0.25) / 0.021) ** 2) * eased(0.04, 0.22, np.abs(x + 0.16))
    col = laid(col, arc * 0.86, rgb("e5fcf8"))
    water = 1.0 - eased(0.68, 0.72, d)
    wet = 1.0 - eased(0.74, 0.95, d)
    col = laid(np.tile(rgb("3c4644"), (h, w, 1)), water, col)
    save("puddle", np.dstack([col, np.maximum(water * 0.72, wet * 0.42)]), out)


def grate(out: str) -> None:
    """An iron drain grate in a stone frame (32 x 32)."""
    h = w = 32
    col = np.tile(rgb("8d98a1"), (h, w, 1))
    col[4:28, 4:28] = rgb("1e2224")
    for x in range(6, 27, 4):
        col[4:28, x:x + 2] = rgb("4a4e52")
        col[5:27, x] = rgb("808995")
    col[14:17, 4:28] = rgb("464452")
    col[14, 4:28] = rgb("aaa9a2")
    col[:2] = rgb("d2c7ae")
    col[29:] = rgb("535466")
    for y in (2, 28):
        for x in (2, 28):
            col[y:y + 2, x:x + 2] = rgb("36323a")
    a = np.ones((h, w), dtype=np.float32)
    save("grate", np.dstack([col, a]), out)


def shoals(out: str) -> None:
    """The shoals (512 x 512 for about 8.6 x 8.4 m): clear shallow water over a bed of rounded pebbles, broken
    ripples of foam running down it, dry stones at its two banks; it melts into the river up and down stream."""
    rng = np.random.default_rng(15)
    h, w = 512, 512
    x, y = field(h, w, 8.6, 8.4)
    bed = np.tile(rgb("8d8a72"), (h, w, 1)) * (1.0 + 0.1 * soft_noise(rng, h, w, 20, 20))[..., None]
    for count, size in ((420, (7.0, 14.0)), (900, (3.0, 7.0))):
        cover, light, tone = pebbles(rng, h, w, count, size, 0.8)
        stones = (rgb("7f8f90") + (rgb("c4b08a") - rgb("7f8f90")) * (0.5 + 0.5 * tone[..., None])) * (0.62 + 0.55 * light[..., None])
        bed = laid(bed * (1.0 - 0.3 * np.roll(cover, 3, axis=0)[..., None]), cover, stones)
    side = np.abs(x) + 0.35 * soft_noise(rng, h, w, 40, 60) + 0.1 * soft_noise(rng, h, w, 10, 10)
    deep = 1.0 - eased(2.3, 3.7, side)  # deepest in the middle, dry at the banks
    water = rgb("196e89") + (rgb("54bcba") - rgb("196e89")) * (0.5 + 0.5 * soft_noise(rng, h, w, 70, 40))[..., None]
    col = laid(bed, deep * 0.72, water)
    flow = soft_noise(rng, h, w, 60, 9) + 0.5 * soft_noise(rng, h, w, 18, 5)
    lines = np.exp(-(((flow - 0.55) / 0.09) ** 2)) * deep * eased(-0.5, 0.3, soft_noise(rng, h, w, 60, 60))
    col = laid(col, lines * 0.8, np.tile(rgb("f0f8f6"), (h, w, 1)))
    # Broken banks of white water either side of the deeper channel.
    froth = np.exp(-((side - 2.87 + 0.18 * flow) / 0.19) ** 2)
    col = laid(col, froth * eased(-0.4, 0.6, flow) * 0.74, rgb("defff6"))
    shine = np.exp(-(((side - 3.35) / 0.12) ** 2))
    col = laid(col, shine * 0.35, np.tile(rgb("f0f8f6"), (h, w, 1)))
    ends = 1.0 - eased(3.4, 4.0, np.abs(y) + 0.35 * soft_noise(rng, h, w, 40, 40) * 0.6)
    banks = 1.0 - eased(3.95, 4.1, side)
    save("shoals", np.dstack([col, ends * banks]), out)


def main() -> None:
    a = kit.args()
    out = os.path.join(a.out, "marks")
    os.makedirs(out, exist_ok=True)
    for paint in (gravel, planks, puddle, grate, shoals):
        paint(out)


main()
