"""Paints a fused titan's cards from its model's pictures (take_card_shots.gd): the ink lines, the coloured ground of the
other cards, the soft shadow, and the cut-outs (assets/cards/<id>.png, <id>-back.png, cut/<id>.webp, cut/<id>-back.webp).

Run: python3 scripts/fusion/paint_cards.py --shots <folder> [--titans sizzlet,hailjaw]
"""

import argparse
import pathlib

import numpy as np
from PIL import Image, ImageFilter

CARDS = pathlib.Path(__file__).resolve().parents[2] / "assets/cards"
SIDE = 512
INK = np.array([14, 16, 30], float)
# The ground of each card, from its left upper corner to its right lower one: both parents' colours.
GROUND = {"sizzlet": ("#4aa6ee", "#f0713c"), "hailjaw": ("#6fb4f2", "#5a35c4")}
# Keep the printed size stable when the renderer catches a different frame of idle.
PRINT = {"sizzlet": (429, 410), "sizzlet-back": (396, 410),
         "hailjaw": (438, 410), "hailjaw-back": (446, 390)}


def colour(text: str) -> np.ndarray:
    return np.array([int(text[i:i + 2], 16) for i in (1, 3, 5)], float)


def grown(mask: np.ndarray, by: int) -> np.ndarray:
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(by * 2 + 1)).filter(ImageFilter.GaussianBlur(1.2)), float) / 255


def inked(shot: pathlib.Path) -> Image.Image:
    """The titan on nothing, with ink round it and along its folds."""
    rgba = np.asarray(Image.open(shot).convert("RGBA"), float)
    ways = np.asarray(Image.open(shot.with_name(shot.stem + "-ways.png")).convert("RGB").filter(ImageFilter.GaussianBlur(1.0)), float) / 127.5 - 1
    a = rgba[..., 3] / 255
    paint = rgba[..., :3] / np.maximum(a, 1e-3)[..., None] if rgba[..., :3].max() > 255 else rgba[..., :3]
    # Livelier, as the painted cards are.
    grey = paint.mean(-1, keepdims=True)
    paint = np.clip(128 + (grey + (paint - grey) * 1.22 - 128) * 1.10 + 6, 0, 255)
    fold = np.zeros(a.shape)
    for dy, dx in ((0, 3), (3, 0), (2, 2), (2, -2)):
        turn = 1 - (ways * np.roll(ways, (dy, dx), (0, 1))).sum(-1) / np.maximum(np.linalg.norm(ways, axis=-1) * np.linalg.norm(np.roll(ways, (dy, dx), (0, 1)), axis=-1), 1e-3)
        fold = np.maximum(fold, turn)
    line = np.clip((fold - 0.45) / 0.5, 0, 1) * (a > 0.9)
    line = np.asarray(Image.fromarray((line * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)), float) / 255 * 0.72
    paint = paint * (1 - line[..., None]) + INK * line[..., None]
    # Light from the top left picks out the silhouette inside the dark keyline.
    rim = a * (1 - np.roll(a, (11, 8), (0, 1)))
    paint += (np.array([255, 250, 208]) - paint) * (.80 * rim)[..., None]
    out = grown(a > 0.5, 7)
    rgb = INK * (1 - a[..., None]) + paint * a[..., None]
    return Image.fromarray(np.dstack([rgb, np.maximum(out, a) * 255]).astype(np.uint8), "RGBA")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", required=True, type=pathlib.Path)
    ap.add_argument("--titans", default="sizzlet,hailjaw")
    args = ap.parse_args()
    for name in args.titans.split(","):
        for side, tail in (("front", ""), ("back", "-back")):
            titan = inked(args.shots / f"{name}-{side}.png")
            titan = titan.crop(titan.getbbox())
            titan = titan.resize(PRINT[name + tail], Image.LANCZOS)
            cut = Image.new("RGBA", (titan.width + 16, titan.height + 16))
            cut.paste(titan, (8, 8))
            (CARDS / "cut").mkdir(exist_ok=True)
            cut.save(CARDS / "cut" / f"{name}{tail}.webp", quality=92, method=6)
            y, x = np.mgrid[0:SIDE, 0:SIDE] / (SIDE - 1)
            low, high = (colour(c) for c in GROUND[name])
            mix = np.clip((x + y) / 2 * 1.25 - 0.12, 0, 1)[..., None]
            ground = low * (1 - mix) + high * mix
            glow = np.exp(-(((x - 0.5) / 0.42) ** 2 + ((y - 0.45) / 0.42) ** 2))[..., None]
            # The two colours spiral together behind the titan. Hailjaw's rays
            # have flat icy facets, while Sizzlet has rounded waves.
            dx, dy = x - .5, y - .49
            radius = np.hypot(dx, dy)
            angle = np.arctan2(dy, dx) + radius * (1.15 if name == "sizzlet" else -.32)
            ray = np.cos(angle * 12)
            if name == "hailjaw":
                ray = np.arccos(ray) / np.pi * 2 - 1
            flare = .44 * glow + (.09 * ray + .05)[..., None] * np.clip(glow * 2, 0, 1)
            ground += (255 - ground) * flare
            for px, py, size in ((.105, .19, .052), (.18, .12, .029), (.91, .29, .053), (.945, .39, .026), (.125, .69, .036)):
                star = (np.sqrt(abs(x - px)) + np.sqrt(abs(y - py))) / np.sqrt(size)
                ground += (255 - ground) * (.8 * np.clip((1 - star) * 14, 0, 1))[..., None]
            foot = 452
            oval = ((x * 511 - 256) / (titan.width * .46)) ** 2 + ((y * 511 - foot + 6) / 24) ** 2
            shadow = (.23 * np.clip(2 - 2 * oval, 0, 1) + .42 * np.exp(-oval * 3))[..., None]
            card = Image.fromarray((ground * (1 - shadow) + np.array([40, 20, 70]) * shadow).clip(0, 255).astype(np.uint8), "RGB")
            card.paste(titan, ((SIDE - titan.width) // 2, foot - titan.height + 8), titan)
            card.save(CARDS / f"{name}{tail}.png", optimize=True)
            print(name + tail, titan.size)


if __name__ == "__main__":
    main()
