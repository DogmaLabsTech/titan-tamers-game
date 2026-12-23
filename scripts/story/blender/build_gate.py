"""Builds the town gate to the wild area in headless Blender and exports it as a GLB.

Run from the repo root, Blender 4.2 or newer:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_gate.py -- \
      --out assets/story --blend-dir <scratch folder>
Saves <blend-dir>/town-gate.blend too, for asset checks.

Stone posts with caps, two plank doors with braces and iron hinges, a beam with a sign plate. It is
one mesh with one vertex-coloured material (one draw call) on a three-bone skeleton: "frame" (posts,
beam, sign), "door_left" and "door_right", each door bone standing upright on its hinge line, so
scripts/story/gate.gd swings a door by turning its bone round the vertical. Sizes match TownLayout
(GATE_SIZE 4.5 m wide, posts GATE_POST_X = 1.92 m out, GATE_POST_SIZE); the doors close the gap
between the posts. The front (the town side) faces -Y here, +Z in Godot.
"""

import math
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piece_kit  # noqa: E402  (Blender runs this file as a script, so its folder is added by hand)
from piece_kit import Piece  # noqa: E402

FOUNDATION = (0.36, 0.34, 0.33)
STONE = (0.52, 0.5, 0.48)
STONE_LIGHT = (0.68, 0.65, 0.6)
WOOD = (0.36, 0.2, 0.09)
WOOD_LIGHT = (0.66, 0.45, 0.24)
METAL = (0.12, 0.12, 0.14)
SIGN_MARK = (0.95, 0.5, 0.12)

POST_X = 1.92
# The door's hinge line, just inside the post's inner face (1.92 - 0.3 = 1.62).
HINGE_X = 1.6


def door(p: Piece, side: float) -> None:
    """One door (side -1 left, 1 right): planks rising to the middle, two rails, a brace, iron
    hinges on the post side. Every part moves with the door's bone."""
    bone = "door_left" if side < 0 else "door_right"
    for i in range(4):
        x0 = 0.03 + i * 0.4
        mid = x0 + 0.185
        top = 2.15 - 0.32 * (mid / 1.63) ** 2
        p.box((0.37, 0.1, top - 0.12), (side * mid, 0.0, (top + 0.12) / 2.0), WOOD_LIGHT, bevel=0.015, bone=bone)
    rails = (0.42, 1.67)
    for z in rails:
        p.box((1.55, 0.06, 0.15), (side * (0.03 + 1.55 / 2.0), -0.06, z), WOOD, bone=bone)
    start, end = Vector((side * 1.48, 0.0, rails[0] + 0.05)), Vector((side * 0.18, 0.0, rails[1] - 0.05))
    span = end - start
    tilt = Matrix.Rotation(-math.atan2(span.z, span.x), 4, "Y")
    p.box((span.length, 0.05, 0.13), tuple((start + end) / 2.0 + Vector((0.0, -0.06, 0.0))), WOOD, turn=tilt,
          bone=bone)
    for z in rails:
        p.box((0.42, 0.045, 0.08), (side * 1.36, -0.0925, z), METAL, bone=bone)
        p.cone(0.045, 0.045, 0.18, (side * HINGE_X, -0.09, z - 0.09), METAL, sides=6, bone=bone)
    # The latch bar on the left door's front.
    if side < 0:
        p.box((0.36, 0.06, 0.08), (-0.18, -0.05, 1.14), METAL, bone=bone)


def gate(name: str) -> object:
    p = Piece(name)
    p.bone("frame", (0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    for side, bone in ((-1.0, "door_left"), (1.0, "door_right")):
        p.bone(bone, (side * HINGE_X, 0.0, 0.0), (side * HINGE_X, 0.0, 1.0), parent="frame")
    for side in (-1.0, 1.0):
        x = side * POST_X
        p.box((0.66, 0.6, 0.25), (x, 0.0, 0.125), FOUNDATION, bevel=0.02)
        p.box((0.6, 0.56, 2.55), (x, 0.0, 0.1 + 2.55 / 2.0), STONE, bevel=0.03)
        for z in (1.0, 1.9):
            p.box((0.62, 0.58, 0.1), (x, 0.0, z), STONE_LIGHT)
        p.box((0.64, 0.58, 0.12), (x, 0.0, 2.66), STONE_LIGHT, bevel=0.02)
        p.cone(0.42, 0.0, 0.3, (x, 0.0, 2.7), STONE, sides=4, turn=math.pi / 4.0)
        door(p, side)
    p.box((3.4, 0.32, 0.25), (0.0, 0.0, 2.375), WOOD, bevel=0.02)
    p.box((1.7, 0.11, 0.55), (0.0, -0.155, 2.475), WOOD)
    p.box((1.5, 0.05, 0.41), (0.0, -0.225, 2.475), WOOD_LIGHT)
    p.cone(0.13, 0.13, 0.05, (0.0, -0.23, 2.475), SIGN_MARK, sides=12, axis=Matrix.Rotation(math.pi / 2.0, 3, "X"))
    return p.finish()


def main() -> None:
    a = piece_kit.args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    piece_kit.clear_scene()
    piece_kit.export(gate("town-gate"), a.out, a.blend_dir)


main()
