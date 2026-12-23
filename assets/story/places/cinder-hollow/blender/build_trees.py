"""Builds Cinder Hollow's own autumn trees in headless Blender, one GLB each:
red maples, small gold ornamental pears, tall yellow tulip poplars, pale-trunked sycamores (the river's),
gold hickories, orange oaks and dark pines.

Run from the repo root, Blender 4.2 or newer (made with 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/story/places/cinder-hollow/blender/build_trees.py -- \
      --out assets/story/places/cinder-hollow/trees --blend-dir <scratch folder>
(HOLLOW_ONLY=name1,name2 builds only those.)

Each tree stands with its origin at the foot of its trunk; place.gd sizes and turns each copy.
"""

import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hollow_kit import *  # noqa: E402,F401,F403
import hollow_kit as K  # noqa: E402

BUDGETS = K.budgets("trees")

BARK = K.hexc("4A3A2E")
BARK_PALE = K.hexc("CFC4B0")
MAPLE_LEAVES = [K.hexc("A8321E"), K.hexc("C2412A"), K.hexc("8E2A1A")]
PEAR_LEAVES = [K.hexc("E2B33E"), K.hexc("F0C85A"), K.hexc("C9922E")]
POPLAR_LEAVES = [K.hexc("E8C640"), K.hexc("D9A33A"), K.hexc("F2D768")]
SYCAMORE_LEAVES = [K.hexc("D9A33A"), K.hexc("C08A2E"), K.hexc("E6BE5C")]
HICKORY_LEAVES = [K.hexc("D9A33A"), K.hexc("E8B84A"), K.hexc("B98A2A")]
OAK_LEAVES = [K.hexc("C8641E"), K.hexc("D9772A"), K.hexc("A84E18"), K.hexc("E89A3A")]
PINE = [K.hexc("24402E"), K.hexc("2E4E38"), K.hexc("1C3426")]


def crown(p: object, blobs: list, colours: list, seed: int) -> None:
    """Leaf blobs [(x, up, south, radius)], each a colour of `colours`, a little lumpy."""
    rng = random.Random(seed)
    for i, (x, y, z, r) in enumerate(blobs):
        p.gball(r, (x, y, z), colours[i % len(colours)], detail=2, wobble=0.18, seed=rng.randrange(1000),
                squash=0.85)


def trunk(p: object, height: float, radius: float, colour: tuple, branches: list = ()) -> None:
    p.gcyl(radius, radius * 0.6, height, (0, 0, 0), colour, sides=6)
    for a, b in branches:
        p.gbeam(a, b, radius * 0.7, colour, sides=4)


def oak(name: str) -> object:
    """An autumn oak, 6 m: a broad, round orange crown on a short, thick trunk."""
    p = K.KPiece(name)
    trunk(p, 2.6, 0.24, BARK, [((0, 1.9, 0), (1.0, 3.0, 0.3)), ((0, 2.1, 0), (-1.0, 3.1, -0.3)),
                               ((0, 2.3, 0), (0.1, 3.2, -1.0))])
    crown(p, [(0, 3.9, 0, 1.6), (1.1, 3.6, 0.4, 1.1), (-1.1, 3.7, -0.3, 1.15), (0.3, 3.5, -1.1, 1.0),
              (-0.3, 3.4, 1.1, 1.0), (0.2, 4.9, 0.1, 1.1)], OAK_LEAVES, 61)
    return p.finish()


def maple(name: str) -> object:
    """A red maple, 5.6 m, narrower than an oak."""
    p = K.KPiece(name)
    trunk(p, 3.2, 0.16, BARK, [((0, 2.2, 0), (0.6, 3.2, 0.2)), ((0, 2.5, 0), (-0.5, 3.4, -0.2))])
    crown(p, [(0, 3.6, 0, 1.2), (0.55, 4.3, 0.2, 0.9), (-0.5, 4.4, -0.2, 0.9), (0.1, 5.0, 0, 0.75),
              (0.2, 3.3, 0.6, 0.8), (-0.3, 3.4, -0.6, 0.8)], MAPLE_LEAVES, 11)
    return p.finish()


def pear(name: str) -> object:
    """A small ornamental pear, 3 m, a tidy gold oval."""
    p = K.KPiece(name)
    trunk(p, 1.6, 0.1, BARK)
    crown(p, [(0, 2.0, 0, 0.8), (0, 2.7, 0, 0.62), (0.35, 1.9, 0.2, 0.55), (-0.35, 2.1, -0.2, 0.55)], PEAR_LEAVES, 21)
    return p.finish()


def poplar(name: str) -> object:
    """A tulip poplar, 9 m, tall and straight with a yellow crown up high."""
    p = K.KPiece(name)
    trunk(p, 6.5, 0.2, BARK)
    crown(p, [(0, 5.2, 0, 1.0), (0.3, 6.3, 0.1, 0.95), (-0.25, 7.2, -0.1, 0.85), (0.1, 8.1, 0, 0.7),
              (0.4, 5.6, -0.4, 0.7), (-0.4, 6.0, 0.4, 0.7)], POPLAR_LEAVES, 31)
    return p.finish()


def sycamore(name: str) -> object:
    """A river sycamore, 7 m: a pale, patchy trunk and a wide, open gold crown."""
    p = K.KPiece(name)
    trunk(p, 4.6, 0.22, BARK_PALE, [((0, 3.0, 0), (1.2, 4.4, 0.2)), ((0, 3.3, 0), (-1.1, 4.6, -0.3)),
                                    ((0, 3.6, 0), (0.2, 5.0, -0.9))])
    for y in (1.0, 2.1, 3.2):
        p.gbox((0.25, 0.3, 0.05), (0.0, y, 0.2), K.hexc("9C9484"), turn_deg=y * 70.0)
    crown(p, [(1.2, 4.8, 0.2, 1.1), (-1.1, 5.0, -0.3, 1.1), (0.2, 5.6, -0.8, 1.0), (0.1, 5.9, 0.4, 1.0),
              (0, 6.5, 0, 0.8)], SYCAMORE_LEAVES, 41)
    return p.finish()


def hickory(name: str) -> object:
    """A hickory, 6 m, a round gold crown on a straight grey trunk."""
    p = K.KPiece(name)
    trunk(p, 3.4, 0.18, K.hexc("5E554C"), [((0, 2.6, 0), (0.7, 3.5, 0)), ((0, 2.8, 0), (-0.6, 3.6, 0.3))])
    crown(p, [(0, 4.2, 0, 1.4), (0.8, 4.0, 0.3, 1.0), (-0.8, 4.3, -0.2, 1.0), (0.2, 5.2, 0.1, 1.0),
              (-0.2, 3.8, 0.8, 0.8)], HICKORY_LEAVES, 51)
    return p.finish()


def pine_dark(name: str) -> object:
    """A dark ridge pine, 7.5 m: four stacked cones, so the fire tower and the dome stand out."""
    p = K.KPiece(name)
    trunk(p, 1.6, 0.16, BARK)
    for i, (y, r, h) in enumerate([(1.0, 1.7, 2.4), (2.4, 1.35, 2.2), (3.7, 1.0, 2.0), (4.9, 0.65, 2.6)]):
        p.gcyl(r, 0.05, h, (0, y, 0), PINE[i % 3], sides=8)
    return p.finish()


BUILDERS = {
    "oak": oak,
    "maple": maple,
    "pear": pear,
    "poplar": poplar,
    "sycamore": sycamore,
    "hickory": hickory,
    "pine-dark": pine_dark,
}

if __name__ == "__main__":
    K.run(BUILDERS, BUDGETS)
