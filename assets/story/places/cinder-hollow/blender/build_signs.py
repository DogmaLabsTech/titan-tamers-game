"""Builds Cinder Hollow's signs with their words in headless Blender,
one GLB each: the words are real letters in the model (Blender's own font), so no Label3D is needed.

Run from the repo root, Blender 4.2 or newer (made with 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/story/places/cinder-hollow/blender/build_signs.py -- \
      --out assets/story/places/cinder-hollow/signs --blend-dir <scratch folder>
(HOLLOW_ONLY=name1,name2 builds only those.)

Each sign stands on the ground with its origin at its foot, read from the south (+z in Godot).
Words are short and kind, at most 8 letters a word ("Cinder Hollow" is the one exception, as on the map).
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hollow_kit import *  # noqa: E402,F401,F403
import hollow_kit as K  # noqa: E402

BUDGETS = K.budgets("signs")


def post_sign(name: str, lines: list, width: float, board: tuple = K.CREAM, ink: tuple = K.SOOT,
              top: float = 1.9, post: tuple = K.IRON, two_posts: bool = True) -> object:
    """A board on one or two posts; `lines` = [(words, letter height)], top line first."""
    p = K.KPiece(name)
    height = sum(h * 1.6 for _w, h in lines) + 0.12
    middle = top - height / 2.0
    xs = (-width / 2.0 + 0.08, width / 2.0 - 0.08) if two_posts else (0.0,)
    for x in xs:
        p.gbox((0.08, top + 0.1, 0.08), (x, (top + 0.1) / 2.0, -0.06), post)
        p.gcyl(0.06, 0.02, 0.08, (x, top + 0.1, -0.06), post, sides=4)
    p.gbox((width, height, 0.05), (0, middle, 0.0), board, bevel=0.01)
    p.gbox((width + 0.06, 0.04, 0.07), (0, middle + height / 2.0, 0.0), post)
    p.gbox((width + 0.06, 0.04, 0.07), (0, middle - height / 2.0, 0.0), post)
    y = middle + height / 2.0 - 0.06
    for words, h in lines:
        y -= h * 0.8
        p.gtext(words, h, (0, y, 0.031), ink)
        y -= h * 0.8
    return p.finish()


def a_board(name: str, lines: list) -> object:
    """A folding chalk board with words in chalk on its front."""
    p = K.KPiece(name)
    t = K.Matrix.Rotation(math.radians(12), 4, "X")
    t2 = K.Matrix.Rotation(math.radians(-12), 4, "X")
    p.gbox((0.6, 0.9, 0.04), (0, 0.45, 0.1), K.WOOD, tilt=t)
    p.gbox((0.5, 0.75, 0.01), (0, 0.47, 0.125), K.COAL, tilt=t)
    p.gbox((0.6, 0.9, 0.04), (0, 0.45, -0.1), K.WOOD, tilt=t2)
    y = 0.66
    for words, h in lines:
        # the board leans back 12 degrees: each line sits on its face
        lean = (y - 0.47) * math.tan(math.radians(12))
        p.gtext(words, h, (0, y, 0.135 - lean), K.CREAM)
        y -= h * 1.7
    return p.finish()


def welcome_arch(name: str) -> object:
    """Two iron posts over Broad Street (x +-1.9) with the town's board: "Welcome to Cinder Hollow" and,
    under it, "The Forge Town"."""
    p = K.KPiece(name)
    for x in (-1.9, 1.9):
        p.gbox((0.4, 0.35, 0.4), (x, 0.175, 0), K.STONE, bevel=0.03)
        p.gcyl(0.08, 0.07, 3.4, (x, 0.35, 0), K.IRON, sides=8)
        p.gball(0.12, (x, 3.82, 0), K.BRASS, detail=1)
        n = len(p.parts)
        p.gball(0.11, (x, 3.05, 0.14), K.EMBER, detail=1)
        p.glowing(n)
        p.gbeam((x, 3.05, 0.0), (x, 3.05, 0.12), 0.03, K.IRON, sides=4)
    p.gbox((3.9, 0.08, 0.08), (0, 3.62, 0), K.IRON)
    p.gbox((3.5, 0.5, 0.06), (0, 3.3, 0.0), K.TEAL, bevel=0.01)
    p.gbox((3.56, 0.04, 0.08), (0, 3.56, 0.0), K.BRASS)
    p.gbox((3.56, 0.04, 0.08), (0, 3.04, 0.0), K.BRASS)
    p.gtext("Welcome to Cinder Hollow", 0.22, (0, 3.3, 0.036), K.GOLD)
    for x in (-0.6, 0.6):
        p.gbeam((x, 3.04, 0.0), (x, 2.84, 0.0), 0.02, K.IRON, sides=3)
    p.gbox((1.5, 0.26, 0.04), (0, 2.71, 0.0), K.CREAM, bevel=0.01)
    p.gtext("The Forge Town", 0.12, (0, 2.71, 0.026), K.BRICK)
    return p.finish()


def arrow_sign(name: str, arrows: list) -> object:
    """A trail post with arrow boards: [(words, 1 east or -1 west, height)]."""
    p = K.KPiece(name)
    p.gbox((0.12, 1.7, 0.12), (0, 0.85, 0), K.WOOD_DARK)
    p.gcyl(0.08, 0.02, 0.12, (0, 1.7, 0), K.WOOD_DARK, sides=4)
    for words, side, y in arrows:
        length = 0.16 * len(words) * 0.62 + 0.35
        s = side
        outline = [(-0.05 * s, y - 0.15), (length * s, y - 0.15), ((length + 0.15) * s, y), (length * s, y + 0.15),
                   (-0.05 * s, y + 0.15)]
        if s < 0:
            outline.reverse()
        p.gprism(outline, 0.05, 0.085, K.WOOD_LIGHT)
        p.gtext(words, 0.15, ((length / 2.0 + 0.02) * s, y, 0.091), K.SOOT)
    return p.finish()


def plaque_pup(name: str) -> object:
    """A low stone with a bronze plaque, at the Cinderpup statue's foot: "Our town's pup"."""
    p = K.KPiece(name)
    p.gbox((0.9, 0.45, 0.3), (0, 0.225, 0), K.STONE, bevel=0.03)
    t = K.Matrix.Rotation(math.radians(30), 4, "X")
    p.gbox((0.8, 0.26, 0.03), (0, 0.42, 0.06), K.BRASS, tilt=t)
    p.gtext("Our town's pup", 0.07, (0, 0.425, 0.085), K.SOOT)
    return p.finish()


BUILDERS = {
    "welcome-arch": welcome_arch,
    "sign-market": lambda n: post_sign(n, [("Market", 0.26)], 1.4, board=K.MAPLE, ink=K.CREAM),
    "sign-carousel": lambda n: post_sign(n, [("Carousel", 0.24), ("Rides: free!", 0.13)], 1.6, board=K.CREAM,
                                         ink=K.MAPLE),
    "sign-river": lambda n: post_sign(n, [("Ember River", 0.2)], 1.9, board=K.TEAL, ink=K.CREAM),
    "sign-wolf-watch": lambda n: post_sign(n, [("Wolf Watch", 0.2), ("Be quiet, please", 0.11)], 1.6,
                                           board=K.WOOD_LIGHT, ink=K.SOOT, post=K.WOOD_DARK),
    "sign-star-dome": lambda n: post_sign(n, [("Star Dome", 0.2), ("Look up!", 0.13)], 1.4, board=K.VIOLET,
                                          ink=K.GOLD),
    "sign-fire-tower": lambda n: post_sign(n, [("Fire Tower", 0.2)], 1.4, board=K.WOOD_LIGHT, ink=K.MAPLE,
                                           post=K.WOOD_DARK),
    "sign-mill": lambda n: post_sign(n, [("Mill:", 0.16), ("stay out", 0.16)], 1.0, board=K.CREAM, ink=K.BRICK,
                                     top=1.4, two_posts=False),
    "sign-hot": lambda n: post_sign(n, [("Hot!", 0.18), ("Stand back", 0.11)], 0.8, board=K.EMBER, ink=K.SOOT,
                                    top=1.3, two_posts=False),
    "a-board-apples": lambda n: a_board(n, [("Fresh", 0.11), ("apples", 0.11)]),
    "a-board-shop": lambda n: a_board(n, [("Shop is", 0.1), ("open", 0.1)]),
    "trail-sign-lake": lambda n: arrow_sign(n, [("Lake", -1, 1.4)]),
    "trail-sign-crest": lambda n: arrow_sign(n, [("Fire Tower", -1, 1.4), ("Star Dome", 1, 1.0)]),
    "plaque-pup": plaque_pup,
}

if __name__ == "__main__":
    K.run(BUILDERS, BUDGETS)
