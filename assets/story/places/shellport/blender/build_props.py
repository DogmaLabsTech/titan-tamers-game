"""Builds Shellport's own props into
assets/story/places/shellport/props/.

Run from the repo root in headless Blender:
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/shellport/blender/build_props.py -- \
      --out assets/story/places/shellport [--only canoe,crate] [--blend-dir <scratch>]

Each is a prop in place.gd's "props" (drawn by ModelRows: every copy of one model and tint is one
MultiMesh, in the toon shading), its origin at the middle of its footprint on the ground, its front
to +z (south). Its blocking box is place.gd's (PROP_BLOCKS there). The canoe's hull is pale so a
tint gives each canoe its colour. block.glb is an empty marker (one tiny triangle under the ground):
the blocking box of a post drawn inside a scene model (the lanterns, the signs) is a prop of it.
"""

import math
import os
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as kit  # noqa: E402
from shell_kit import Model  # noqa: E402

CEDAR = "7a5636"
CEDAR_LIGHT = "8a6a46"
DARK = "4a3a2a"
IRON = "2b2b2e"
PLANK = ["9a7650", "8a6644", "a8825a"]
STONE = ["8d98a1", "9b9184", "a49a8b", "7f8a92", "b39a7a"]
LEAF = ["24473a", "2f5a3c", "3a6a46"]
PINK = "e07aa6"


def bench_plank() -> list:
    """A plank bench facing south: three seat planks, a dark back, iron ends."""
    m = Model("BenchPlank")
    for k in range(3):
        m.box((0.0, 0.45, -0.05 + k * 0.14), (1.6, 0.05, 0.12), PLANK[k])
    for k in range(2):
        m.box((0.0, 0.72 + k * 0.17, -0.25), (1.6, 0.12, 0.04), "5a4a3a", pitch=-10.0)
    for sx in (-0.7, 0.7):
        m.box((sx, 0.22, 0.05), (0.06, 0.44, 0.06), IRON)
        m.box((sx, 0.22, -0.18), (0.06, 0.44, 0.06), IRON)
        m.box((sx, 0.65, -0.24), (0.06, 0.5, 0.05), IRON, pitch=-10.0)
        m.box((sx, 0.62, -0.06), (0.06, 0.05, 0.42), IRON)
    return [m.finish()]


def bike_rack() -> list:
    """A dark iron hoop rack for four bikes."""
    m = Model("BikeRack")
    for k in range(4):
        x = -0.45 + k * 0.3
        for a0 in range(8):
            t0, t1 = a0 / 8 * math.pi, (a0 + 1) / 8 * math.pi
            m.beam((x, 0.75 * math.sin(t0) if a0 else 0.0, 0.12 * math.cos(t0)),
                   (x, 0.75 * math.sin(t1) if a0 < 7 else 0.0, 0.12 * math.cos(t1)), 0.035, IRON)
    m.box((0.0, 0.02, 0.0), (1.2, 0.04, 0.32), "6f7478")
    return [m.finish()]


def stone_planter() -> list:
    """A river-stone planter with a small rhododendron in flower."""
    m = Model("StonePlanter")
    m.box((0.0, 0.22, 0.0), (1.3, 0.44, 0.6), "6f7a80")
    for k in range(10):
        x = -0.55 + (k % 5) * 0.275
        z = 0.3 if k < 5 else -0.3
        m.blob((x, 0.22, z), 0.17, STONE[k % 5], squash=(1.0, 1.1, 0.6), wobble=0.15, detail=0)
    m.box((0.0, 0.43, 0.0), (1.2, 0.04, 0.5), "4a3a2a")
    for k in range(3):
        m.blob((-0.35 + k * 0.35, 0.72, 0.0), 0.3, LEAF[k], squash=(1.0, 0.8, 0.9), wobble=0.2, detail=0)
    for k in range(5):
        m.blob((-0.45 + k * 0.22, 0.92 + 0.05 * (k % 2), 0.08 * (k % 3 - 1)), 0.09, PINK, wobble=0.2, detail=0)
    return [m.finish()]


def canoe() -> list:
    """An upturned canoe 3.6 m long (along z), pale so a tint colours it; a dark keel line."""
    m = Model("Canoe")
    m.ball((0.0, 0.0, 0.0), 1.8, "f4ead8", squash=(0.22, 0.17, 1.0), segments=16)
    m.box((0.0, 0.3, 0.0), (0.04, 0.02, 3.0), "c8bca4")
    m.box((0.0, 0.03, 0.0), (0.84, 0.06, 2.6), "b0a48c")
    return [m.finish()]


def canoe_rack() -> list:
    """A cedar rack (3 m along z) holding three canoes, orange, yellow and green, stacked."""
    m = Model("CanoeRack")
    for z in (-1.1, 1.1):
        for sx in (-0.5, 0.5):
            m.box((sx, 0.9, z), (0.1, 1.8, 0.1), CEDAR)
        for y in (0.45, 1.0, 1.55):
            m.box((0.0, y, z), (1.15, 0.08, 0.12), CEDAR_LIGHT)
    for k, col in enumerate(("d8642f", "e8c13a", "4f9a5a")):
        y = 0.62 + k * 0.55
        m.paint = "grain"  # painted wood: a green lump would wear the leaves
        m.ball((0.0, y, 0.0), 1.6, col, squash=(0.23, 0.12, 1.0), segments=14)
        m.paint = ""
    return [m.finish()]


def paddle_barrel() -> list:
    """A barrel with four paddles standing in it."""
    m = Model("PaddleBarrel")
    m.cylinder((0.0, 0.0, 0.0), 0.3, 0.8, "a8774a", sides=12)
    for y in (0.12, 0.68):
        m.cylinder((0.0, y, 0.0), 0.31, 0.05, IRON, sides=12)
    for k, col in enumerate(("d8642f", "3d8fa0", "e8c13a", "f2ede2")):
        a = k / 4 * math.tau
        x, z = 0.12 * math.cos(a), 0.12 * math.sin(a)
        m.beam((x, 0.5, z), (x * 1.8, 1.45, z * 1.8), 0.04, CEDAR_LIGHT)
        m.ball((x * 1.9, 1.5, z * 1.9), 0.12, col, squash=(0.6, 1.5, 0.15), segments=8)
    return [m.finish()]


def minnow_tank() -> list:
    """A teal bait tank on legs, its water open at the top."""
    m = Model("MinnowTank")
    m.box((0.0, 0.45, 0.0), (1.0, 0.5, 0.6), "3d8fa0")
    m.box((0.0, 0.69, 0.0), (0.9, 0.02, 0.5), "6fbfbf")
    for k in range(4):
        m.box((-0.3 + k * 0.2, 0.705, 0.05 * (k % 2)), (0.05, 0.01, 0.015), "c0c8c0")
    for sx in (-0.45, 0.45):
        for sz in (-0.25, 0.25):
            m.box((sx, 0.1, sz), (0.06, 0.2, 0.06), IRON)
    return [m.finish()]


def crate() -> list:
    """A slatted wooden crate."""
    m = Model("Crate")
    m.box((0.0, 0.3, 0.0), (0.58, 0.58, 0.58), "a07a4a")
    for y in (0.08, 0.3, 0.52):
        m.box((0.0, y, 0.0), (0.6, 0.06, 0.6), "8a6a3e")
    return [m.finish()]


def crate_stack() -> list:
    """Three crates stacked, one of apples."""
    m = Model("CrateStack")
    for x, y, z in ((-0.31, 0.0, 0.0), (0.31, 0.0, 0.05), (0.0, 0.6, 0.02)):
        m.box((x, y + 0.3, z), (0.58, 0.58, 0.58), "a07a4a")
        for dy in (0.08, 0.3, 0.52):
            m.box((x, y + dy, z), (0.6, 0.06, 0.6), "8a6a3e")
    for k in range(6):
        m.ball((-0.12 + (k % 3) * 0.12, 1.22, -0.1 + (k // 3) * 0.2), 0.07, ["c8352a", "d94a2f"][k % 2], segments=8)
    return [m.finish()]


def rod_rack() -> list:
    """A cedar rack with five fishing rods leaning in it."""
    m = Model("RodRack")
    m.box((0.0, 0.1, 0.0), (1.0, 0.08, 0.2), CEDAR)
    m.box((0.0, 1.0, -0.05), (1.0, 0.06, 0.08), CEDAR)
    for sx in (-0.47, 0.47):
        m.box((sx, 0.55, -0.05), (0.06, 1.1, 0.06), CEDAR)
    for k in range(5):
        x = -0.36 + k * 0.18
        m.beam((x, 0.12, 0.03), (x + 0.05, 1.55, -0.1), 0.025, ["d8642f", "3a3a3a", "4f9a5a", "3a3a3a", "e8c13a"][k])
        m.cylinder((x + 0.01, 0.4, 0.06), 0.03, 0.06, "c0c0c0", axis="south", sides=6)
    return [m.finish()]


def millstone() -> list:
    """An old millstone leaning on a wall (facing south)."""
    m = Model("Millstone")
    m.cylinder((0.0, 0.55, -0.12), 0.55, 0.25, "9b9184", axis="south", sides=16)
    m.cylinder((0.0, 0.55, 0.0), 0.12, 0.15, "5a5850", axis="south", sides=8)
    for k in range(6):
        a = k / 6 * math.tau
        m.beam((0.15 * math.cos(a), 0.55 + 0.15 * math.sin(a), 0.135), (0.5 * math.cos(a + 0.4), 0.55 + 0.5 * math.sin(a + 0.4), 0.135),
               0.02, "857c71")
    return [m.finish()]


def flour_sacks() -> list:
    """A pile of cream flour sacks."""
    m = Model("FlourSacks")
    for x, y, z in ((-0.28, 0.0, 0.0), (0.28, 0.0, 0.05), (0.0, 0.32, 0.02), (0.05, 0.0, -0.25)):
        m.blob((x, y + 0.18, z), 0.3, "efe6d2", squash=(1.0, 0.6, 0.75), wobble=0.08, detail=1)
        m.box((x, y + 0.34, z), (0.08, 0.05, 0.08), "c9b98f")
    return [m.finish()]


def hand_cart() -> list:
    """A plank hand-cart with two dark wheels and long handles, a sack in it."""
    m = Model("HandCart")
    m.box((0.0, 0.55, 0.0), (0.85, 0.06, 1.1), PLANK[0])
    for sx in (-0.42, 0.42):
        m.box((sx, 0.72, 0.0), (0.04, 0.3, 1.1), PLANK[1])
        m.cylinder((sx * 1.08, 0.35, 0.1), 0.35, 0.08, DARK, axis="x", sides=12)
        m.beam((sx * 0.9, 0.58, -0.5), (sx * 0.9, 0.62, -1.0), 0.05, CEDAR)
    m.box((0.0, 0.72, 0.5), (0.85, 0.3, 0.04), PLANK[2])
    m.cylinder((-0.4, 0.35, 0.1), 0.04, 0.8, IRON, axis="x", sides=6)
    m.blob((0.0, 0.8, 0.1), 0.28, "efe6d2", squash=(1.0, 0.6, 0.8), wobble=0.08)
    return [m.finish()]


def hay_bale() -> list:
    """A straw bale with two cords."""
    m = Model("HayBale")
    m.box((0.0, 0.35, 0.0), (1.1, 0.7, 0.7), "d8c070", bevel=0.05)
    for sx in (-0.3, 0.3):
        m.box((sx, 0.35, 0.0), (0.03, 0.72, 0.72), "a8904a")
    for k in range(6):
        m.box((-0.45 + k * 0.18, 0.72, 0.1 * (k % 3 - 1)), (0.12, 0.02, 0.02), "e8d088", yaw=k * 30.0)
    return [m.finish()]


def firewood_stack() -> list:
    """Split logs stacked between two end posts."""
    m = Model("FirewoodStack")
    for sx in (-0.7, 0.7):
        m.box((sx, 0.45, 0.0), (0.08, 0.9, 0.08), CEDAR)
    for row in range(4):
        for k in range(6):
            m.cylinder((-0.62 + k * 0.25, 0.12 + row * 0.22, -0.35), 0.11, 0.7, ["b08a5a", "9a7448", "c09a68"][(k + row) % 3],
                       axis="south", sides=5)
    return [m.finish()]


def mailbox() -> list:
    """A teal mailbox on a cedar post, its flag up."""
    m = Model("Mailbox")
    m.box((0.0, 0.55, 0.0), (0.1, 1.1, 0.1), CEDAR)
    m.box((0.0, 1.12, 0.05), (0.24, 0.2, 0.45), "3d8fa0")
    m.cylinder((-0.12, 1.22, 0.05), 0.12, 0.24, "3d8fa0", axis="x", sides=10)
    m.box((0.14, 1.3, -0.05), (0.02, 0.2, 0.04), "e2524f")
    m.box((0.14, 1.38, -0.0), (0.02, 0.06, 0.12), "e2524f")
    return [m.finish()]


def picnic_table() -> list:
    """A plank picnic table with two benches (seats along x)."""
    m = Model("PicnicTable")
    for k in range(4):
        m.box((0.0, 0.74, -0.27 + k * 0.18), (1.8, 0.05, 0.16), PLANK[k % 3])
    for sz in (-0.65, 0.65):
        m.box((0.0, 0.44, sz), (1.8, 0.05, 0.26), PLANK[1])
    for sx in (-0.7, 0.7):
        for d in (-1, 1):
            m.beam((sx, 0.0, d * 0.7), (sx, 0.72, -d * 0.1), 0.07, CEDAR)
        m.box((sx, 0.4, 0.0), (0.06, 0.06, 1.55), CEDAR)
    return [m.finish()]


def herb_bed() -> list:
    """A cedar raised bed of herbs (along z)."""
    m = Model("HerbBed")
    m.box((0.0, 0.2, 0.0), (0.9, 0.4, 2.0), CEDAR)
    m.box((0.0, 0.39, 0.0), (0.8, 0.02, 1.9), "4a3a2a")
    herbs = ["5e8a45", "7faa4c", "4f7a3c", "9ab86a"]
    for k in range(10):
        m.blob((-0.2 + (k % 2) * 0.4, 0.5, -0.8 + (k // 2) * 0.4), 0.17, herbs[k % 4], squash=(1.0, 0.8, 1.0), wobble=0.25, detail=0)
    for k in range(5):
        m.ball((0.15 * (k % 2) - 0.05, 0.66, -0.7 + k * 0.35), 0.04, ["b48ae0", "f3ecef", "ffd640"][k % 3], segments=6)
    return [m.finish()]


def rain_barrel() -> list:
    """A blue-grey rain barrel with a lid and a tap."""
    m = Model("RainBarrel")
    m.cylinder((0.0, 0.0, 0.0), 0.32, 0.95, "7f8f9a", sides=12)
    for y in (0.15, 0.78):
        m.cylinder((0.0, y, 0.0), 0.33, 0.04, "5f6a70", sides=12)
    m.cylinder((0.0, 0.95, 0.0), 0.3, 0.03, "6f7a80", sides=12)
    m.box((0.0, 0.2, 0.34), (0.05, 0.05, 0.1), "c0c0c0")
    return [m.finish()]


def bicycle() -> list:
    """A teal bicycle leaning on its stand (along x)."""
    m = Model("Bicycle")
    for sx in (-0.42, 0.42):
        for k in range(12):
            a0, a1 = k / 12 * math.tau, (k + 1) / 12 * math.tau
            m.beam((sx + 0.32 * math.cos(a0), 0.33 + 0.32 * math.sin(a0), 0.0), (sx + 0.32 * math.cos(a1), 0.33 + 0.32 * math.sin(a1), 0.0),
                   0.04, "2b2b2e")
    teal = "3d8fa0"
    m.beam((-0.42, 0.33, 0.0), (0.0, 0.33, 0.0), 0.04, teal)
    m.beam((0.0, 0.33, 0.0), (-0.12, 0.8, 0.0), 0.04, teal)
    m.beam((-0.12, 0.8, 0.0), (0.32, 0.78, 0.0), 0.04, teal)
    m.beam((0.0, 0.33, 0.0), (0.32, 0.78, 0.0), 0.04, teal)
    m.beam((0.32, 0.78, 0.0), (0.42, 0.33, 0.0), 0.035, teal)
    m.beam((-0.12, 0.8, 0.0), (-0.42, 0.33, 0.0), 0.035, teal)
    m.box((-0.14, 0.86, 0.0), (0.22, 0.05, 0.1), "3a2a1a")
    m.beam((0.32, 0.78, 0.0), (0.3, 0.98, 0.0), 0.03, "c0c0c0")
    m.box((0.3, 0.98, 0.0), (0.04, 0.03, 0.45), "c0c0c0")
    m.box((0.48, 0.85, 0.0), (0.2, 0.14, 0.24), "a07a4a")
    return [m.finish()]


def heron_fountain() -> list:
    """A round river-stone basin with a grey heron statue spouting water."""
    m = Model("HeronFountain")
    m.cylinder((0.0, 0.0, 0.0), 0.55, 0.45, "8d98a1", sides=14)
    m.cylinder((0.0, 0.44, 0.0), 0.47, 0.02, "6fbfbf", sides=14)
    m.cylinder((0.0, 0.45, 0.0), 0.08, 0.35, "7f8a92", sides=8)
    m.ball((0.0, 0.95, 0.0), 0.16, "9aa8b0", squash=(0.8, 1.0, 1.4), segments=8)
    m.beam((0.0, 1.0, 0.12), (0.0, 1.35, 0.15), 0.05, "eef2f2")
    m.ball((0.0, 1.38, 0.2), 0.06, "eef2f2", segments=6)
    m.beam((0.0, 1.38, 0.24), (0.0, 1.33, 0.42), 0.02, "e8c13a")
    for k in range(4):
        m.box((0.0, 1.1 - k * 0.15, 0.45 + k * 0.04), (0.03, 0.12, 0.03), "bfe6ea")
    for sx in (-0.05, 0.05):
        m.beam((sx, 0.78, 0.0), (sx, 0.5, 0.0), 0.02, "5a5850")
    return [m.finish()]


def stepping_stone() -> list:
    """A flat-topped grey stone (0.85 m) sitting in the shallows."""
    m = Model("SteppingStone")
    m.blob((0.0, 0.03, 0.0), 0.45, "7b9088", squash=(1.0, 0.28, 0.9), wobble=0.12, detail=1)
    m.blob((0.0, 0.11, 0.0), 0.33, "93a599", squash=(1.0, 0.1, 0.9), wobble=0.1, detail=0)
    m.blob((0.1, 0.0, 0.25), 0.22, "e6f4f2", squash=(1.2, 0.15, 0.6), wobble=0.3, detail=0)
    return [m.finish()]


def heron() -> list:
    """A grey-blue heron standing in the shallows, facing east."""
    m = Model("Heron")
    m.ball((0.0, 0.95, 0.0), 0.2, "7f8fa0", squash=(1.5, 0.9, 0.8), segments=10)
    m.beam((0.18, 1.02, 0.0), (0.24, 1.35, 0.0), 0.06, "eef2f2")
    m.ball((0.27, 1.38, 0.0), 0.07, "eef2f2", segments=8)
    m.box((0.27, 1.43, 0.0), (0.12, 0.02, 0.03), "2b2b2e")
    m.beam((0.32, 1.38, 0.0), (0.5, 1.35, 0.0), 0.025, "e8c13a")
    m.quad([(-0.28, 0.95, 0.0), (-0.48, 0.9, 0.06), (-0.48, 0.82, -0.06)], "6a7a8a")
    for sz in (-0.05, 0.05):
        m.beam((0.0, 0.8, sz), (0.0, 0.0, sz), 0.025, "c9a75a")
    return [m.finish()]


def _stake(m: Model, x: float, r: float, h: float, point: float, hex_code: str) -> None:
    """An upright log at `x` cut to a point, five-sided, with no foot (it stands in the earth)."""
    bm = bmesh.new()
    rings = [[bm.verts.new(kit.at(x + r * math.cos(k / 5 * math.tau), y, r * math.sin(k / 5 * math.tau))) for k in range(5)] for y in (-0.02, h)]
    tip = bm.verts.new(kit.at(x, h + point, 0.0))
    for k in range(5):
        j = (k + 1) % 5
        bm.faces.new((rings[0][j], rings[0][k], rings[1][k], rings[1][j]))
        bm.faces.new((rings[1][j], rings[1][k], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, hex_code, smooth=True, form="round")


def palisade() -> list:
    """2 m of the fort's palisade (along x): eight pointed logs, 3 m tall, on a rail."""
    m = Model("Palisade")
    for k in range(8):
        x = -0.875 + k * 0.25
        _stake(m, x, 0.125, 2.75 + 0.15 * math.sin(k * 2.1), 0.32, ["8a6a46", "7a5a3a", "96764e"][k % 3])
    m.box((0.0, 2.1, 0.14), (2.0, 0.12, 0.08), "5a4630")
    m.box((0.0, 0.7, 0.14), (2.0, 0.12, 0.08), "5a4630")
    return [m.finish()]


def footing() -> list:
    """The stone pad under one of the trestle's legs."""
    m = Model("Footing")
    m.box((0.0, 0.14, 0.0), (0.7, 0.3, 0.7), "828a80", bevel=0.04)
    m.blob((0.0, 0.3, 0.0), 0.2, "5e8a45", squash=(1.5, 0.2, 1.2), wobble=0.3, detail=0)
    return [m.finish()]


def log_seat() -> list:
    """A log on its side to sit on, by a campfire."""
    m = Model("LogSeat")
    m.cylinder((-0.7, 0.22, 0.0), 0.22, 1.4, "7a5a3a", axis="x", sides=8)
    for sx in (-0.7, 0.7):
        m.cylinder((sx, 0.22, 0.0), 0.2, 0.01, "c49a62", axis="x", sides=8)
    return [m.finish()]


def fallen_leaves() -> list:
    """The sycamore leaves' litter: a thin patch of yellow-green fallen leaves (flat cards)."""
    m = Model("FallenLeaves")
    cols = ["c9c48a", "a8b86a", "d8c070", "8fb862"]
    for k in range(18):
        a = k * 2.4
        r = 0.2 + (k % 6) * 0.22
        m.quad([(r * math.cos(a) - 0.07, 0.012, r * math.sin(a)), (r * math.cos(a), 0.012, r * math.sin(a) - 0.1),
                (r * math.cos(a) + 0.07, 0.012, r * math.sin(a)), (r * math.cos(a), 0.012, r * math.sin(a) + 0.1)], cols[k % 4], two_sided=False)
    return [m.finish()]


def block_marker() -> list:
    """An empty marker: one tiny triangle under the ground (a blocking box needs a model)."""
    m = Model("Block")
    m.quad([(0.0, -2.0, 0.0), (0.01, -2.0, 0.0), (0.0, -2.0, 0.01)], "000000", two_sided=False)
    return [m.finish()]


# ------------------------------------------------------------ hats for the townspeople (place.gd "people")
# A hat's origin sits on the top of the head (StoryFigure puts it at 1.6 m); its band reaches a little
# lower so it sits on the head, not over it.
def _brim(m: Model, r: float, colour: str, y: float = -0.06) -> None:
    m.cylinder((0.0, y, 0.0), r, 0.025, colour, sides=14)


def hat_bucket() -> list:
    """The angler's khaki bucket hat with a fishing fly on its band."""
    m = Model("HatBucket")
    m.cylinder((0.0, -0.13, 0.0), 0.2, 0.08, "c9b98f", top=0.24, sides=14)
    m.cylinder((0.0, -0.1, 0.0), 0.15, 0.2, "c9b98f", top=0.13, sides=14)
    m.cylinder((0.0, -0.06, 0.0), 0.155, 0.04, "a89a78", sides=14)
    m.box((0.12, -0.04, 0.09), (0.05, 0.03, 0.02), "e8742f")
    return [m.finish()]


def hat_straw() -> list:
    """A wide straw hat with a pink band."""
    m = Model("HatStraw")
    _brim(m, 0.32, "d9bf7a", -0.09)
    m.cylinder((0.0, -0.08, 0.0), 0.15, 0.16, "d9bf7a", top=0.12, sides=14)
    m.cylinder((0.0, -0.07, 0.0), 0.152, 0.04, "e07aa6", sides=14)
    return [m.finish()]


def hat_wide() -> list:
    """The hiker's brown wide-brim hat."""
    m = Model("HatWide")
    _brim(m, 0.28, "8e5a3a", -0.08)
    m.cylinder((0.0, -0.07, 0.0), 0.15, 0.17, "8e5a3a", top=0.11, sides=12)
    m.cylinder((0.0, -0.06, 0.0), 0.152, 0.035, "5a3a24", sides=12)
    return [m.finish()]


def hat_cap() -> list:
    """A soft cap with a peak (tinted by the person's own look: teal for the paddler kid)."""
    m = Model("HatCap")
    m.ball((0.0, -0.06, 0.0), 0.16, "3d8fa0", squash=(1.0, 0.7, 1.0), segments=12)
    m.box((0.0, -0.08, 0.17), (0.2, 0.02, 0.14), "2f7484")
    return [m.finish()]


def hat_cream_cap() -> list:
    """The miller's soft cream cap."""
    m = Model("HatCreamCap")
    m.ball((0.0, -0.05, 0.0), 0.17, "e8e0cc", squash=(1.05, 0.65, 1.05), segments=12)
    m.box((0.0, -0.09, 0.16), (0.2, 0.02, 0.1), "d8ccb0")
    return [m.finish()]


def hat_helmet() -> list:
    """The paddler's blue helmet with vents."""
    m = Model("HatHelmet")
    m.ball((0.0, -0.08, 0.0), 0.18, "3d6fa0", squash=(1.0, 0.85, 1.1), segments=12)
    for k in range(3):
        m.box((-0.06 + k * 0.06, 0.07, 0.0), (0.025, 0.02, 0.18), "24456a")
    return [m.finish()]


# ===================================================================== the gorge's own props
## The props' own light (a toon shade) warms grey, so their stones are painted cooler than the landmarks'.
RIVER = ["84958f", "788984", "9aaaa0", "a39c80", "6b7a74", "aeac90"]
MOSS = ["5e8a45", "4f7a3c", "6b9a4e"]
BLEACHED = ["a8a293", "9a9485", "8f897a"]


def stump_mushrooms() -> list:
    """A cut stump 0.5 m across with rings on top, roots into the ground, bracket fungi on its side
    and a ring of red-capped, white-spotted mushrooms round its foot."""
    m = Model("StumpMushrooms", 41)
    m.cylinder((0.0, 0.0, 0.0), 0.3, 0.5, "7a5636", top=0.26, sides=9)
    m.cylinder((0.0, 0.5, 0.0), 0.255, 0.02, "c8a878", sides=9)
    m.cylinder((0.0, 0.51, 0.0), 0.15, 0.015, "a8885a", sides=9)
    for k in range(5):
        a = k / 5 * math.tau
        m.beam((0.2 * math.cos(a), 0.18, 0.2 * math.sin(a)), (0.5 * math.cos(a), -0.02, 0.5 * math.sin(a)), 0.1, "5a4a38")
    for k, y in enumerate((0.22, 0.34)):
        m.cylinder((0.27, y, 0.05 * k), 0.12, 0.03, "e8d8b0", sides=7)
    for k in range(7):
        a = k / 7 * math.tau + 0.3
        r = 0.55 + 0.08 * (k % 2)
        x, z = r * math.cos(a), r * math.sin(a)
        h = 0.1 + 0.04 * (k % 3)
        m.cylinder((x, 0.0, z), 0.025, h, "f4ecd8", sides=5)
        m.ball((x, h, z), 0.07, "d23a2a", squash=(1.0, 0.55, 1.0), segments=5)
        m.quad([(x + 0.01, h + 0.042, z + 0.012), (x + 0.03, h + 0.037, z + 0.02), (x + 0.03, h + 0.037, z - 0.005)], "fff8ee", two_sided=False)
    return [m.finish()]


def hollow_log() -> list:
    """A mossy hollow log 2.4 m long (along x) lying on the ground: a dark hollow at each end, moss on
    its back, a fern growing at one end."""
    m = Model("HollowLog", 42)
    m.cylinder((-1.2, 0.3, 0.0), 0.3, 2.4, "6b5440", sides=10, axis="x")
    for sx in (-1.21, 1.21):
        m.cylinder((sx - 0.01, 0.3, 0.0), 0.2, 0.02, "1e1610", sides=10, axis="x")
        m.cylinder((sx - 0.015, 0.3, 0.0), 0.29, 0.015, "a8885a", sides=10, axis="x")
    for k in range(5):
        m.blob((-0.9 + k * 0.45, 0.58, 0.0), 0.22, MOSS[k % 3], squash=(1.4, 0.3, 1.0), wobble=0.3, detail=0)
    for k in range(5):
        a = k / 5 * math.tau
        m.blade((1.0, 0.0, 0.45), (0.35 * math.cos(a), 0.35 * math.sin(a)), 0.45, 0.16, "2f6a2a", "7fb84c")
    return [m.finish()]


def river_rocks() -> list:
    """Loose river stones lying as the water left them: one big and mossy, one leaning on it, the rest strewn
    downstream, all sunk in; about 1.8 m long."""
    m = Model("RiverRocks", 43)
    m.boulder((-0.35, 0.08, -0.05), 0.42, RIVER[0], MOSS[0], squash=(1.3, 0.75, 1.0), detail=3, cover=0.6)
    for k, (x, z, r) in enumerate(((0.22, 0.2, 0.26), (0.62, -0.12, 0.18), (0.95, 0.16, 0.13), (0.42, 0.52, 0.11))):
        m.boulder((x, r * 0.1, z), r, RIVER[k + 1], squash=(1.3, 0.7, 1.0), detail=1 if r > 0.15 else 0)
    return [m.finish()]


def mossy_boulder() -> list:
    """A weathered boulder about 1.3 m across, moss thick on its top, a small one by it and a few ferns at its foot."""
    m = Model("MossyBoulder", 44)
    m.boulder((-0.03, 0.3, 0.0), 0.62, "849086", MOSS[0], squash=(1.05, 0.95, 0.95), detail=3, cover=0.5)
    m.boulder((0.5, 0.05, 0.4), 0.2, "93a097", detail=1)
    for k in range(4):
        a = k / 4 * math.tau + 0.4
        m.blade((0.6 * math.cos(a), 0.0, 0.6 * math.sin(a)), (0.3 * math.cos(a), 0.3 * math.sin(a)), 0.45, 0.15, "2f6a2a", "7fb84c")
    return [m.finish()]


def driftwood() -> list:
    """Bleached driftwood washed up on a bank: a crooked branch with two snags and a few sticks."""
    m = Model("Driftwood", 45)
    pts = [(-1.1, 0.08, 0.1), (-0.3, 0.12, -0.05), (0.5, 0.1, 0.12), (1.1, 0.14, -0.1)]
    for a, b in zip(pts, pts[1:]):
        m.beam(a, b, 0.14, BLEACHED[0], round_sides=6)
    m.beam((-0.3, 0.12, -0.05), (-0.5, 0.45, -0.4), 0.07, BLEACHED[1], round_sides=5)
    m.beam((0.5, 0.1, 0.12), (0.8, 0.38, 0.45), 0.06, BLEACHED[2], round_sides=5)
    for k in range(3):
        m.beam((-0.6 + k * 0.5, 0.03, 0.35), (-0.2 + k * 0.5, 0.03, 0.5), 0.04, BLEACHED[k % 3])
    return [m.finish()]


def creel() -> list:
    """A fisher's wicker creel with its lid and strap, and a net on a pole leaning by it."""
    m = Model("Creel", 46)
    m.box((0.0, 0.15, 0.0), (0.38, 0.3, 0.24), "c4a06a", bevel=0.02)
    for k in range(4):
        m.box((0.0, 0.04 + k * 0.08, 0.125), (0.39, 0.015, 0.01), "a07c46")
    m.box((0.0, 0.31, 0.0), (0.4, 0.03, 0.26), "a07c46", pitch=-6.0)
    m.beam((-0.18, 0.3, 0.0), (0.0, 0.55, 0.0), 0.02, "6b4428")
    m.beam((0.0, 0.55, 0.0), (0.18, 0.3, 0.0), 0.02, "6b4428")
    m.beam((0.35, 0.0, -0.15), (0.45, 1.2, -0.25), 0.03, "8a6a46")
    m.ball((0.47, 1.33, -0.27), 0.16, "d8d0c0", squash=(1.0, 1.0, 0.3), segments=8)
    return [m.finish()]


def trillium() -> list:
    """A patch of white trilliums: three-leaved stems, each with a three-petalled white flower."""
    m = Model("Trillium", 47)
    for k, (x, z) in enumerate(((0.0, 0.0), (0.25, 0.12), (-0.2, 0.18), (0.1, -0.22), (-0.28, -0.1))):
        h = 0.22 + 0.04 * (k % 2)
        m.quad([(x - 0.008, 0.0, z), (x + 0.008, 0.0, z), (x, h, z)], "4f7a3c", two_sided=False)
        for j in range(3):
            for turn, long, wide, up, hue in ((0.0, 0.15, 0.05, -0.05, "3d6c48"), (math.pi / 3, 0.1, 0.035, 0.012, "fbf6f0")):
                a = j / 3 * math.tau + k + turn
                c, s = math.cos(a), math.sin(a)
                m.quad([(x, h + up, z), (x + c * long * 0.5 + s * wide, h + up + 0.015, z + s * long * 0.5 - c * wide), (x + c * long, h + up - 0.02, z + s * long),
                        (x + c * long * 0.5 - s * wide, h + up + 0.015, z + s * long * 0.5 + c * wide)], hue, two_sided=False)
        m.quad([(x - 0.014, h + 0.03, z), (x, h + 0.03, z + 0.014), (x + 0.014, h + 0.03, z), (x, h + 0.03, z - 0.014)], "e8c13a", two_sided=False)
    return [m.finish()]


def trail_blaze() -> list:
    """A trail marker: a cedar post with a white blaze, a little roof and an arrow board."""
    m = Model("TrailBlaze", 48)
    m.box((0.0, 0.6, 0.0), (0.14, 1.2, 0.14), CEDAR)
    m.box((0.0, 0.95, 0.072), (0.08, 0.16, 0.01), "f4f4ec")
    m.slab([(-0.12, 1.22, 0.12), (0.12, 1.22, 0.12), (0.12, 1.28, -0.12), (-0.12, 1.28, -0.12)], 0.03, "5a3020")
    m.box((0.18, 0.7, 0.08), (0.3, 0.1, 0.03), "e8dcc0")
    m.quad([(0.33, 0.75, 0.095), (0.33, 0.65, 0.095), (0.42, 0.7, 0.095)], "e8dcc0")
    return [m.finish()]


def lily_pads() -> list:
    """Lily pads floating on still water, one pink-white flower among them."""
    m = Model("LilyPads", 49)
    for k, (x, z, r) in enumerate(((0.0, 0.0, 0.22), (0.4, 0.15, 0.18), (-0.35, 0.2, 0.2), (0.15, -0.4, 0.16), (-0.25, -0.3, 0.14),
                                   (0.55, -0.25, 0.12))):
        m.cylinder((x, 0.02, z), r, 0.015, ["3d7a3a", "4f8a42", "5e9a4a"][k % 3], sides=9)
    for j in range(6):
        a = j / 6 * math.tau
        m.box((0.4 + 0.05 * math.cos(a), 0.06, 0.15 + 0.05 * math.sin(a)), (0.08, 0.02, 0.04), "f8e4ee", yaw=math.degrees(-a), pitch=20.0)
    m.ball((0.4, 0.07, 0.15), 0.025, "e8c13a", segments=4)
    return [m.finish()]


def lantern_post() -> list:
    """A cedar post with an arm and a hanging lantern (its glass glows at night), for the trail."""
    m = Model("LanternPost", 50)
    m.box((0.0, 1.1, 0.0), (0.14, 2.2, 0.14), CEDAR)
    m.box((0.25, 2.1, 0.0), (0.55, 0.08, 0.08), CEDAR)
    m.beam((0.45, 2.06, 0.0), (0.45, 1.86, 0.0), 0.015, IRON)
    m.box((0.45, 1.82, 0.0), (0.16, 0.05, 0.16), IRON)
    m.box((0.45, 1.68, 0.0), (0.12, 0.22, 0.12), "ffcc77", slot=kit.GLOW)
    m.box((0.45, 1.55, 0.0), (0.16, 0.04, 0.16), IRON)
    return [m.finish()]


def rowboat() -> list:
    """A wooden rowboat 2.6 m long (along z), pale so a tint gives its colour: plank sides, two
    thwarts, oars shipped along its sides, floating (its keel just under the water line)."""
    m = Model("Rowboat", 51)
    hull = [(-1.3, 0.0), (-0.9, 0.48), (0.0, 0.6), (0.9, 0.48), (1.3, 0.12)]
    for (az, aw), (bz, bw) in zip(hull, hull[1:]):
        for side in (-1, 1):
            m.slab([(side * aw, 0.0, az), (side * bw, 0.0, bz), (side * bw * 1.08, 0.36, bz), (side * aw * 1.08, 0.36, az)], 0.05, "f4ead8")
    m.box((0.0, 0.03, 0.0), (0.8, 0.05, 2.0), "c8b494")
    m.box((0.0, 0.25, -0.2), (1.1, 0.05, 0.18), "b0a48c")
    m.box((0.0, 0.25, 0.6), (0.9, 0.05, 0.18), "b0a48c")
    m.box((0.0, 0.36, 1.2), (0.3, 0.05, 0.25), "b0a48c")
    for side in (-1, 1):
        m.beam((side * 0.5, 0.34, -0.9), (side * 0.55, 0.36, 0.9), 0.04, "a08060")
    return [m.finish()]


def fishing_post() -> list:
    """A golden fish cut from a board, on a cedar post with two turns of rope."""
    m = Model("FishingPost")
    m.cylinder((0.0, 0.0, 0.0), 0.095, 1.1, CEDAR, top=0.08, sides=8)
    m.cylinder((0.0, 1.1, 0.0), 0.08, 0.035, "c59562", top=0.065, sides=8)
    for y in (0.51, 0.56):
        m.cylinder((0.0, y, 0.0), 0.105, 0.044, "e4bf82", sides=8)
    m.box((0.0, 0.84, 0.08), (0.8, 0.41, 0.09), DARK)
    m.box((0.0, 0.84, 0.13), (0.76, 0.37, 0.025), "21616b")
    m.paint = "plain"
    m.slab([(-0.32, 0.84, 0.14), (-0.16, 0.97, 0.14), (0.03, 0.95, 0.14),
            (0.19, 0.84, 0.14), (0.03, 0.73, 0.14), (-0.16, 0.71, 0.14)], 0.034, "ffd56a")
    m.slab([(0.14, 0.84, 0.145), (0.31, 0.96, 0.145), (0.28, 0.84, 0.145),
            (0.31, 0.72, 0.145)], 0.035, "ff9848")
    m.cylinder((-0.18, 0.87, 0.17), 0.036, 0.015, IRON, sides=8, axis="south")
    return [m.finish()]


def foxfire() -> list:
    """Foxfire: a fan of small shelf mushrooms on a mossy stick, pale teal by day, glowing teal at night
    (the real gorge woods' glowing wood)."""
    m = Model("Foxfire", 62)
    m.beam((-0.5, 0.06, 0.05), (0.5, 0.1, -0.05), 0.16, "4a3a2a", round_sides=6)
    m.blob((0.1, 0.16, 0.0), 0.16, "5e8a45", squash=(1.6, 0.4, 0.8), wobble=0.3, detail=0)
    for x, z, r, h in ((-0.35, 0.12, 0.13, 0.17), (-0.12, 0.17, 0.17, 0.2), (0.14, 0.15, 0.14, 0.24), (0.34, 0.08, 0.11, 0.2),
                       (0.0, -0.12, 0.12, 0.26), (-0.28, -0.1, 0.1, 0.22)):
        m.cylinder((x, 0.0, z), 0.03, h, "cfe8dc", sides=3)
        m.cylinder((x, h, z), r, 0.07, "3fe8c8", top=r * 0.35, sides=6, slot=kit.FOX)
    return [m.finish()]


kit.run({
    "bench-plank": bench_plank, "bike-rack": bike_rack, "stone-planter": stone_planter, "canoe": canoe,
    "canoe-rack": canoe_rack, "paddle-barrel": paddle_barrel, "minnow-tank": minnow_tank, "crate": crate,
    "crate-stack": crate_stack, "rod-rack": rod_rack, "millstone": millstone, "flour-sacks": flour_sacks,
    "hand-cart": hand_cart, "hay-bale": hay_bale, "firewood-stack": firewood_stack, "mailbox": mailbox,
    "picnic-table": picnic_table, "herb-bed": herb_bed, "rain-barrel": rain_barrel, "bicycle": bicycle,
    "heron-fountain": heron_fountain, "stepping-stone": stepping_stone, "heron": heron, "palisade": palisade,
    "footing": footing, "log-seat": log_seat, "fallen-leaves": fallen_leaves, "block": block_marker,
    "hat-bucket": hat_bucket, "hat-straw": hat_straw, "hat-wide": hat_wide, "hat-cap": hat_cap,
    "hat-cream-cap": hat_cream_cap, "hat-helmet": hat_helmet,
    "stump-mushrooms": stump_mushrooms, "hollow-log": hollow_log, "river-rocks": river_rocks, "mossy-boulder": mossy_boulder,
    "driftwood": driftwood, "creel": creel, "trillium": trillium, "trail-blaze": trail_blaze, "lily-pads": lily_pads,
    "lantern-post": lantern_post, "rowboat": rowboat, "foxfire": foxfire, "fishing-post": fishing_post,
}, "props")
