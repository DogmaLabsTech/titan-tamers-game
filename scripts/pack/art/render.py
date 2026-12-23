#!/usr/bin/env python3
"""Renders art.html's drawings into assets/pack/*.png (headless Chrome, then ImageMagick to crop).
From the repo root: python3 scripts/pack/art/render.py [--chrome /opt/google/chrome/chrome]
The type gems on them are models (scripts/pack/blender/build_gems.py): make those first.
Then let Godot import them: godot --headless --path . --import
"""
import argparse
import pathlib
import subprocess
import tempfile

here = pathlib.Path(__file__).resolve().parent
out = here.parents[2] / "assets" / "pack"
# file name -> (what art.html draws, width, height)
ART = {"card-back": ("back", 750, 1047), "silver-crest": ("pack", 750, 1250)}

parser = argparse.ArgumentParser()
parser.add_argument("--chrome", default="/opt/google/chrome/chrome")
chrome = parser.parse_args().chrome
with tempfile.TemporaryDirectory() as temp:
    for name, (what, width, height) in ART.items():
        shot = pathlib.Path(temp) / f"{name}.png"
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        "--default-background-color=00000000", f"--user-data-dir={temp}/profile",
                        f"--window-size={max(width, 800)},{height + 200}", "--virtual-time-budget=4000",
                        f"--screenshot={shot}", f"{(here / 'art.html').as_uri()}#{what}"],
                       check=True, capture_output=True, timeout=120)
        subprocess.run(["magick", str(shot), "-crop", f"{width}x{height}+0+0", "+repage", "-strip",
                        str(out / f"{name}.png")], check=True)
        print(f"assets/pack/{name}.png {width}x{height}")
