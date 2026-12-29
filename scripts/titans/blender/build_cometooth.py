"""Builds Cometooth (the comet shark) in headless Blender and exports it as a GLB.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_cometooth.py -- \
      --out assets/titans/cometooth.glb --blend-dir <scratch folder>
Everything it shares with Nibula and Galaxodon is in shark_kit.py; the recipe is docs/titan-bar.md.

From its card: a quick young shark of night sky, blue and cyan, with a toothy grin, sharp brows, glowing gills, a constellation down each side and a tail
of comet light. It swims in the air. About 1.5 m to its back fin; front faces -Y.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import part_kit as pk  # noqa: E402  (found next to this script)
import shark_kit as sk  # noqa: E402

DEEP = "#12145e"

sk.build("Cometooth", sk.Shark(
    spine=[(-1.10, 1.16, 0.07), (-0.95, 1.17, 0.20), (-0.60, 1.15, 0.33), (-0.15, 1.13, 0.37), (0.30, 1.13, 0.29), (0.66, 1.21, 0.18), (0.94, 1.38, 0.105), (1.10, 1.54, 0.066)], cuts=(-0.42, 0.24, 0.58, 0.90),
    jaw=[(-0.93, 0.90, 0.09), (-0.66, 0.92, 0.19)], mouth=(-0.90, 1.00, (0.26, 0.32, 0.105), -10), hinge=(-0.60, 0.98), tongue=((0, -0.82, 0.935), (0.13, 0.19, 0.035), pk.turned(x=-9)),
    teeth=((1, 11, 1.10, 0.115, 0.030), (-1, 10, 1.0, 0.090, 0.026)), eye=((0.10, -0.80, 1.245), (0.95, -1.0, 0.02), (0.072, 0.066), 12.0, 0.24, (0.80, 0.96, 1.0), (0.70, 0.76)),
    brow=((0.228, -0.918, 1.340), (0.120, 0.052, 0.032), pk.turned(y=-27, z=44)),
    colours=(DEEP, "#3a2cb0", "#1698e0", "#b8d2f4"), grain=1.0, gills=(-0.36, -0.27, -0.18), star_line=((-0.10, 0.42), (0.10, 0.66), (0.30, 0.34), (0.50, 0.60), (0.68, 0.26), (0.86, 0.46)),
    streams=8, fins=0.86, fin_at=0.0, small_at=0.60, tail=(0.78, 0.62), scale=0.90, floats=0.17, low=0.56, open=1.0, reach=1.15, tris=5400, cell=0.0135),
    sk.stuffs(DEEP, "#2c30a0", "#0a0a38"), sk.palette((0.01, 0.42, 0.62)), attack=42, walk=28)
