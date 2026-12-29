"""Builds Starfall Summit's small models (props, trees and plants, hats) in headless
Blender, as assets/story/places/starfall-summit/<name>.glb. Each stands on its foot at the origin, facing south
(+z), sized in metres; the place's file places, turns, sizes and tints them.

Run from the repo root, in headless Blender:
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/starfall-summit/blender/summit_props.py -- \
      --out assets/story/places/starfall-summit --blend-dir <scratch folder> [--only rail-fence,rhodo-dome]
then assets/story/places/starfall-summit/blender/imports.sh.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from summit_kit import *  # noqa: E402,F401,F403
from summit_kit import Model, bounds, flat_star, lantern, log_x, log_z, run, star, GLOW  # noqa: E402

import build_trees as leaves  # noqa: E402  (scripts/story/blender: summit_kit puts it on the path)

PAPER = "f1e6c8"
FIR = "24433c"
FIR_MID = "2f5448"


def small_roof(m: Model, x: tuple, z: tuple, eave: float, ridge: float, thick: float, hex_code: str) -> None:
    """A little two-sided roof, ridge east-west, from two slabs (each slab's faces look out)."""
    mid = (z[0] + z[1]) / 2
    m.quad_slab([(x[0], ridge, mid), (x[1], ridge, mid), (x[1], eave, z[1]), (x[0], eave, z[1])], thick, hex_code)
    m.quad_slab([(x[0], eave, z[0]), (x[1], eave, z[0]), (x[1], ridge, mid), (x[0], ridge, mid)], thick, hex_code)


# ================================================================ fences, posts, steps
def rail_fence() -> list:
    """A split-rail run 2 m long along x: a post at each end, three rails zigzagging a little."""
    m = Model("RailFence", seed=51)
    for px in (-1.0, 1.0):
        m.cylinder((px, 0.0, 0.0), 0.07, 1.05, TIMBER_DARK, sides=5)
        m.cylinder((px, 1.05, 0.0), 0.075, 0.03, TIMBER_GREY, sides=5)
    for k, y in enumerate((0.32, 0.6, 0.88)):
        off = 0.05 if k % 2 else -0.05
        m.rod((-1.08, y, off), (1.08, y + 0.03, -off), 0.05, TIMBER if k != 1 else TIMBER_GREY, sides=4)
    return [m.finish()]


def trail_blaze_post() -> list:
    m = Model("TrailBlazePost", seed=52)
    m.span((-0.07, 0.07), (0.0, 1.3), (-0.07, 0.07), TIMBER)
    m.cylinder((0.0, 1.3, 0.0), 0.1, 0.05, TIMBER_DARK, top=0.02, sides=4)
    m.span((-0.045, 0.045), (0.95, 1.15), (0.07, 0.078), WHITE)
    return [m.finish()]


def log_step() -> list:
    """A water bar across the trail: a log 2.8 m long half sunk, east-west."""
    m = Model("LogStep", seed=53)
    log_x(m, (-1.4, 1.4), 0.04, 0.0, 0.14, TIMBER, ends=CHINK)
    for x in (-1.2, 1.2):
        m.cylinder((x, 0.0, 0.18), 0.04, 0.16, TIMBER_DARK, sides=4)
    return [m.finish()]


def lantern_post() -> list:
    """Starfall Summit's own lamp: a timber post with an arm and an iron lantern of amber glass hanging from a hook."""
    m = Model("LanternPost", seed=54)
    m.span((-0.11, 0.11), (0.0, 0.18), (-0.11, 0.11), SLATE)
    m.span((-0.075, 0.075), (0.18, 2.45), (-0.075, 0.075), TIMBER)
    m.span((-0.09, 0.09), (2.45, 2.52), (-0.09, 0.09), TIMBER_DARK)
    m.span((-0.04, 0.04), (2.3, 2.38), (0.0, 0.5), TIMBER_DARK)
    m.rod((0.0, 1.95, 0.07), (0.0, 2.3, 0.35), 0.022, TIMBER_DARK, sides=4)
    m.rod((0.0, 2.3, 0.45), (0.0, 2.25, 0.45), 0.012, IRON, sides=4)
    lantern(m, (0.0, 2.25, 0.45), 1.5)
    return [m.finish()]


# ================================================================ rocks and plants
def rock_outcrop() -> list:
    """A flat-topped layered slate outcrop, about 3 m long, 1.2 m high, with lichen spots."""
    m = Model("RockOutcrop", seed=55)
    layers = [(3.0, 1.6, 0.4), (2.6, 1.3, 0.35), (2.0, 1.0, 0.3), (1.3, 0.7, 0.25)]
    y = 0.0
    for i, (w, d, h) in enumerate(layers):
        ox, oz = m.rng.uniform(-0.15, 0.15), m.rng.uniform(-0.1, 0.1)
        m.box((ox, y + h / 2, oz), (w, h, d), [SLATE, SLATE_LIGHT, SLATE_DARK, "8c95a1"][i], bevel=0.06)
        y += h * 0.92
    for k in range(6):
        m.ball((m.rng.uniform(-1.0, 1.0), m.rng.choice([0.4, 0.73, 1.03]), m.rng.uniform(-0.5, 0.6)), 0.12, LICHEN,
               squash=(1.3, 0.25, 1.0), detail=5, smooth=False)
    for k in range(5):
        m.ball((m.rng.uniform(-1.5, 1.5), 0.0, m.rng.choice([-0.85, 0.85])), 0.18, SHADE, squash=(1.2, 0.7, 1.0), detail=5,
               smooth=False, floor=0.0)
    return [m.finish()]




# ================================================================ the spring, the star yard
def spring_trough() -> list:
    m = Model("SpringTrough", seed=61)
    m.span((-0.7, 0.7), (0.0, 0.6), (-0.3, 0.3), SLATE)
    m.span((-0.62, 0.62), (0.45, 0.58), (-0.22, 0.22), "4f7ea6")
    m.span((-0.75, 0.75), (0.58, 0.66), (-0.34, 0.34), SLATE_LIGHT)
    m.span((-0.62, 0.62), (0.58, 0.67), (-0.22, 0.22), "5d8fb8")
    m.span((-0.06, 0.06), (0.0, 1.0), (-0.42, -0.3), TIMBER)
    m.span((-0.05, 0.05), (0.85, 0.92), (-0.42, -0.05), TIMBER_DARK)
    m.rod((0.0, 0.88, -0.05), (0.0, 0.66, 0.0), 0.02, "8fc0e0", sides=4)
    for k in range(4):
        m.ball((m.rng.uniform(-0.6, 0.6), 0.0, m.rng.choice([-0.45, 0.42])), 0.12, SHADE, squash=(1.3, 0.6, 1.0), detail=5,
               smooth=False, floor=0.0)
    return [m.finish()]


def telescope() -> list:
    m = Model("Telescope", seed=62)
    for k in range(3):
        a = k * 2 * math.pi / 3 + 0.4
        m.rod((math.cos(a) * 0.3, 0.0, math.sin(a) * 0.3), (0.0, 1.0, 0.0), 0.022, TIMBER_DARK, sides=4)
    m.ball((0.0, 1.0, 0.0), 0.05, BRASS, detail=5)
    m.rod((0.0, 1.0, 0.25), (0.0, 1.35, -0.4), 0.075, INDIGO, sides=8)
    m.rod((0.0, 1.35, -0.4), (0.0, 1.39, -0.47), 0.09, BRASS, sides=8)
    m.rod((0.0, 0.96, 0.33), (0.0, 1.0, 0.25), 0.04, BRASS, sides=6)
    # the lens at the tube's far end and the star badge shine with cold starlight at night (Glow, star blue)
    m.rod((0.0, 1.385, -0.465), (0.0, 1.395, -0.478), 0.07, STARGLOW, sides=8, slot=GLOW)
    star(m, (0.0, 1.17), 0.05, 0.02, 0.03, STARGLOW, slot=GLOW)
    return [m.finish()]


def sundial() -> list:
    m = Model("Sundial", seed=63)
    m.cylinder((0.0, 0.0, 0.0), 0.3, 0.1, SLATE_DARK, sides=8)
    m.cylinder((0.0, 0.1, 0.0), 0.18, 0.65, SLATE, top=0.14, sides=8)
    m.cylinder((0.0, 0.75, 0.0), 0.32, 0.07, SLATE_LIGHT, sides=12)
    m.cylinder((0.0, 0.82, 0.0), 0.28, 0.01, BRASS, sides=12, smooth=False)
    m.plate([(-0.005, 0.83), (-0.005, 1.0), (0.18, 0.83)], -0.01, 0.01, BRASS)
    m.turned(90.0, (0.0, 0.0, 0.0), lambda: m.plate([(-0.005, 0.83), (-0.005, 1.0), (0.18, 0.83)], -0.01, 0.01, BRASS))
    for k in range(12):
        a = k * math.pi / 6
        m.box((math.cos(a) * 0.23, 0.835, math.sin(a) * 0.23), (0.04, 0.01, 0.015), INDIGO)
    return [m.finish()]


def armillary() -> list:
    """A brass star sphere on a slate pillar, "Look up!" on the pillar's plate."""
    m = Model("Armillary", seed=64)
    m.cylinder((0.0, 0.0, 0.0), 0.4, 0.12, SLATE_DARK, sides=8)
    m.span((-0.2, 0.2), (0.12, 0.7), (-0.2, 0.2), SLATE)
    m.span((-0.24, 0.24), (0.7, 0.78), (-0.24, 0.24), SLATE_LIGHT)
    m.span((-0.16, 0.16), (0.3, 0.52), (0.2, 0.215), BRASS)
    m.words("Look up!", (0.0, 0.41, 0.215), 0.07, INDIGO, 0.006, max_width=0.28)
    c = (0.0, 1.13, 0.0)
    m.rod((0.0, 0.78, 0.0), (0.0, 0.82, 0.0), 0.06, BRASS, sides=6)
    m.ring(c, 0.33, 0.018, BRASS, sides=16, tube_sides=4, axis="south")
    m.turned(90.0, c, lambda: m.ring(c, 0.33, 0.018, BRASS, sides=16, tube_sides=4, axis="south"))
    m.ring(c, 0.33, 0.018, BRASS, sides=16, tube_sides=4, axis="up")
    m.tilted(23.0, c, lambda: m.ring(c, 0.3, 0.02, "e0b850", sides=16, tube_sides=4, axis="up"), axis="z")
    m.rod((-0.24, 0.9, 0.0), (0.24, 1.36, 0.0), 0.012, BRASS, sides=4)
    m.ball(c, 0.08, INDIGO, detail=6)
    star(m, (0.0, 1.5), 0.08, -0.01, 0.01, STARGLOW, slot=GLOW)
    m.rod((0.0, 1.42, 0.0), (0.0, 1.46, 0.0), 0.01, BRASS, sides=4)
    return [m.finish()]


def star_stone() -> list:
    m = Model("StarStone", seed=65)
    m.cylinder((0.0, 0.0, 0.0), 0.25, 0.06, SLATE, sides=7, smooth=False)
    flat_star(m, (0.0, 0.06, 0.0), 0.16, 0.008, STARGLOW, slot=GLOW)
    return [m.finish()]


# ================================================================ the inn and the Ranger Post
def rocking_chair() -> list:
    m = Model("RockingChair", seed=66)
    for sx in (-0.25, 0.25):   # the curved rockers: three short pieces, low in the middle
        pts = [(sx, 0.1, -0.38), (sx, 0.03, -0.12), (sx, 0.03, 0.12), (sx, 0.1, 0.38)]
        for a, b in zip(pts, pts[1:]):
            m.rod(a, b, 0.025, TIMBER_DARK, sides=4)
        for sz in (-0.18, 0.18):
            m.rod((sx, 0.05, sz), (sx, 0.42, sz), 0.022, TIMBER, sides=4)
        m.rod((sx, 0.62, -0.2), (sx, 0.62, 0.2), 0.022, TIMBER, sides=4)
        m.rod((sx, 0.42, 0.18), (sx, 0.62, 0.2), 0.02, TIMBER, sides=4)
    m.span((-0.26, 0.26), (0.4, 0.45), (-0.22, 0.22), TIMBER)
    m.span((-0.24, 0.24), (0.45, 1.0), (-0.26, -0.21), TIMBER)
    for k in range(4):
        x = -0.18 + k * 0.12
        m.span((x - 0.015, x + 0.015), (0.5, 0.95), (-0.21, -0.2), TIMBER_DARK)
    m.span((-0.2, 0.2), (0.46, 0.5), (-0.18, 0.18), BARN)
    return [m.finish()]


def quilt_rail() -> list:
    """A rhododendron quilt hung over a rail, 1.6 m wide: squares of magenta, pink, cream and green."""
    m = Model("QuiltRail", seed=67)
    cols = [RHODO, PAPER, RHODO_LIGHT, SHADE]
    for i in range(6):
        for j in range(4):
            x0 = -0.75 + i * 0.25
            y0 = 0.15 + j * 0.2
            m.span((x0, x0 + 0.25), (y0, y0 + 0.2), (0.02, 0.035), cols[(i + j) % 4])
    m.span((-0.78, 0.78), (0.95, 1.0), (-0.03, 0.05), RHODO)
    m.span((-0.75, 0.75), (0.4, 0.98), (-0.04, -0.02), RHODO)
    return [m.finish()]


def rescue_sled() -> list:
    """A red rescue sled leaning on a wall (its length up the wall, along z when turned 90)."""
    m = Model("RescueSled", seed=68)
    def sled() -> None:
        m.span((-0.3, 0.3), (0.0, 0.04), (-0.9, 0.9), BARN)
        for sx in (-0.3, 0.3):
            m.span((sx - 0.03, sx + 0.03), (0.04, 0.18), (-0.9, 0.9), BARN_DARK)
        m.arch(0.0, 0.0, 0.26, 0.3, 0.88, 0.92, BARN, sides=6, start=0.0, end=math.pi)
        for z in (-0.5, 0.0, 0.5):
            m.rod((-0.3, 0.12, z), (0.3, 0.12, z), 0.012, ROPE, sides=3)
        m.span((-0.12, 0.12), (0.045, 0.05), (-0.15, 0.15), WHITE)
        m.span((-0.04, 0.04), (0.045, 0.051), (-0.45, 0.45), WHITE)
    m.tilted(-70.0, (0.0, 0.0, 0.9), lambda: m.moved((0.0, 0.0, 0.0), sled))
    return [m.finish()]


def bell_post() -> list:
    m = Model("BellPost", seed=69)
    m.span((-0.08, 0.08), (0.0, 2.2), (-0.08, 0.08), TIMBER)
    m.span((-0.05, 0.05), (1.95, 2.05), (0.0, 0.45), TIMBER_DARK)
    m.rod((0.0, 1.95, 0.4), (0.0, 1.88, 0.4), 0.012, IRON, sides=4)
    m.cylinder((0.0, 1.62, 0.4), 0.14, 0.26, BRASS, top=0.06, sides=10)
    m.ball((0.0, 1.6, 0.4), 0.035, IRON, detail=5)
    m.rod((0.0, 1.6, 0.4), (0.0, 1.1, 0.42), 0.008, ROPE, sides=3)
    m.span((-0.11, 0.11), (0.0, 0.1), (-0.11, 0.11), SLATE)
    return [m.finish()]


def notice_board(name: str, title: str, notes: list) -> list:
    m = Model(name, seed=70)
    for px in (-0.65, 0.65):
        m.span((px - 0.05, px + 0.05), (0.0, 1.75), (-0.05, 0.05), TIMBER_DARK)
    m.span((-0.7, 0.7), (0.75, 1.65), (-0.03, 0.03), TIMBER)
    m.span((-0.76, 0.76), (1.65, 1.72), (-0.06, 0.06), TIMBER_DARK)
    small_roof(m, (-0.8, 0.8), (-0.07, 0.07), 1.72, 1.84, 0.03, "4f7f62")
    m.span((-0.62, 0.62), (1.47, 1.6), (0.03, 0.035), PAPER)
    m.words(title, (0.0, 1.535, 0.035), 0.09, INDIGO, 0.005, max_width=1.1)
    for i, (text, colour) in enumerate(notes):
        x = -0.36 + (i % 2) * 0.72
        y = 1.18 - (i // 2) * 0.32
        m.span((x - 0.3, x + 0.3), (y - 0.13, y + 0.13), (0.03, 0.04), colour)
        m.words(text, (x, y, 0.04), 0.055, INDIGO if colour != INDIGO else STAR, 0.004, max_width=0.55)
        m.ball((x, y + 0.11, 0.045), 0.015, BARN, detail=4)
    return [m.finish()]


def square_board() -> list:
    return notice_board("NoticeBoard", "News", [("Lost: one red mitten.", PAPER), ("Look up tonight!", INDIGO),
                                               ("Bloom Days in June", "f6c6de"), ("Pie on Sunday", PAPER)])


def map_board() -> list:
    m = Model("MapBoard", seed=71)
    for px in (-0.65, 0.65):
        m.span((px - 0.05, px + 0.05), (0.0, 1.75), (-0.05, 0.05), TIMBER_DARK)
    m.span((-0.7, 0.7), (0.75, 1.65), (-0.03, 0.03), TIMBER)
    small_roof(m, (-0.8, 0.8), (-0.07, 0.07), 1.72, 1.84, 0.03, "4f7f62")
    m.span((-0.62, 0.62), (0.8, 1.6), (0.03, 0.035), "d9d2b0")
    m.words("Trail map", (0.0, 1.5, 0.035), 0.09, SPRUCE, 0.005, max_width=1.0)
    # the map: green balds, a red dashed trail climbing north, a star at the top
    for (x, y, r) in ((-0.3, 1.0, 0.16), (0.15, 1.2, 0.2), (0.35, 0.95, 0.14)):
        m.disc((x, y, 0.035), r, 0.004, BALD, sides=8)
    pts = [(0.0, 0.84), (-0.1, 1.0), (0.1, 1.15), (0.0, 1.32)]
    for a, b in zip(pts, pts[1:]):
        m.rod((a[0], a[1], 0.04), (b[0], b[1], 0.04), 0.012, BARN, sides=3)
    star(m, (0.0, 1.38), 0.05, 0.039, 0.045, BRASS)
    return [m.finish()]


def trail_register() -> list:
    """The trailhead's register box on a post, a little roof, "Sign in!"."""
    m = Model("TrailRegister", seed=72)
    m.span((-0.05, 0.05), (0.0, 0.9), (-0.05, 0.05), TIMBER_DARK)
    m.span((-0.2, 0.2), (0.9, 1.2), (-0.15, 0.15), TIMBER)
    small_roof(m, (-0.25, 0.25), (-0.2, 0.2), 1.2, 1.32, 0.03, "4f7f62")
    m.span((-0.16, 0.16), (1.0, 1.12), (0.15, 0.16), PAPER)
    m.words("Sign in!", (0.0, 1.06, 0.16), 0.055, BARN, 0.004, max_width=0.3)
    m.rod((0.17, 1.0, 0.16), (0.17, 0.85, 0.2), 0.008, IRON, sides=3)
    return [m.finish()]


def mailbox() -> list:
    m = Model("Mailbox", seed=73)
    m.span((-0.04, 0.04), (0.0, 0.95), (-0.04, 0.04), TIMBER_DARK)
    m.span((-0.15, 0.15), (0.95, 1.15), (-0.25, 0.25), BARN)
    m.cylinder((0.0, 1.15, -0.25), 0.15, 0.5, BARN, sides=8, axis="south")
    m.span((0.15, 0.17), (1.05, 1.35), (0.0, 0.04), "f2c030")
    m.span((0.15, 0.17), (1.27, 1.37), (0.04, 0.16), "f2c030")
    return [m.finish()]


def stick_barrel() -> list:
    m = Model("StickBarrel", seed=74)
    m.cylinder((0.0, 0.0, 0.0), 0.27, 0.75, TIMBER, top=0.3, sides=10)
    for y in (0.12, 0.62):
        m.cylinder((0.0, y, 0.0), 0.29, 0.05, IRON, sides=10, smooth=False)
    for k in range(7):
        a = k * 2.3
        x, z = math.cos(a) * 0.14, math.sin(a) * 0.14
        m.rod((x, 0.1, z), (x * 1.6, 1.35 + 0.05 * (k % 3), z * 1.6), 0.02, [TIMBER_DARK, TIMBER_GREY, OAT][k % 3], sides=4)
    return [m.finish()]


def firewood_stack() -> list:
    m = Model("FirewoodStack", seed=75)
    for row in range(4):
        n = 6 - (row % 2)
        for k in range(n):
            x = -0.68 + k * 0.27 + (0.135 if row % 2 else 0.0)
            log_z(m, (-0.28, 0.28), 0.11 + row * 0.2, x, 0.1, [TIMBER, TIMBER_DARK, TIMBER_GREY][(k + row) % 3], ends=CHINK)
    for px in (-0.85, 0.85):
        m.span((px - 0.04, px + 0.04), (0.0, 0.95), (-0.04, 0.04), TIMBER_DARK)
    return [m.finish()]


def sapling_crate() -> list:
    m = Model("SaplingCrate", seed=76)
    m.span((-0.4, 0.4), (0.0, 0.32), (-0.25, 0.25), TIMBER)
    for y in (0.1, 0.22):
        m.span((-0.41, 0.41), (y - 0.01, y + 0.01), (-0.26, 0.26), TIMBER_DARK)
    m.span((-0.38, 0.38), (0.3, 0.33), (-0.23, 0.23), "5a4636")
    for k in range(6):
        x = -0.27 + (k % 3) * 0.27
        z = -0.1 + (k // 3) * 0.2
        m.cylinder((x, 0.33, z), 0.11, 0.45, FIR if k % 2 else FIR_MID, top=0.0, sides=6)
    m.span((0.15, 0.35), (0.12, 0.24), (0.25, 0.26), PAPER)
    m.words("$3", (0.25, 0.18, 0.26), 0.07, BARN, 0.004)
    return [m.finish()]


def snowshoe_rack() -> list:
    m = Model("SnowshoeRack", seed=77)
    m.span((-0.4, 0.4), (1.1, 1.18), (-0.05, 0.05), TIMBER_DARK)
    for px in (-0.38, 0.38):
        m.span((px - 0.03, px + 0.03), (0.3, 1.18), (-0.05, 0.0), TIMBER_DARK)
    for x in (-0.18, 0.18):
        m.ball((x, 0.75, 0.04), 0.2, TIMBER, squash=(0.65, 1.5, 0.12), detail=8, smooth=False)
        m.ball((x, 0.75, 0.06), 0.16, ROPE, squash=(0.6, 1.4, 0.1), detail=8, smooth=False)
    m.ring((0.0, 0.35, 0.05), 0.12, 0.025, ROPE, sides=8, tube_sides=3)
    return [m.finish()]


def farm_stand() -> list:
    """A honey and apple stand under a red awning, "Honey" and "Apples" on its boards."""
    m = Model("FarmStand", seed=78)
    for px in (-0.85, 0.85):
        for pz in (-0.35, 0.35):
            m.span((px - 0.04, px + 0.04), (0.0, 1.75 if pz < 0 else 1.55), (pz - 0.04, pz + 0.04), TIMBER_DARK)
    m.span((-0.9, 0.9), (0.75, 0.8), (-0.4, 0.4), TIMBER)
    m.span((-0.9, 0.9), (0.1, 0.75), (0.36, 0.4), TIMBER_GREY)
    m.quad_slab([(-1.0, 1.78, -0.45), (1.0, 1.78, -0.45), (1.0, 1.52, 0.55), (-1.0, 1.52, 0.55)], 0.04, BARN)
    for k in range(8):
        x = -1.0 + k * 0.25
        m.span((x, x + 0.125), (1.4, 1.52), (0.53, 0.56), WHITE if k % 2 else BARN)
    for k in range(6):
        m.cylinder((-0.75 + k * 0.12, 0.8, -0.15), 0.05, 0.12, "e0a020", sides=6)
        m.cylinder((-0.75 + k * 0.12, 0.92, -0.15), 0.052, 0.025, WHITE, sides=6)
    m.span((0.1, 0.8), (0.8, 0.95), (-0.3, 0.2), TIMBER_DARK)
    for k in range(10):
        m.ball((0.18 + (k % 5) * 0.14, 0.98, -0.2 + (k // 5) * 0.2), 0.065, BARN if k % 3 else "d8b030", detail=5, smooth=False)
    m.span((-0.85, -0.05), (0.3, 0.6), (0.4, 0.42), PAPER)
    m.words("Honey", (-0.45, 0.45, 0.42), 0.17, BARN, 0.005, max_width=0.7)
    m.span((0.05, 0.85), (0.3, 0.6), (0.4, 0.42), PAPER)
    m.words("Apples", (0.45, 0.45, 0.42), 0.17, BARN, 0.005, max_width=0.7)
    return [m.finish()]


def hay_bale() -> list:
    m = Model("HayBale", seed=79)
    m.box((0.0, 0.25, 0.0), (1.0, 0.5, 0.6), OAT, bevel=0.06)
    for x in (-0.25, 0.25):
        m.span((x - 0.015, x + 0.015), (0.0, 0.51), (-0.31, 0.31), "a8873a")
    for k in range(8):
        m.rod((m.rng.uniform(-0.45, 0.45), 0.5, m.rng.uniform(-0.25, 0.25)),
              (m.rng.uniform(-0.5, 0.5), 0.58, m.rng.uniform(-0.3, 0.3)), 0.01, "e0cc88", sides=3)
    return [m.finish()]


def mile_stone() -> list:
    m = Model("MileStone", seed=80)
    m.plate([(-0.2, 0.0), (0.2, 0.0), (0.2, 0.6), (0.0, 0.8), (-0.2, 0.6)], -0.15, 0.15, SLATE)
    m.words("Starfall Summit", (0.0, 0.5, 0.15), 0.12, WHITE, 0.006, max_width=0.34)
    m.span((-0.05, 0.05), (0.18, 0.32), (0.15, 0.156), WHITE)
    return [m.finish()]


def bunting_line() -> list:
    """Festival flags on a sagging line 4.4 m long along x (between two lantern posts), magenta, oat, fog."""
    m = Model("BuntingLine", seed=81)
    cols = [RHODO, OAT, WHITE, RHODO_LIGHT]
    n = 14
    for k in range(n + 1):
        t = k / n
        x = -2.2 + 4.4 * t
        y = 2.3 - 0.35 * math.sin(math.pi * t)
        if k < n:
            t2 = (k + 1) / n
            m.rod((x, y, 0.0), (-2.2 + 4.4 * t2, 2.3 - 0.35 * math.sin(math.pi * t2), 0.0), 0.008, ROPE, sides=3)
            xm = x + 4.4 / n / 2
            ym = 2.3 - 0.35 * math.sin(math.pi * (t + 0.5 / n))
            m.plate([(xm - 0.1, ym), (xm + 0.1, ym), (xm, ym - 0.26)], -0.005, 0.005, cols[k % 4])
    return [m.finish()]


def festival_banner() -> list:
    """The Bloom Days banner across the main path: two poles 3.8 m apart, a magenta cloth with cream letters."""
    m = Model("FestivalBanner", seed=82)
    for px in (-1.9, 1.9):
        m.cylinder((px, 0.0, 0.0), 0.07, 2.9, TIMBER, sides=6)
        m.ball((px, 2.95, 0.0), 0.09, OAT, detail=6)
    m.span((-1.8, 1.8), (2.15, 2.7), (-0.02, 0.02), RHODO)
    m.span((-1.8, 1.8), (2.12, 2.16), (-0.025, 0.025), RHODO_LIGHT)
    m.span((-1.8, 1.8), (2.69, 2.73), (-0.025, 0.025), RHODO_LIGHT)
    m.words("Bloom Days!", (0.0, 2.43, 0.02), 0.32, PAPER, 0.006, max_width=3.2)
    m.turned(180.0, (0.0, 0.0, 0.0), lambda: m.words("Bloom Days!", (0.0, 2.43, 0.02), 0.32, PAPER, 0.006, max_width=3.2))
    for x in (-1.2, 0.0, 1.2):
        m.plate([(x - 0.08, 2.15), (x + 0.08, 2.15), (x, 2.0)], -0.01, 0.01, RHODO)
    return [m.finish()]


def flag_pole() -> list:
    """The Ranger Post's flag: a 4 m pole, a spruce-green cloth with a white star."""
    m = Model("FlagPole", seed=83)
    m.span((-0.15, 0.15), (0.0, 0.15), (-0.15, 0.15), SLATE)
    m.cylinder((0.0, 0.15, 0.0), 0.045, 3.9, "c9cdd2", top=0.03, sides=6)
    m.ball((0.0, 4.08, 0.0), 0.07, BRASS, detail=6)
    m.span((0.04, 1.14), (3.2, 3.9), (-0.012, 0.012), SPRUCE)
    star(m, (0.55, 3.55), 0.2, 0.012, 0.02, WHITE)
    m.turned(180.0, (0.55, 0.0, 0.0), lambda: star(m, (0.55, 3.55), 0.2, 0.012, 0.02, WHITE))
    return [m.finish()]


def trail_sign() -> list:
    """The trailhead's signboard: "Trail up." with an arrow, "Stay on the path." under it."""
    m = Model("TrailSign", seed=84)
    m.span((-0.05, 0.05), (0.0, 1.7), (-0.05, 0.05), TIMBER_DARK)
    def boards() -> None:
        m.sign("Trail up.", (0.0, 1.45, 0.05), 1.1, 0.32, SPRUCE, PAPER, edge=TIMBER_DARK, depth=0.04)
        m.sign("Stay on the path.", (0.0, 1.05, 0.05), 1.1, 0.26, PAPER, SPRUCE, edge=TIMBER_DARK, depth=0.04)
    m.tilted(20.0, (0.0, 0.9, 0.05), boards)
    m.span((-0.045, 0.045), (0.55, 0.7), (0.05, 0.056), WHITE)
    return [m.finish()]


def fire_ring() -> list:
    m = Model("FireRing", seed=85)
    for k in range(10):
        a = k * 2 * math.pi / 10
        m.ball((math.cos(a) * 0.5, 0.0, math.sin(a) * 0.5), 0.14, [SLATE, SLATE_DARK][k % 2], squash=(1.2, 0.8, 1.0),
               detail=5, smooth=False, floor=0.0)
    m.cylinder((0.0, 0.0, 0.0), 0.38, 0.02, "2a2522", sides=8)
    for k in range(3):
        a = k * 2.1
        m.rod((math.cos(a) * 0.3, 0.05, math.sin(a) * 0.3), (-math.cos(a) * 0.2, 0.12, -math.sin(a) * 0.2), 0.04, TIMBER_DARK, sides=4)
    for k in range(3):
        a = k * 2 * math.pi / 3
        m.rod((math.cos(a) * 0.35, 0.0, math.sin(a) * 0.35), (0.0, 0.75, 0.0), 0.015, IRON, sides=3)
    m.rod((0.0, 0.75, 0.0), (0.0, 0.5, 0.0), 0.006, IRON, sides=3)
    m.ball((0.0, 0.4, 0.0), 0.13, IRON, squash=(1.0, 0.8, 1.0), detail=6)
    m.rod((0.1, 0.45, 0.0), (0.2, 0.5, 0.0), 0.015, IRON, sides=3)
    return [m.finish()]


# ================================================================ hats for the townspeople
def beanie() -> list:
    """Stargazer Lumi's knit beanie with a pompom (lavender); its rim sits a little under the head's top."""
    m = Model("Beanie", seed=86)
    m.dome((0.0, -0.1, 0.0), 0.15, "d0c8ff", rings=4, sides=10, squash=1.1)
    m.cylinder((0.0, -0.13, 0.0), 0.155, 0.06, "b8adf0", sides=10)
    m.ball((0.0, 0.08, 0.0), 0.06, STAR, detail=6)
    return [m.finish()]


def felt_hat() -> list:
    """Old Orbit's wide green felt hat."""
    m = Model("FeltHat", seed=87)
    m.cylinder((0.0, -0.08, 0.0), 0.3, 0.025, "5a6b4a", sides=14)
    m.cylinder((0.0, -0.06, 0.0), 0.15, 0.16, "5a6b4a", top=0.13, sides=12)
    m.cylinder((0.0, -0.055, 0.0), 0.152, 0.04, BARN, sides=12)
    return [m.finish()]


def climb_helmet() -> list:
    """Vega's aqua climbing helmet."""
    m = Model("ClimbHelmet", seed=88)
    m.dome((0.0, -0.1, 0.0), 0.16, "9bf6ff", rings=4, sides=10, squash=0.9)
    m.cylinder((0.0, -0.11, 0.0), 0.165, 0.03, "4a7f88", sides=10)
    m.span((-0.04, 0.04), (0.0, 0.03), (-0.02, 0.1), "4a7f88")
    return [m.finish()]


def bobble_hat() -> list:
    """Juno's bobble hat (spruce green, an orange bobble)."""
    m = Model("BobbleHat", seed=89)
    m.dome((0.0, -0.1, 0.0), 0.15, SPRUCE, rings=4, sides=10, squash=1.2)
    for k in range(3):
        m.cylinder((0.0, -0.13 + k * 0.03, 0.0), 0.156, 0.012, "ffb86b" if k % 2 == 0 else SPRUCE, sides=10, smooth=False)
    m.ball((0.0, 0.1, 0.0), 0.065, "ffb86b", detail=6)
    return [m.finish()]


def hood() -> list:
    """Astra's lilac windbreaker hood, up."""
    m = Model("Hood", seed=90)
    m.dome((0.0, -0.18, -0.02), 0.18, "e0c3fc", rings=4, sides=10, squash=1.2)
    m.ring((0.0, -0.12, 0.1), 0.14, 0.025, "c9a8ee", sides=10, tube_sides=4, axis="south")
    star(m, (0.12, -0.02), 0.04, 0.12, 0.13, STAR)
    return [m.finish()]


# ================================================================ more of Starfall Summit's own
def cairn() -> list:
    """A hikers' cairn: flat slate stones stacked to about 0.9 m, a little off-true, lichen on the lower ones."""
    m = Model("Cairn", seed=73)
    y = 0.0
    r = 0.36
    for k in range(7):
        h = m.rng.uniform(0.09, 0.15)
        ox, oz = m.rng.uniform(-0.04, 0.04), m.rng.uniform(-0.04, 0.04)
        m.cylinder((ox, y, oz), r, h, [SLATE, SLATE_DARK, SLATE_LIGHT, "8c95a1"][k % 4], top=r * 0.88, sides=7, smooth=False)
        if k < 3:
            m.ball((ox + r * 0.6, y + h * 0.6, oz + r * 0.5), 0.07, LICHEN, squash=(1.3, 0.3, 1.0), detail=4, smooth=False)
        y += h * 0.95
        r *= 0.83
    m.cylinder((0.0, y, 0.0), r * 0.9, 0.16, SLATE_LIGHT, top=0.02, sides=6, smooth=False)
    return [m.finish()]


def bee_hives() -> list:
    """Three painted hives on a plank by the honey stall, a skep on top of the last, bees about."""
    m = Model("BeeHives", seed=86)
    m.span((-1.0, 1.0), (0.2, 0.26), (-0.28, 0.28), TIMBER)
    for px in (-0.8, 0.8):
        m.span((px - 0.08, px + 0.08), (0.0, 0.2), (-0.22, 0.22), SLATE_DARK)
    for k, (x, body, boxes) in enumerate(((-0.66, "8fb8d8", 3), (0.0, "f0cf6a", 2), (0.66, "d888b0", 3))):
        for j in range(boxes):
            m.span((x - 0.24, x + 0.24), (0.26 + j * 0.22, 0.46 + j * 0.22), (-0.22, 0.22), body)
            m.span((x - 0.25, x + 0.25), (0.46 + j * 0.22, 0.48 + j * 0.22), (-0.23, 0.23), WHITE)
        top = 0.26 + boxes * 0.22
        m.span((x - 0.28, x + 0.28), (top, top + 0.06), (-0.26, 0.26), "e8e4da")
        m.span((x - 0.1, x + 0.1), (0.28, 0.32), (0.22, 0.235), HALL)
    for j in range(4):
        m.cylinder((0.0, 0.76 + j * 0.08, 0.0), 0.2 - j * 0.04, 0.085, OAT if j % 2 else "dcc684", top=0.18 - j * 0.045, sides=8)
    for k in range(7):
        m.ball((m.rng.uniform(-1.0, 1.0), m.rng.uniform(0.6, 1.4), m.rng.uniform(0.3, 0.6)), 0.03, "f2c230" if k % 2 else HALL, detail=4, smooth=False)
    return [m.finish()]


def star_picnic() -> list:
    """A quilt spread for star watching: a chart of the sky held down by a lantern, a flask, mugs and a cushion."""
    m = Model("StarPicnic", seed=87)
    cols = [INDIGO, "3a4590", "d8e0f4", "8a6fd0"]
    for i in range(6):
        for j in range(5):
            m.span((-1.05 + i * 0.35, -0.7 + i * 0.35), (0.0, 0.05), (-0.88 + j * 0.35, -0.53 + j * 0.35), cols[(i * 2 + j) % 4])
    for (x, z) in ((-0.88, -0.7), (0.53, -0.35), (-0.18, 0.35), (0.88, 0.7), (-0.53, 0.7)):
        flat_star(m, (x, 0.05, z), 0.12, 0.008, STAR)
    m.turned(14.0, (0.3, 0.0, 0.1), lambda: m.span((0.0, 0.62), (0.05, 0.065), (-0.12, 0.32), PAPER))
    for (x, z) in ((0.12, 0.0), (0.28, 0.16), (0.45, 0.05), (0.52, 0.22)):
        flat_star(m, (x, 0.066, z), 0.045, 0.004, INDIGO)
    m.cylinder((-0.4, 0.05, -0.35), 0.07, 0.3, BARN, sides=8)
    m.cylinder((-0.4, 0.35, -0.35), 0.05, 0.07, SLATE_LIGHT, sides=8)
    for (x, z) in ((-0.62, -0.1), (-0.2, -0.12)):
        m.cylinder((x, 0.05, z), 0.055, 0.1, SKY if x < -0.5 else WHITE, sides=8)
    m.box((-0.7, 0.12, 0.45), (0.46, 0.15, 0.42), RHODO, bevel=0.05)
    lantern(m, (0.72, 0.43, -0.5), 1.0)
    m.arch(0.72, 0.36, 0.1, 0.125, -0.51, -0.49, IRON, sides=6)
    return [m.finish()]


def hiker_packs() -> list:
    """Two hikers' packs leaning on a boulder with their rolled mats, a water bottle and a pair of boots drying."""
    m = Model("HikerPacks", seed=88)
    m.ball((0.0, 0.0, -0.2), 0.55, SLATE, squash=(1.3, 0.75, 0.7), detail=7, smooth=False, lumpy=0.1, floor=0.0)
    for x, body, flap, roll in ((-0.4, "e07a30", "b85a20", "4f8fc0"), (0.32, "3f8f7a", "2f6b5c", "e0b040")):
        def pack() -> None:
            m.box((x, 0.36, 0.2), (0.4, 0.6, 0.26), body, bevel=0.07)
            m.box((x, 0.62, 0.22), (0.42, 0.14, 0.3), flap, bevel=0.04)
            m.box((x, 0.26, 0.36), (0.26, 0.24, 0.1), flap, bevel=0.03)
            m.cylinder((x - 0.27, 0.76, 0.18), 0.09, 0.54, roll, sides=8, axis="east")
            for sx in (-0.12, 0.12):
                m.span((x + sx - 0.015, x + sx + 0.015), (0.5, 0.72), (0.37, 0.385), PAPER)
        m.tilted(-9.0, (x, 0.0, 0.2), pack)
    m.cylinder((0.72, 0.0, 0.22), 0.06, 0.26, SKY, sides=8)
    m.cylinder((0.72, 0.26, 0.22), 0.04, 0.05, WHITE, sides=8)
    for bx in (-0.92, -0.74):
        m.box((bx, 0.05, 0.3), (0.12, 0.1, 0.3), "7a4a2c", bevel=0.03)
        m.box((bx, 0.17, 0.22), (0.12, 0.18, 0.14), "94603a", bevel=0.03)
    return [m.finish()]


def bloom_tub() -> list:
    """A half barrel planted for Bloom Days: a small rhododendron."""
    m = Model("BloomTub", seed=89)
    m.cylinder((0.0, 0.0, 0.0), 0.3, 0.42, TIMBER, top=0.38, sides=10)
    for y, r in ((0.08, 0.325), (0.3, 0.365)):
        m.cylinder((0.0, y, 0.0), r, 0.04, IRON, top=r + 0.008, sides=10)
    return [m.finish()] + leaves.tub_flowers()


def kite_post() -> list:
    """A star kite flying low from a fence post, its tail of ribbons streaming east: the bald is always windy."""
    m = Model("KitePost", seed=94)
    m.cylinder((0.0, 0.0, 0.0), 0.07, 1.0, TIMBER_DARK, sides=5)
    m.ball((0.0, 0.8, 0.0), 0.11, PAPER, detail=6)
    m.rod((0.0, 0.85, 0.0), (1.5, 2.6, 0.0), 0.01, PAPER, sides=3)
    def kite() -> None:
        m.plate([(1.5, 3.2), (1.98, 2.65), (1.5, 1.85), (1.02, 2.65)], -0.012, 0.012, "4a6fe0")
        m.plate([(1.5, 3.2), (1.98, 2.65), (1.5, 2.65)], 0.012, 0.02, "e0559a")
        m.plate([(1.5, 2.65), (1.5, 1.85), (1.02, 2.65)], 0.012, 0.02, "f2c94a")
        star(m, (1.5, 2.65), 0.2, 0.02, 0.032, WHITE)
        pts = [(1.5, 1.85), (1.75, 1.66), (2.0, 1.72), (2.26, 1.52), (2.55, 1.6)]
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            m.rod((a[0], a[1], 0.0), (b[0], b[1], 0.0), 0.01, PAPER, sides=3)
            m.plate([(b[0] - 0.1, b[1] + 0.07), (b[0] + 0.1, b[1] - 0.07), (b[0] + 0.1, b[1] + 0.07), (b[0] - 0.1, b[1] - 0.07)][:3],
                    -0.01, 0.01, ("e0559a", "f2c94a", "4a6fe0", "8fd0a0")[k])
    m.tilted(40.0, (1.5, 2.6, 0.0), kite)
    return [m.finish()]


def stone_lantern() -> list:
    """A low slate lantern on a cairn's foot: an amber light behind four slots (Glow, warm), a slab cap with a
    little star on top. Lower than the lantern posts, so the town has fewer tall lamps."""
    m = Model("StoneLantern", seed=74)
    m.cylinder((0.0, 0.0, 0.0), 0.3, 0.14, SLATE_DARK, top=0.27, sides=7, smooth=False)
    m.cylinder((0.0, 0.14, 0.0), 0.2, 0.42, SLATE, top=0.17, sides=7, smooth=False)
    m.span((-0.2, 0.2), (0.56, 0.64), (-0.2, 0.2), SLATE_LIGHT)
    m.span((-0.15, 0.15), (0.64, 0.92), (-0.15, 0.15), SLATE_DARK)
    m.span((-0.115, 0.115), (0.68, 0.88), (-0.155, 0.155), AMBER, GLOW)
    m.span((-0.155, 0.155), (0.68, 0.88), (-0.115, 0.115), AMBER, GLOW)
    m.span((-0.24, 0.24), (0.92, 0.99), (-0.24, 0.24), SLATE_LIGHT)
    m.cylinder((0.0, 0.99, 0.0), 0.12, 0.1, SLATE, top=0.03, sides=6, smooth=False)
    star(m, (0.0, 1.16), 0.07, -0.008, 0.008, STAR)
    return [m.finish()]


def log_bench() -> list:
    """Starfall Summit's own bench: a split half log, flat side up, on two stumps; a carved star on its front."""
    m = Model("LogBench", seed=75)
    for x in (-0.55, 0.55):
        m.cylinder((x, 0.0, 0.0), 0.15, 0.32, TIMBER_DARK, sides=7)
        m.cylinder((x, 0.32, 0.0), 0.13, 0.01, CHINK, sides=7, smooth=False)
    m.cylinder((-0.85, 0.42, 0.0), 0.2, 1.7, TIMBER, sides=8, axis="east")
    m.span((-0.85, 0.85), (0.42, 0.47), (-0.17, 0.17), "a8876a")
    for ex in (-0.86, 0.845):
        m.cylinder((ex, 0.42, 0.0), 0.17, 0.015, CHINK, sides=8, axis="east", smooth=False)
    star(m, (0.0, 0.38), 0.06, 0.19, 0.2, TIMBER_DARK)
    return [m.finish()]


# The firs, rhododendrons and azaleas are scripts/story/blender/build_trees.py's.
BUILDERS = {
    "rail-fence": rail_fence, "trail-blaze-post": trail_blaze_post, "log-step": log_step, "lantern-post": lantern_post,
    "rock-outcrop": rock_outcrop, 
    "spring-trough": spring_trough, "telescope": telescope, "sundial": sundial, "armillary": armillary,
    "star-stone": star_stone, "rocking-chair": rocking_chair, "quilt-rail": quilt_rail, "rescue-sled": rescue_sled,
    "bell-post": bell_post, "notice-board": square_board, "map-board": map_board, "trail-register": trail_register,
    "mailbox": mailbox, "stick-barrel": stick_barrel, "firewood-stack": firewood_stack, "sapling-crate": sapling_crate,
    "snowshoe-rack": snowshoe_rack, "farm-stand": farm_stand, "hay-bale": hay_bale, "mile-stone": mile_stone,
    "bunting-line": bunting_line, "festival-banner": festival_banner, "flag-pole": flag_pole, "trail-sign": trail_sign,
    "fire-ring": fire_ring,
    "bee-hives": bee_hives,
    "star-picnic": star_picnic, "hiker-packs": hiker_packs, "bloom-tub": bloom_tub, "kite-post": kite_post,
    "cairn": cairn,
    "stone-lantern": stone_lantern, "log-bench": log_bench,
    "beanie": beanie, "felt-hat": felt_hat, "climb-helmet": climb_helmet, "bobble-hat": bobble_hat, "hood": hood,
}
# Triangle budgets, (least, most) for each model; "*" is every model not named.
BUDGET = {"*": (30, 900), "firewood-stack": (300, 1400), "star-picnic": (300, 1200),
          "farm-stand": (300, 1300), "notice-board": (150, 1600), "map-board": (150, 1000), "festival-banner": (100, 1500),
          "armillary": (200, 1300), "trail-sign": (100, 1500), "bunting-line": (100, 600)}


# Worn or hung on something else (a head, a wall, the porch rail, two lantern posts), so they do not stand on the
# ground; the log steps are half sunk in the trail.
HUNG = ("beanie", "felt-hat", "climb-helmet", "bobble-hat", "hood", "quilt-rail", "snowshoe-rack", "bunting-line")
SUNK = ("log-step",)


def check(name: str, obs: list) -> list:
    lo, hi = bounds(obs)
    if name in HUNG:
        return []
    if lo[1] < -0.02 and name not in SUNK:
        return ["%s reaches below the ground (%.2f)" % (name, lo[1])]
    if lo[1] > 0.06:
        return ["%s floats (its lowest point is %.2f up)" % (name, lo[1])]
    return []


run(BUILDERS, "SUMMIT", BUDGET, check)
