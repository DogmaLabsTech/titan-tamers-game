#!/usr/bin/env python3
"""Draws the card shop's keeper: a plain picture made here from simple shapes.

Writes assets/pack/benny.webp (235 x 569), assets/pack/benny-shop.webp (twice that) and assets/pack/benny-shadow.png (his
soft shadow, 24 pixels larger on every side, at a third of the size). The eyes, the neck and the feet stand where
scripts/pack/shop_keeper.gd expects them, so a picture that replaces this one must keep to those spots.
Run from the repo root: python3 scripts/pack/art/draw_shopkeeper.py   (needs pillow)
"""

import os

from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "assets", "pack")
WIDE, TALL = 235, 569
FINE = 8  # drawn this many times larger, then made small: smooth edges
SKIN, SKIN_DARK = (240, 196, 160, 255), (222, 172, 134, 255)
HAIR, SHIRT, SHIRT_DARK = (120, 84, 60, 255), (74, 150, 156, 255), (58, 122, 130, 255)
APRON, APRON_DARK = (244, 226, 190, 255), (214, 190, 146, 255)
LEGS, SHOES, INK, WHITE = (72, 74, 104, 255), (62, 48, 44, 255), (46, 36, 40, 255), (255, 255, 255, 255)
EYES = ((90, 141), (166, 133))


def draw() -> Image.Image:
    im = Image.new("RGBA", (WIDE * FINE, TALL * FINE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def box(x0, y0, x1, y1, r, c):
        d.rounded_rectangle([x0 * FINE, y0 * FINE, x1 * FINE, y1 * FINE], r * FINE, fill=c)

    def ball(x, y, rx, ry, c):
        d.ellipse([(x - rx) * FINE, (y - ry) * FINE, (x + rx) * FINE, (y + ry) * FINE], fill=c)

    box(66, 400, 113, 552, 16, LEGS)
    box(124, 400, 171, 552, 16, LEGS)
    ball(84, 552, 36, 17, SHOES)
    ball(153, 552, 36, 17, SHOES)
    box(28, 236, 66, 398, 19, SHIRT_DARK)
    box(170, 236, 208, 398, 19, SHIRT_DARK)
    ball(47, 402, 18, 18, SKIN)
    ball(189, 402, 18, 18, SKIN)
    box(52, 214, 184, 430, 40, SHIRT)
    box(98, 190, 140, 236, 14, SKIN_DARK)
    box(72, 282, 164, 462, 14, APRON)
    box(90, 350, 146, 400, 8, APRON_DARK)
    d.line([(84 * FINE, 286 * FINE), (100 * FINE, 222 * FINE)], fill=APRON, width=9 * FINE)
    d.line([(152 * FINE, 286 * FINE), (138 * FINE, 222 * FINE)], fill=APRON, width=9 * FINE)
    ball(119, 100, 98, 90, HAIR)
    ball(24, 142, 17, 20, SKIN_DARK)
    ball(214, 134, 17, 20, SKIN_DARK)
    ball(119, 130, 94, 86, SKIN)
    d.pieslice([22 * FINE, 6 * FINE, 216 * FINE, 150 * FINE], 180, 360, fill=HAIR)
    for x, y in EYES:
        ball(x, y, 16, 13, WHITE)
        ball(x + 2, y, 8, 10, INK)
        ball(x + 5, y - 4, 3, 3, WHITE)
    d.arc([96 * FINE, 150 * FINE, 164 * FINE, 192 * FINE], 20, 160, fill=INK, width=4 * FINE)
    ball(130, 160, 7, 5, SKIN_DARK)
    return im


def main() -> None:
    big = draw()
    big.resize((WIDE, TALL), Image.LANCZOS).save(os.path.join(OUT, "benny.webp"), lossless=True)
    twice = big.resize((WIDE * 2, TALL * 2), Image.LANCZOS)
    twice.save(os.path.join(OUT, "benny-shop.webp"), lossless=True)
    room = Image.new("L", (WIDE + 48, TALL + 48), 0)
    room.paste(big.resize((WIDE, TALL), Image.LANCZOS).getchannel("A"), (24, 24))
    alpha = room.filter(ImageFilter.GaussianBlur(9)).resize((95, 206), Image.LANCZOS)
    Image.merge("LA", (Image.new("L", alpha.size, 255), alpha)).save(os.path.join(OUT, "benny-shadow.png"))


if __name__ == "__main__":
    main()
