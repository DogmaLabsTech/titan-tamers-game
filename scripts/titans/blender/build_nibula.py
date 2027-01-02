"""Builds Nibula (the space shark pup) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_nibula.py -- \
      --out assets/titans/nibula.glb --blend-dir <scratch folder>
Everything it shares with Cometooth and Galaxodon is in shark_kit.py; the recipe is docs/titan-bar.md.

From its card: a round shark pup with the night sky on its back, great blue eyes, a happy mouth with one tooth, a pale belly, pink cheeks, glowing gills
and a little tail of comet light. It swims in the air. About 0.95 m to its back fin; front faces -Y.
"""

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import part_kit as pk  # noqa: E402  (found next to this script)
import shark_kit as sk  # noqa: E402

DEEP = "#1a1a80"


class Nibula(sk.Shark):
    def paint(self, spot: pk.Spot) -> None:
        super().paint(spot)
        cheek = np.linalg.norm((np.abs(spot.p) * (1, 0, 0) + spot.p * (0, 1, 1) - np.array((0.330, -0.44, 0.70 + self.by))) / (0.09, 0.075, 0.042), axis=1)
        spot.lay("#f070b8", 0.8 * pk.step(1.15, 0.6, cheek) * (spot.of == sk.NIGHT))

    def raised(self, by: float) -> None:
        self.by = by


sk.build("Nibula", Nibula(
    spine=[(-0.62, 0.80, 0.12), (-0.52, 0.80, 0.30), (-0.26, 0.80, 0.405), (0.06, 0.81, 0.35), (0.34, 0.86, 0.205), (0.56, 0.98, 0.12), (0.72, 1.12, 0.062)], cuts=(-0.12, 0.22, 0.44, 0.62),
    jaw=[(-0.55, 0.62, 0.12), (-0.36, 0.60, 0.20)], mouth=(-0.640, 0.690, (0.200, 0.185, 0.088), -4), hinge=(-0.44, 0.71), tongue=((0, -0.575, 0.632), (0.125, 0.115, 0.034), pk.turned(x=-6)),
    teeth=((1, 1, 0.0, 0.075, 0.034),), eye=((0.17, -0.36, 0.875), (0.70, -1.0, 0.06), (0.118, 0.132), 0.0, 0.24, (0.92, 0.94, 1.0), (0.80, 0.82)),
    colours=(DEEP, "#4a30c4", "#e23aa4", "#c4d0f4"), grain=0.85, gills=(-0.07, 0.0, 0.07), star_line=(), streams=6, fins=0.62, fin_at=-0.02, small_at=0.42, tail=(0.80, 0.62),
    scale=0.68, floats=0.15, low=0.33, open=0.7, reach=0.75, tris=4600, cell=0.0125),
    sk.stuffs(DEEP, "#3638b4", "#0e0e44"), sk.palette((0.02, 0.16, 0.75)), attack=36, walk=24)
