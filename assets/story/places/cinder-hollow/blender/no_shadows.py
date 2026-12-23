#!/usr/bin/env python3
"""Keeps Cinder Hollow's parts that need no shadow out of the shadow passes: each drawn surface costs a draw call
in every shadow split. Writes Godot's own import setting ("mesh_instance/cast_shadow": 0, per node) into the
.glb.import files of the landmarks and buildings here (and the pieces' import script into a new model's). Run from the repo root after Godot's --import has made
the .import files, then run --import again when it says something changed:
  python3 assets/story/places/cinder-hollow/blender/no_shadows.py
Every mesh here is at its model's root (K.run exports no nesting); one that is not stops this script. Props and
scenes are out of it: ModelRows draws them, and reads no such setting (their "Beam" lights cast none anyway).
(tests/story/test_hollow_night.gd checks the result on the imported models.)"""

import json
import os
import re
import struct

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Whole models that cast none: flat ground, far scenery.
FLAT = ("trail", "hill-long", "hill-ridge", "hill-round", "river-lights", "forge-lights", "rails")


def node_names(glb: str) -> list:
    with open(glb, "rb") as f:
        f.seek(12)
        length = struct.unpack("<I", f.read(8)[:4])[0]
        data = json.loads(f.read(length))
    nested = [data["nodes"][c]["name"] for n in data["nodes"] for c in n.get("children", []) if "mesh" in data["nodes"][c]]
    if nested:
        raise SystemExit("no_shadows: %s has nested meshes (%s): write their whole path" % (glb, ", ".join(nested)))
    return [n["name"] for n in data["nodes"] if "mesh" in n]


def main() -> None:
    changed = 0
    for group in ("landmarks", "buildings"):
        for folder, _dirs, files in os.walk(os.path.join(HERE, group)):
            for name in sorted(files):
                if not name.endswith(".glb"):
                    continue
                glb = os.path.join(folder, name)
                off = [n for n in node_names(glb) if name[:-4] in FLAT or n.endswith("-light")
                       or re.match(r"(Hour|Minute)Hand\d$", n)]
                nodes = {"PATH:" + n: {"mesh_instance/cast_shadow": 0} for n in sorted(off)}  # Godot's own order
                value = json.dumps({"nodes": nodes}, indent=0) if nodes else "{}"
                with open(glb + ".import") as f:
                    text = f.read()
                new = re.sub(r"_subresources=\{.*?\n?\}(?=\n[a-z]|\n*$)", lambda _m: "_subresources=" + value, text, flags=re.S)
                # a new model's .import has no import script yet (its colours and glow come from it)
                new = new.replace('import_script/path=""', 'import_script/path="res://scripts/story/piece_import.gd"')
                if new != text:
                    with open(glb + ".import", "w") as f:
                        f.write(new)
                    changed += 1
    print("no_shadows: %d .import files changed%s" % (changed, "; run Godot's --import again" if changed else ""))


main()
