"""Builds the clothing shop's hats. From the repo root, with Blender's Python (python3 -m pip install bpy):
  python3 scripts/clothes/blender/build_hats.py [name ...]     (none: all of them)
Each hat is a file in hats/ with a make(), and COLOURS: its other colours, each a list of hex pairs (this one becomes that one), painted
as a picture of its own, colours/<hat>--<colour>.jpg, for the same shape. HATS_COLOURS=0 leaves them out. HATS_OUT writes somewhere else than assets/clothes/hats (a try)."""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "hats")]
import hat_kit  # noqa: E402

names = [n.replace("-", "_") for n in sys.argv[1:]] or sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "hats")) if f.endswith(".py"))
for name in names:
    hat_kit.start()
    hat_kit.SWAP, hat_kit.PAINT_ONLY = {}, ""
    hat = importlib.import_module(name)
    hat.make()
    for colour, pairs in (hat.COLOURS.items() if os.environ.get("HATS_COLOURS", "1") == "1" else ()):
        hat_kit.SWAP, hat_kit.PAINT_ONLY = dict(pair.split(">") for pair in pairs.split()), colour
        importlib.reload(hat).make()
