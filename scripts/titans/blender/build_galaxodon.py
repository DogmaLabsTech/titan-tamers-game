"""Builds Galaxodon (the giant shark that wears a ring, like Saturn) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_galaxodon.py -- \
      --out assets/titans/galaxodon.glb --blend-dir <scratch folder>
Everything it shares with Nibula and Cometooth is in shark_kit.py; the recipe is docs/titan-bar.md.

From its card: a huge shark as dark as deep space with pink and violet clouds in its skin, burning eyes under heavy brows, an underbite of great teeth,
glowing gills, a constellation down each side and round its back a ring of light and rocks, three bands wide. It swims in the air. About 2.6 m; front
faces -Y.
"""

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import part_kit as pk  # noqa: E402  (found next to this script)
import shark_kit as sk  # noqa: E402

DEEP = "#0b0828"
HEART, TIP = np.array((0.0, 0.62, 1.60)), pk.turned(x=-16, z=-14)
BANDS = ((0.80, 0.045, "#ffc070", "#6a3a10"), (0.925, 0.055, "#f078d0", "#5a1450"), (1.045, 0.036, "#64d0ff", "#0e4a70"))


def band(at, turn: np.ndarray, r: float, half: float, thin: float) -> tuple:
    """A flat band round `at`, its axis the y of `turn`."""
    def far(p: np.ndarray) -> np.ndarray:
        q = (p - at) @ turn
        a, b = np.abs(np.hypot(q[:, 0], q[:, 2]) - r) - half + 0.008, np.abs(q[:, 1]) - thin + 0.008
        return np.minimum(np.maximum(a, b), 0.0) + np.hypot(np.maximum(a, 0.0), np.maximum(b, 0.0)) - 0.008
    return far, np.array(at) - r - half, np.array(at) + r + half


class Galaxodon(sk.Shark):
    def raised(self, by: float) -> None:
        at = HEART + (0, 0, by)
        rng, ring = np.random.default_rng(5), pk.Shape()
        for r, half, *_ in BANDS:
            ring.add(band(at, TIP, r, half, 0.016), sk.ICE)
        for _ in range(26):  # rocks caught in it; they hold the bands together
            a, r, size = rng.uniform(0, 2 * math.pi), rng.uniform(0.80, 1.05), rng.choice([0.030, 0.045, 0.065], p=[0.45, 0.35, 0.20])
            ring.add(pk.ball(at + TIP @ np.array((math.cos(a) * r, rng.uniform(-0.02, 0.02), math.sin(a) * r)), size * rng.uniform(0.8, 1.2, 3), pk.turned(*rng.uniform(0, 180, 3))), sk.ROCK, 0.006)

        def paint(spot: pk.Spot) -> None:
            q = (spot.p - at) @ TIP
            r = np.hypot(q[:, 0], q[:, 2])
            for middle, half, colour, glow in BANDS:
                on = (np.abs(r - middle) < half + 0.02) * (spot.of == sk.ICE)
                spot.lay(colour, on, 0.4, glow)
                spot.lay("#ffffff", 0.35 * pk.step(0.35, 0.0, np.abs(((r - middle) / half + 0.5) % 0.66 - 0.33)) * on, None, glow)
            spot.lay("#4c3c84", 0.5 * pk.step(0.45, 0.70, pk.NOISE(spot.p, 0.05)) * (spot.of == sk.ROCK))
        self.extra = [pk.Part("Ring", "ring", "Ring", "Ring", 3300, ring, 0.0125, paint=paint)]
        self.more_bones = [("ring", at, at + TIP @ np.array((0, 0.4, 0)), "body")]

    def more(self, rot: dict, t: float, much: float) -> dict:
        w = 2 * math.pi * t  # it wobbles, as a coin does before it lies down
        rot["ring"] = (6.0 * much * math.sin(w), 0, 6.0 * much * (math.cos(w) - (1.0 if much == 1.0 else math.cos(w))))
        return rot


sk.build("Galaxodon", Galaxodon(
    spine=[(-1.46, 1.66, 0.10), (-1.28, 1.68, 0.29), (-0.85, 1.66, 0.46), (-0.28, 1.60, 0.55), (0.30, 1.57, 0.43), (0.74, 1.64, 0.28), (1.08, 1.84, 0.165), (1.28, 2.04, 0.10)], cuts=(-0.62, 0.22, 0.66, 1.04),
    jaw=[(-1.36, 1.05, 0.11), (-1.02, 1.08, 0.19), (-0.60, 1.26, 0.34)], mouth=(-1.22, 1.35, (0.37, 0.48, 0.215), -13), hinge=(-0.78, 1.24), tongue=((0, -1.10, 1.205), (0.19, 0.28, 0.06), pk.turned(x=-13)),
    teeth=((1, 11, 1.2, 0.205, 0.050), (-1, 11, 1.1, 0.165, 0.046)), eye=((0.14, -1.06, 1.80), (1.0, -1.0, 0.02), (0.100, 0.086), 14.0, 0.24, (1.0, 0.55, 0.05), (0.62, 0.70)),
    brow=((0.305, -1.205, 1.930), (0.175, 0.075, 0.048), pk.turned(y=-27, z=44)),
    colours=(DEEP, "#3a1688", "#d41e8c", "#a894e4"), grain=1.35, rosy=0.07, gills=(-0.56, -0.43, -0.30), star_line=((-0.18, 0.44), (0.05, 0.68), (0.28, 0.36), (0.52, 0.62), (0.76, 0.28), (0.98, 0.48)),
    fins=1.18, fin_at=-0.10, small_at=0.62, tail=(0.74, 0.66), scale=0.90, floats=0.15, low=0.54, open=1.0, reach=1.6, tris=6200, cell=0.018),
    sk.stuffs(DEEP, "#241c66", "#050418"), sk.palette((0.95, 0.10, 0.02)), attack=48, walk=36)
