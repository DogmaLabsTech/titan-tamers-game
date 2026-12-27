"""Lays Glim's pictures (build_glim.py) on one sheet for the game: 4 across (the mouths: shut, small, wide, round), 3 down
(the eyes: open, blink, happy) and a last row with the three wing pictures.

    python3 scripts/dex/blender/pack_glim.py <folder with the pictures> assets/dex/guide/glim.webp   (needs Pillow)
"""
import os
import sys

from PIL import Image

CELL = 384
EYES = ["open", "blink", "happy"]
MOUTHS = ["shut", "small", "wide", "round"]


def main():
    folder, out = sys.argv[1:3]
    sheet = Image.new("RGBA", (CELL * 4, CELL * 4))
    names = [("%s-%s" % (e, m), x, y) for y, e in enumerate(EYES) for x, m in enumerate(MOUTHS)] + [("wings-%d" % n, n, 3) for n in range(3)]
    for name, x, y in names:
        one = Image.open(os.path.join(folder, "glim-%s.png" % name)).convert("RGBA").resize((CELL, CELL), Image.LANCZOS)
        sheet.paste(one, (x * CELL, y * CELL))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out, quality=92, method=6)
    print("saved", out, os.path.getsize(out))


main()
