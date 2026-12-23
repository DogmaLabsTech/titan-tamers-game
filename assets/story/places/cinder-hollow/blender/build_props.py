"""Builds Cinder Hollow's props in headless Blender, one GLB each.

Run from the repo root, Blender 4.2 or newer (made with 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/story/places/cinder-hollow/blender/build_props.py -- \
      --out assets/story/places/cinder-hollow/props --blend-dir <scratch folder>
(HOLLOW_ONLY=name1,name2 builds only those.)

Each prop stands on the ground with its origin at the middle of its footprint, its front facing
south (+z in Godot). One mesh, the vertex-coloured "Palette" material, plus "Glow" for lamp globes,
bulbs and flames. The triangle budgets are in budgets.json; the build fails when a prop goes over.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hollow_kit import *  # noqa: E402,F401,F403
import hollow_kit as K  # noqa: E402


def double_lamp(name):
    """Iron lamp post, 3.4 m, two globe lamps on a scrolled cross arm, a banner arm with a maple pennant."""
    p = K.KPiece(name)
    p.gcyl(0.22, 0.18, 0.35, (0, 0, 0), K.IRON, sides=8)
    p.gcyl(0.13, 0.13, 0.12, (0, 0.35, 0), K.IRON_LIGHT, sides=8)
    p.gcyl(0.07, 0.055, 2.75, (0, 0.47, 0), K.IRON, sides=8)
    p.gcyl(0.09, 0.09, 0.08, (0, 1.6, 0), K.IRON_LIGHT, sides=8)
    p.gbox((1.0, 0.06, 0.06), (0, 3.0, 0), K.IRON)
    # the two globes stand within LampPools.LAMP_SIZE (1.3 m) together, so the post gets its pool of light; their
    # glass is ember amber and a halo of firelight stands round each (a bare "Glow" globe is a white dot)
    for s in (-1, 1):
        p.gbeam((0.0, 2.75, 0), (s * 0.42, 3.0, 0), 0.04, K.IRON)
        p.gcyl(0.06, 0.08, 0.1, (s * 0.47, 3.0, 0), K.IRON, sides=8)
        p.gball(0.15, (s * 0.47, 3.23, 0), K.AMBER, detail=1, glow="ember")
        p.gcyl(0.03, 0.09, 0.08, (s * 0.47, 3.36, 0), K.IRON, sides=8)
        p.halo((s * 0.47, 3.25, 0.1), 0.75, K.LAMP, sides=10)
    p.gball(0.06, (0, 3.42, 0), K.BRASS, detail=1)
    # banner arm and a pennant (maple and cream)
    p.gbox((0.04, 0.04, 0.7), (0, 2.45, 0.35), K.IRON)
    p.gprism([(-0.02, 2.4), (0.02, 2.4), (0.02, 1.7), (-0.02, 1.8)], 0.55, 0.65, K.MAPLE)
    p.gbox((0.05, 0.12, 0.5), (0, 2.25, 0.42), K.CREAM)
    return p.finish()


def station_clock(name):
    """A two-faced clock on an iron post, 3 m."""
    p = K.KPiece(name)
    p.gcyl(0.16, 0.12, 0.3, (0, 0, 0), K.IRON, sides=8)
    p.gcyl(0.05, 0.05, 2.3, (0, 0.3, 0), K.IRON, sides=8)
    p.gcyl(0.36, 0.36, 0.2, (0, 2.75, -0.1), K.IRON, sides=16, axis="south")
    for z in (0.105, -0.105):
        p.gcyl(0.3, 0.3, 0.01, (0, 2.75, z if z > 0 else z - 0.01), K.CREAM, sides=16, axis="south")
    for z in (0.12, -0.12):
        p.gbox((0.03, 0.22, 0.01), (0.0, 2.84, z), K.IRON)
        p.gbox((0.16, 0.03, 0.01), (0.07, 2.75, z), K.IRON)
    p.gball(0.06, (0, 3.15, 0), K.BRASS)
    return p.finish()


def luggage_cart(name):
    """A flat wooden luggage cart with two big iron wheels, a trunk and two cases."""
    p = K.KPiece(name)
    p.gbox((1.5, 0.08, 0.7), (0, 0.45, 0), K.WOOD)
    for s in (-1, 1):
        p.gcyl(0.32, 0.32, 0.06, (0.35, 0.32, s * 0.38 - (0.06 if s > 0 else 0)), K.IRON, sides=12, axis="south")
        p.gbox((0.06, 0.4, 0.06), (-0.65, 0.25, s * 0.3), K.IRON)
    p.gbeam((-0.75, 0.5, 0), (-1.2, 0.95, 0), 0.05, K.IRON)
    p.gbox((0.7, 0.42, 0.5), (-0.2, 0.7, 0), K.TEAL_DARK, bevel=0.03)
    p.gbox((0.72, 0.04, 0.52), (-0.2, 0.8, 0), K.BRASS)
    p.gbox((0.45, 0.32, 0.3), (0.45, 0.65, 0.12), K.MAPLE, bevel=0.03)
    p.gbox((0.35, 0.22, 0.25), (0.42, 0.92, 0.08), K.WOOD_LIGHT, bevel=0.02)
    return p.finish()


def mailbox(name):
    """A round-topped iron-blue mailbox on legs."""
    p = K.KPiece(name)
    for x in (-0.18, 0.18):
        p.gbox((0.06, 0.3, 0.06), (x, 0.15, 0), K.IRON)
    p.gbox((0.5, 0.75, 0.42), (0, 0.67, 0), K.TEAL_DARK, bevel=0.02)
    p.gcyl(0.21, 0.21, 0.5, (-0.25, 1.05, 0), K.TEAL_DARK, sides=10, axis="x")
    p.gbox((0.3, 0.04, 0.02), (0, 0.9, 0.22), K.IRON)
    p.gbox((0.18, 0.1, 0.01), (0, 0.6, 0.215), K.CREAM)
    return p.finish()


def market_stall(name, stripe=K.MAPLE):
    """A market stall 2.6 x 1.4 m: striped awning (`stripe` and cream: maple, orange or teal per stall),
    a counter of crates with produce, a little gold price board."""
    p = K.KPiece(name)
    for x in (-1.25, 1.25):
        for z in (-0.65, 0.65):
            p.gbox((0.08, 2.3, 0.08), (x, 1.15, z), K.WOOD_DARK)
    p.gbox((2.5, 0.08, 1.2), (0, 0.85, 0.1), K.WOOD)
    p.gbox((2.5, 0.8, 0.06), (0, 0.42, 0.68), K.WOOD_LIGHT)
    for i in range(6):
        x = -1.15 + i * 0.46
        p.gbox((0.46, 0.05, 1.7), (x + 0.23, 2.45 - 0.0, 0.05), stripe if i % 2 == 0 else K.CREAM,
               tilt=K.Matrix.Rotation(math.radians(-14), 4, "X"))
        # scalloped valance
        p.gbox((0.46, 0.18, 0.03), (x + 0.23, 2.12, 0.88), stripe if i % 2 == 0 else K.CREAM)
    rng = random.Random(7)
    for i in range(3):
        x = -0.85 + i * 0.85
        p.gbox((0.7, 0.22, 0.5), (x, 0.99, 0.25), K.WOOD_LIGHT)
        col = [K.APPLE, K.PUMPKIN, K.GOLD][i]
        for k in range(5):
            p.gball(0.1, (x - 0.22 + k * 0.11, 1.16, 0.2 + rng.uniform(-0.1, 0.1)), col, detail=1, squash=0.9)
    p.gbox((0.5, 0.3, 0.03), (0, 1.9, 0.75), K.IRON)
    p.gbox((0.42, 0.06, 0.035), (0, 1.9, 0.75), K.GOLD)
    # a lantern on each front post: its light on the fruit, the counter and the ground before it
    for x in (-1.1, 1.1):
        p.gbox((0.14, 0.2, 0.14), (x, 1.9, 0.95), K.AMBER)
        p.gcyl(0.12, 0.02, 0.1, (x, 2.0, 0.95), K.IRON, sides=4)
        p.halo((x, 1.9, 1.06), 0.6, K.FIRE_HOT, sides=8)
    p.gfan((0, 1.3, 0.62), (1.3, 0, 0), (0, 0.25, -0.5), K.LAMP_DEEP, sides=10)
    p.pool(0, 1.5, 1.7, 1.0, K.mix(K.DARK, K.LAMP_DEEP, 0.9))
    return p.finish()


def apple_crates(name):
    p = K.KPiece(name)
    rng = random.Random(3)
    for i, (x, y, z) in enumerate(((-0.3, 0.17, 0), (0.3, 0.17, 0), (0.0, 0.51, -0.05))):
        p.gbox((0.55, 0.34, 0.42), (x, y, z), K.WOOD_LIGHT)
        p.gbox((0.57, 0.05, 0.44), (x, y - 0.05, z), K.WOOD)
        for k in range(3):
            p.gball(0.09, (x - 0.1 + k * 0.1, y + 0.2, z + rng.uniform(-0.08, 0.08)),
                    K.APPLE if (i + k) % 3 else K.GOLD, detail=0)
    return p.finish()


def pumpkin_pile(name):
    p = K.KPiece(name)
    rng = random.Random(5)
    spots = [(-0.35, 0.0, 0.28), (0.3, 0.05, 0.3), (0.0, -0.25, 0.24), (-0.05, 0.3, 0.2), (0.05, 0.02, 0.18)]
    for i, (x, z, r) in enumerate(spots):
        y = r * 0.8 + (0.38 if i == 4 else 0.0)
        p.gball(r, (x, y, z), K.PUMPKIN if i % 2 == 0 else K.OAK, detail=1, squash=0.75, wobble=0.04, seed=i)
        p.gcyl(0.03, 0.02, 0.1, (x, y + r * 0.7, z), K.LEAF_GREEN, sides=5)
    p.gbox((0.5, 0.25, 0.35), (0.55, 0.12, -0.3), K.HAY, bevel=0.03)
    return p.finish()


def cider_barrel(name):
    p = K.KPiece(name)
    p.gcyl(0.32, 0.36, 0.45, (0, 0, 0), K.WOOD, sides=10)
    p.gcyl(0.36, 0.32, 0.45, (0, 0.45, 0), K.WOOD, sides=10)
    for y in (0.15, 0.75):
        p.gcyl(0.37, 0.37, 0.04, (0, y, 0), K.IRON, sides=10)
    p.gcyl(0.04, 0.04, 0.15, (0, 0.3, 0.32), K.BRASS, sides=6, axis="south")
    p.gbox((0.5, 0.06, 0.4), (0.0, 0.93, 0.0), K.WOOD_LIGHT)
    for x in (-0.12, 0.08):
        p.gcyl(0.05, 0.06, 0.14, (x, 0.96, 0.05), K.GOLD, sides=8)
    return p.finish()


def hand_cart(name):
    p = K.KPiece(name)
    p.gbox((1.1, 0.35, 0.7), (0, 0.6, 0), K.WOOD, bevel=0.02)
    p.gbox((1.0, 0.05, 0.6), (0, 0.75, 0), K.WOOD_DARK)
    for s in (-1, 1):
        p.gcyl(0.35, 0.35, 0.05, (0.0, 0.35, s * 0.4 - (0.05 if s > 0 else 0)), K.WOOD_DARK, sides=12, axis="south")
        p.gbeam((0.55, 0.65, s * 0.25), (1.2, 0.85, s * 0.25), 0.05, K.WOOD_DARK)
    p.gbox((0.08, 0.45, 0.08), (-0.45, 0.22, 0), K.WOOD_DARK)
    for k in range(6):
        p.gball(0.13, (-0.3 + (k % 3) * 0.25, 0.86, -0.12 + (k // 3) * 0.24), K.PUMPKIN, detail=1, squash=0.8)
    return p.finish()


def a_board(name):
    """A blank folding chalk board (the ones with words are in build_signs.py)."""
    p = K.KPiece(name)
    t = K.Matrix.Rotation(math.radians(12), 4, "X")
    t2 = K.Matrix.Rotation(math.radians(-12), 4, "X")
    p.gbox((0.6, 0.9, 0.04), (0, 0.45, 0.1), K.WOOD, tilt=t)
    p.gbox((0.5, 0.75, 0.01), (0, 0.47, 0.125), K.COAL, tilt=t)
    p.gbox((0.6, 0.9, 0.04), (0, 0.45, -0.1), K.WOOD, tilt=t2)
    return p.finish()


def planter(name):
    """A limestone planter of mums (gold, rust and plum)."""
    p = K.KPiece(name)
    p.gbox((0.9, 0.12, 0.9), (0, 0.06, 0), K.STONE_DARK, bevel=0.02)
    p.gcyl(0.4, 0.46, 0.45, (0, 0.12, 0), K.STONE, sides=8)
    p.gcyl(0.48, 0.48, 0.06, (0, 0.55, 0), K.STONE_DARK, sides=8)
    for i in range(7):
        a = i * 2 * math.pi / 7
        r = 0.0 if i == 0 else 0.25
        p.gball(0.16, (r * math.cos(a), 0.68, r * math.sin(a)), K.MUM_COLOURS[i % 3], detail=1, squash=0.7, seed=i,
                wobble=0.1)
    return p.finish()


def bike_rack(name):
    p = K.KPiece(name)
    p.gbox((1.6, 0.05, 0.12), (0, 0.025, 0), K.IRON)
    for i in range(4):
        x = -0.6 + i * 0.4
        p.gbeam((x - 0.12, 0, 0), (x - 0.12, 0.6, 0), 0.04, K.IRON, sides=4)
        p.gbeam((x + 0.12, 0, 0), (x + 0.12, 0.6, 0), 0.04, K.IRON, sides=4)
        p.gbeam((x - 0.12, 0.6, 0), (x + 0.12, 0.6, 0), 0.04, K.IRON, sides=4)
    return p.finish()


def drinking_fountain(name):
    p = K.KPiece(name)
    p.gcyl(0.3, 0.25, 0.15, (0, 0, 0), K.STONE_DARK, sides=8)
    p.gcyl(0.14, 0.12, 0.75, (0, 0.15, 0), K.IRON, sides=8)
    p.gcyl(0.28, 0.22, 0.15, (0, 0.9, 0), K.IRON_LIGHT, sides=10)
    p.gcyl(0.2, 0.2, 0.02, (0, 1.03, 0), K.TEAL, sides=10)
    p.gcyl(0.02, 0.02, 0.12, (0, 1.03, 0.05), K.BRASS, sides=5)
    p.gbox((0.12, 0.25, 0.25), (0, 0.32, 0.3), K.STONE)
    return p.finish()


def bunting(name):
    """A line of pennants across the street, 4.4 m long, hung at 3.2 m (from lamp to lamp)."""
    p = K.KPiece(name)
    cols = [K.MAPLE, K.GOLD, K.CREAM, K.TEAL, K.OAK]
    span = 4.4
    for i in range(12):
        x0 = -span / 2 + i * span / 12
        x1 = x0 + span / 12
        sag = lambda x: 3.2 - 0.25 * (1 - (2 * x / span) ** 2)
        p.gbeam((x0, sag(x0), 0), (x1, sag(x1), 0), 0.015, K.IRON, sides=3)
        if i < 11:
            xm = x1
            p.gprism([(xm - 0.13, sag(xm)), (xm + 0.13, sag(xm)), (xm, sag(xm) - 0.32)], 0.01, 0.005, cols[i % 5])
    return p.finish()


def curved_bench(name):
    """A curved park bench (the Circle's): stone feet, iron frame, wooden slats bowed round the middle."""
    p = K.KPiece(name)
    n = 6
    radius = 4.0
    for i in range(n):
        a0 = math.radians(-14 + 28 * i / n)
        a1 = math.radians(-14 + 28 * (i + 1) / n)
        am = (a0 + a1) / 2
        cx, cz = radius * math.sin(am), radius - radius * math.cos(am)
        w = 2 * radius * math.sin((a1 - a0) / 2) + 0.01
        p.gbox((w, 0.05, 0.45), (cx, 0.45, cz), K.WOOD_LIGHT, turn_deg=-math.degrees(am))
        bx, bz = cx + 0.24 * math.sin(am) * 0 , cz - 0.22
        p.gbox((w, 0.32, 0.04), (cx, 0.72, cz - 0.24), K.WOOD, turn_deg=-math.degrees(am))
    for x in (-0.85, 0.0, 0.85):
        z = radius - math.sqrt(radius ** 2 - x ** 2)
        p.gbox((0.12, 0.42, 0.5), (x, 0.21, z), K.STONE, bevel=0.02)
        p.gbox((0.05, 0.45, 0.05), (x, 0.65, z - 0.24), K.IRON)
    return p.finish()


def ticket_booth(name):
    """A little round-cornered booth with a striped dome roof, a window and a bell."""
    p = K.KPiece(name)
    p.gcyl(0.75, 0.75, 0.25, (0, 0, 0), K.STONE, sides=10)
    p.gcyl(0.7, 0.7, 1.9, (0, 0.25, 0), K.CREAM, sides=10)
    p.gbox((0.8, 0.6, 0.2), (0, 1.35, 0.62), K.GLASS)
    p.gpane((0, 1.35, 0.724), (0.4, 0, 0), (0, 0.3, 0), K.PANE_LOW, K.PANE_TOP)
    p.gpane((0, 1.35, 0.728), (0.4, 0, 0), (0, 0.3, 0), K.LAMP, K.LAMP_DEEP, glow="Beam")
    p.gbox((0.95, 0.06, 0.3), (0, 1.0, 0.75), K.WOOD)
    p.gcyl(0.82, 0.82, 0.12, (0, 2.15, 0), K.MAPLE, sides=10)
    for i in range(10):
        a = i * 2 * math.pi / 10
        col = K.MAPLE if i % 2 else K.CREAM
        p.gbeam((0.8 * math.cos(a), 2.27, 0.8 * math.sin(a)), (0, 2.9, 0), 0.22, col, sides=4)
    p.gball(0.1, (0, 2.95, 0), K.GOLD)
    p.gcyl(0.02, 0.02, 0.3, (0, 3.0, 0), K.GOLD, sides=4)
    return p.finish()


def balloon_cart(name):
    p = K.KPiece(name)
    p.gbox((0.9, 0.6, 0.5), (0, 0.6, 0), K.TEAL, bevel=0.03)
    for s in (-1, 1):
        p.gcyl(0.25, 0.25, 0.04, (s * 0.3, 0.25, 0.27), K.IRON, sides=10, axis="south")
        p.gcyl(0.25, 0.25, 0.04, (s * 0.3, 0.25, -0.31), K.IRON, sides=10, axis="south")
    p.gbox((0.05, 1.3, 0.05), (0.35, 1.55, 0), K.IRON)
    cols = [K.MAPLE, K.GOLD, K.TEAL, K.OAK, K.VIOLET, K.CREAM]
    for i in range(6):
        a = i * 2 * math.pi / 6
        top = (0.35 + 0.35 * math.cos(a), 2.4 + 0.15 * (i % 2), 0.35 * math.sin(a))
        p.gbeam((0.35, 2.0, 0), top, 0.01, K.CREAM, sides=3)
        p.gball(0.17, top, cols[i], detail=1, squash=1.15)
    return p.finish()


def popcorn_cart(name):
    p = K.KPiece(name)
    p.gbox((0.9, 0.55, 0.55), (0, 0.55, 0), K.MAPLE, bevel=0.03)
    p.gbox((0.8, 0.6, 0.5), (0, 1.15, 0), K.GLASS)
    p.gbox((0.76, 0.3, 0.46), (0, 1.0, 0), K.CREAM, glow=True)
    for x in (-0.42, 0.42):
        for z in (-0.25, 0.25):
            p.gbox((0.04, 0.62, 0.04), (x, 1.15, z), K.GOLD)
    p.gbox((1.0, 0.1, 0.65), (0, 1.5, 0), K.MAPLE)
    p.gcyl(0.08, 0.02, 0.25, (0, 1.55, 0), K.GOLD, sides=6)
    for s in (-1, 1):
        p.gcyl(0.28, 0.28, 0.04, (s * 0.3, 0.28, 0.3), K.IRON, sides=10, axis="south")
        p.gcyl(0.28, 0.28, 0.04, (s * 0.3, 0.28, -0.34), K.IRON, sides=10, axis="south")
    return p.finish()


def iron_ring_fence(name):
    """A round iron fence, radius 3.2 m, 0.8 m tall, with a 1.6 m gap to the east: thin posts, two
    flat rails (two-sided bands) and brass knobs on every 4th post."""
    p = K.KPiece(name)
    r = 3.2
    gap = math.radians(15)
    n = 12
    a_from, a_to = gap, 2 * math.pi - gap
    pts = []
    for i in range(n + 1):
        a = a_from + (a_to - a_from) * i / n
        pts.append((r * math.cos(a), -r * math.sin(a)))
    for i, (x, z) in enumerate(pts):
        p.gbox((0.05, 0.85, 0.05), (x, 0.425, z), K.IRON)
        if i % 4 == 0:
            p.gball(0.07, (x, 0.9, z), K.BRASS, detail=0)
    for y in (0.3, 0.75):
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            bm = K.bmesh.new()
            v = [bm.verts.new(K.g(x0, y - 0.03, z0)), bm.verts.new(K.g(x1, y - 0.03, z1)),
                 bm.verts.new(K.g(x1, y + 0.03, z1)), bm.verts.new(K.g(x0, y + 0.03, z0))]
            bm.faces.new(v)
            p.add_two_tone(bm, K.IRON, K.IRON, 0.0, 1.0)
    return p.finish()


def string_lights(name):
    """A line of bulbs, 4.4 m long from 3.6 m to 2.6 m (carousel crown to the booth)."""
    p = K.KPiece(name)
    a, b = (-2.2, 3.6, 0), (2.2, 2.6, 0)
    n = 9
    prev = a
    for i in range(1, n + 1):
        t = i / n
        y = a[1] + (b[1] - a[1]) * t - 0.25 * math.sin(math.pi * t)
        pt = (a[0] + (b[0] - a[0]) * t, y, 0)
        p.gbeam(prev, pt, 0.012, K.IRON, sides=3)
        if i < n:
            p.gcyl(0.05, 0.0, 0.1, (pt[0], pt[1] - 0.12, 0), K.EMBER, sides=4, glow="ember")
        prev = pt
    return p.finish()


def gumball_machine(name):
    p = K.KPiece(name)
    p.gcyl(0.18, 0.15, 0.08, (0, 0, 0), K.IRON, sides=8)
    p.gcyl(0.05, 0.05, 0.7, (0, 0.08, 0), K.MAPLE, sides=8)
    p.gbox((0.3, 0.25, 0.3), (0, 0.9, 0), K.MAPLE, bevel=0.03)
    p.gbox((0.08, 0.08, 0.02), (0, 0.88, 0.16), K.BRASS)
    p.gball(0.22, (0, 1.22, 0), K.CREAM, detail=1)
    rng = random.Random(9)
    for i in range(3):
        a = rng.uniform(0, 2 * math.pi)
        p.gball(0.05, (0.12 * math.cos(a), 1.15 + rng.uniform(-0.05, 0.1), 0.12 * math.sin(a) + 0.08),
                [K.APPLE, K.GOLD, K.TEAL, K.OAK][i % 4], detail=0)
    p.gcyl(0.06, 0.06, 0.06, (0, 1.42, 0), K.MAPLE, sides=8)
    return p.finish()


def fruit_crates(name):
    p = K.KPiece(name)
    rng = random.Random(4)
    cols = [K.APPLE, K.GOLD, hexc("6E8A2E")]
    p.gbox((1.4, 0.4, 0.5), (0, 0.2, 0), K.WOOD)
    p.gbox((1.4, 0.06, 0.5), (0, 0.42, -0.25), K.WOOD_DARK, tilt=K.Matrix.Rotation(math.radians(20), 4, "X"))
    for i in range(3):
        x = -0.45 + i * 0.45
        p.gbox((0.42, 0.18, 0.4), (x, 0.52, -0.05), K.WOOD_LIGHT)
        for k in range(3):
            p.gball(0.08, (x - 0.12 + (k % 3) * 0.12, 0.66, -0.12 + (k // 3) * 0.14 + rng.uniform(-0.02, 0.02)),
                    cols[i], detail=0)
    return p.finish()


def flower_buckets(name):
    p = K.KPiece(name)
    cols = [K.MAPLE, K.GOLD, hexc("D8A0C0"), K.CREAM]
    for i, (x, z) in enumerate(((-0.3, 0.05), (0.0, -0.1), (0.3, 0.05), (0.0, 0.2))):
        p.gcyl(0.13, 0.16, 0.35, (x, 0, z), K.IRON_LIGHT, sides=5)
        p.gcyl(0.06, 0.1, 0.3, (x, 0.3, z), K.LEAF_GREEN, sides=3)
        for k in range(2):
            a = k * math.pi + i
            p.gball(0.08, (x + 0.07 * math.cos(a), 0.66, z + 0.07 * math.sin(a)), cols[i], detail=0, squash=0.8)
    return p.finish()


def bicycle(name):
    """A bicycle along x (front wheel east), on its stand."""
    p = K.KPiece(name)
    for x in (-0.5, 0.5):
        p.gcyl(0.33, 0.33, 0.04, (x, 0.34, -0.02), K.IRON, sides=12, axis="south")
        p.gcyl(0.05, 0.05, 0.06, (x, 0.34, -0.03), K.BRASS, sides=6, axis="south")
    frame = [((-0.5, 0.34, 0), (0.0, 0.36, 0)), ((0.0, 0.36, 0), (0.4, 0.75, 0)), ((-0.5, 0.34, 0), (-0.12, 0.78, 0)),
             ((-0.12, 0.78, 0), (0.4, 0.75, 0)), ((0.0, 0.36, 0), (-0.12, 0.78, 0)), ((0.4, 0.75, 0), (0.5, 0.34, 0))]
    for a, b in frame:
        p.gbeam(a, b, 0.035, K.MAPLE, sides=5)
    p.gbox((0.22, 0.05, 0.1), (-0.14, 0.82, 0), K.WOOD_DARK)
    p.gbox((0.04, 0.04, 0.5), (0.42, 0.92, 0), K.IRON)
    p.gbeam((0.4, 0.75, 0), (0.42, 0.92, 0), 0.035, K.MAPLE, sides=5)
    p.gbox((0.25, 0.18, 0.3), (0.62, 0.72, 0), K.WOOD_LIGHT)
    return p.finish()


def sack_trolley(name):
    p = K.KPiece(name)
    for s in (-1, 1):
        p.gbeam((s * 0.2, 0.05, 0), (s * 0.2, 1.2, -0.15), 0.04, K.IRON)
        p.gcyl(0.13, 0.13, 0.05, (s * 0.27, 0.13, -0.05), K.COAL, sides=10, axis="x")
    p.gbox((0.5, 0.04, 0.25), (0, 0.04, 0.1), K.IRON)
    p.gball(0.22, (0, 0.38, 0.05), K.HAY, detail=1, squash=1.3, stretch=(1.0, 0.8))
    p.gball(0.2, (0, 0.78, 0.0), hexc("C9A870"), detail=1, squash=1.2, stretch=(1.0, 0.8))
    return p.finish()


def brazier(name):
    """An iron fire bowl on three legs, 1.1 m, with glowing coals and a flame (Glow)."""
    p = K.KPiece(name)
    for i in range(3):
        a = i * 2 * math.pi / 3
        p.gbeam((0.32 * math.cos(a), 0, 0.32 * math.sin(a)), (0.18 * math.cos(a), 0.8, 0.18 * math.sin(a)), 0.05, K.IRON)
    p.gcyl(0.2, 0.38, 0.28, (0, 0.75, 0), K.IRON, sides=10)
    p.gcyl(0.39, 0.39, 0.04, (0, 1.02, 0), K.IRON_LIGHT, sides=10)
    p.gcyl(0.33, 0.33, 0.04, (0, 0.98, 0), K.EMBER, sides=10, glow="ember")
    p.gcyl(0.16, 0.02, 0.34, (-0.03, 1.0, 0), K.EMBER, sides=6, glow="ember")
    p.gcyl(0.1, 0.01, 0.26, (0.12, 1.0, 0.06), K.EMBER, sides=5, glow="ember")
    # the fire round them at night: three tongues and a wide halo in deep ember
    for (x, h, w) in ((-0.1, 0.62, 0.2), (0.12, 0.5, 0.17), (0.0, 0.85, 0.15)):
        p.gfan((x, 1.0 + h * 0.5, 0.1), (w, 0, 0), (x * 0.4, h * 0.6, -h * 0.5), K.FIRE, sides=8, core=0.5, mid=0.7)
    p.halo((0, 1.25, 0.15), 1.25, K.FIRE_DEEP)
    p.pool(0, 0.1, 1.7, 1.5, K.mix(K.DARK, K.FIRE, 0.45))
    return p.finish()


def anvil_stump(name):
    p = K.KPiece(name)
    p.gcyl(0.32, 0.36, 0.5, (0, 0, 0), K.WOOD, sides=10)
    p.gcyl(0.32, 0.32, 0.02, (0, 0.5, 0), K.WOOD_LIGHT, sides=10)
    p.gbox((0.22, 0.12, 0.2), (0, 0.58, 0), K.IRON)
    p.gbox((0.5, 0.14, 0.2), (0.05, 0.71, 0), K.IRON)
    p.gcyl(0.08, 0.01, 0.22, (0.3, 0.71, 0), K.IRON, sides=6, axis="x")
    p.gbox((0.3, 0.04, 0.04), (-0.05, 0.83, 0.12), K.WOOD_DARK, turn_deg=20)
    p.gbox((0.08, 0.08, 0.06), (0.08, 0.83, 0.17), K.IRON_LIGHT)
    # a bar fresh from the forge on the anvil, and its sparks (Glow: embers at night)
    p.gbox((0.34, 0.035, 0.05), (0.02, 0.795, -0.03), K.EMBER, turn_deg=-10, glow="ember")
    for (x, y, z) in ((0.12, 0.9, -0.05), (-0.08, 0.95, 0.0), (0.2, 0.86, 0.04)):
        p.gball(0.018, (x, y, z), K.EMBER, detail=0, glow="ember")
    return p.finish()


def ore_cart(name):
    """An ore cart on a short stretch of rail (along x), heaped with ore."""
    p = K.KPiece(name)
    for x in range(-2, 3):
        p.gbox((0.15, 0.08, 1.0), (x * 0.5, 0.04, 0), K.SOOT)
    for z in (-0.3, 0.3):
        p.gbox((2.6, 0.06, 0.06), (0, 0.11, z), K.IRON_LIGHT)
    p.gcyl(0.45, 0.6, 0.6, (0, 0.3, 0), K.IRON, sides=4)
    for s in (-1, 1):
        for x in (-0.35, 0.35):
            p.gcyl(0.15, 0.15, 0.06, (x, 0.22, s * 0.3 - (0.06 if s > 0 else 0)), K.IRON_LIGHT, sides=8, axis="south")
    p.gball(0.45, (0, 0.88, 0), hexc("5E4A42"), detail=1, squash=0.5, wobble=0.2, seed=2)
    p.gball(0.12, (0.15, 1.05, 0.1), K.EMBER, detail=0, glow="ember")
    return p.finish()


def coal_pile(name):
    p = K.KPiece(name)
    p.gball(0.8, (0, 0.0, 0), K.COAL, detail=2, squash=0.6, wobble=0.15, seed=4, floor=0.0)
    p.gball(0.45, (0.65, 0.0, 0.2), hexc("34302C"), detail=1, squash=0.6, wobble=0.2, seed=6, floor=0.0)
    p.gbox((0.05, 1.0, 0.05), (-0.5, 0.6, 0.4), K.WOOD_DARK, tilt=K.Matrix.Rotation(0.4, 4, "Y"))
    p.gbox((0.25, 0.3, 0.04), (-0.62, 0.12, 0.45), K.IRON, tilt=K.Matrix.Rotation(0.4, 4, "Y"))
    # live coals glowing in the heap (Glow)
    for (x, y, z, r) in ((0.15, 0.42, 0.25, 0.07), (-0.2, 0.36, 0.4, 0.06), (0.35, 0.3, -0.2, 0.06), (0.7, 0.22, 0.4, 0.05)):
        p.gball(r, (x, y, z), K.EMBER, detail=0, glow="ember")
    return p.finish()


def tool_crate(name):
    p = K.KPiece(name)
    p.gbox((0.9, 0.5, 0.55), (0, 0.25, 0), K.WOOD, bevel=0.02)
    p.gbox((0.92, 0.05, 0.57), (0, 0.42, 0), K.WOOD_DARK)
    p.gbeam((-0.2, 0.5, -0.1), (0.2, 0.9, -0.15), 0.04, K.WOOD_DARK)
    p.gbox((0.22, 0.1, 0.1), (0.22, 0.92, -0.15), K.IRON)
    p.gbeam((0.1, 0.5, 0.1), (-0.25, 1.0, 0.05), 0.03, K.IRON)
    p.gbox((0.2, 0.06, 0.04), (-0.28, 1.02, 0.05), K.IRON)
    return p.finish()


def rain_barrel(name):
    p = K.KPiece(name)
    p.gcyl(0.3, 0.33, 0.85, (0, 0, 0), K.WOOD, sides=10)
    for y in (0.15, 0.7):
        p.gcyl(0.34, 0.34, 0.04, (0, y, 0), K.IRON, sides=10)
    p.gcyl(0.28, 0.28, 0.02, (0, 0.8, 0), K.TEAL, sides=10)
    return p.finish()


def stagecoach(name):
    """A stagecoach along x (front east), 3.2 m: a cabin on springs, big wheels, luggage on the roof."""
    p = K.KPiece(name)
    p.gbox((1.6, 1.0, 1.1), (-0.2, 1.3, 0), K.MAPLE, bevel=0.06)
    p.gbox((1.7, 0.08, 1.2), (-0.2, 1.84, 0), K.SOOT)
    for z in (0.56, -0.56):
        p.gbox((0.5, 0.42, 0.02), (-0.2, 1.42, z), K.AMBER)
    p.gbox((0.06, 0.6, 0.04), (-0.2, 1.3, 0.57), K.BRASS)
    p.gbox((0.6, 0.3, 0.7), (0.9, 1.05, 0), K.SOOT)
    p.gbox((0.08, 0.5, 0.7), (1.2, 1.35, 0), K.SOOT)
    for (x, r) in ((-0.75, 0.55), (0.75, 0.42)):
        for z in (0.62, -0.68):
            p.gcyl(r, r, 0.06, (x, r, z), K.WOOD_DARK, sides=12, axis="south")
            p.gcyl(0.08, 0.08, 0.08, (x, r, z - 0.01), K.BRASS, sides=6, axis="south")
    p.gbox((1.6, 0.06, 0.08), (0.0, 0.55, 0), K.IRON)
    p.gbeam((1.2, 0.5, 0), (2.0, 0.55, 0), 0.06, K.WOOD_DARK)
    p.gbox((0.6, 0.3, 0.5), (-0.4, 2.03, 0), K.WOOD_LIGHT, bevel=0.03)
    p.gbox((0.4, 0.25, 0.4), (0.15, 2.0, 0.05), K.TEAL_DARK, bevel=0.03)
    p.gcyl(0.06, 0.08, 0.2, (1.15, 1.62, 0.32), K.IRON, sides=6)
    p.gball(0.08, (1.15, 1.88, 0.32), K.EMBER, glow="ember")
    return p.finish()


def hitching_post(name):
    p = K.KPiece(name)
    for x in (-0.6, 0.6):
        p.gcyl(0.07, 0.07, 1.0, (x, 0, 0), K.IRON, sides=6)
        p.gball(0.09, (x, 1.04, 0), K.BRASS)
    p.gbox((1.3, 0.05, 0.05), (0, 0.9, 0), K.IRON)
    p.gcyl(0.06, 0.06, 0.02, (0.2, 0.84, 0.0), K.BRASS, sides=8, axis="south")
    return p.finish()


def water_trough(name):
    p = K.KPiece(name)
    p.gbox((1.3, 0.5, 0.55), (0, 0.25, 0), K.STONE, bevel=0.03)
    p.gbox((1.15, 0.02, 0.42), (0, 0.46, 0), K.TEAL)
    p.gbox((0.12, 0.6, 0.12), (-0.6, 0.3, -0.25), K.IRON)
    p.gcyl(0.03, 0.03, 0.2, (-0.6, 0.58, -0.22), K.IRON, sides=5, axis="south")
    return p.finish()


def hay_bale(name):
    p = K.KPiece(name)
    p.gbox((1.0, 0.45, 0.55), (0, 0.225, 0), K.HAY, bevel=0.04)
    for x in (-0.25, 0.25):
        p.gbox((0.03, 0.47, 0.57), (x, 0.225, 0), hexc("A07A3A"))
    return p.finish()


def barrels(name):
    p = K.KPiece(name)
    for (x, z) in ((-0.32, 0), (0.32, 0.05), (0.0, -0.4)):
        p.gcyl(0.28, 0.3, 0.38, (x, 0, z), K.WOOD, sides=8)
        p.gcyl(0.3, 0.28, 0.38, (x, 0.38, z), K.WOOD, sides=8)
        p.gcyl(0.31, 0.31, 0.03, (x, 0.6, z), K.IRON, sides=8)
    return p.finish()


def lantern_post(name):
    p = K.KPiece(name)
    p.gbox((0.25, 0.2, 0.25), (0, 0.1, 0), K.STONE)
    p.gbox((0.1, 2.0, 0.1), (0, 1.2, 0), K.WOOD_DARK)
    p.gbox((0.5, 0.06, 0.06), (0.2, 2.1, 0), K.WOOD_DARK)
    p.gbeam((0.42, 2.1, 0), (0.42, 1.95, 0), 0.02, K.IRON, sides=4)
    p.gbox((0.2, 0.28, 0.2), (0.42, 1.8, 0), K.IRON)
    p.gbox((0.15, 0.22, 0.21), (0.42, 1.8, 0), K.EMBER, glow="ember")
    p.gcyl(0.14, 0.02, 0.12, (0.42, 1.94, 0), K.IRON, sides=4)
    return p.finish()


def stone_urn(name):
    p = K.KPiece(name)
    p.gbox((0.5, 0.35, 0.5), (0, 0.175, 0), K.STONE, bevel=0.02)
    p.gcyl(0.12, 0.3, 0.45, (0, 0.35, 0), K.STONE, sides=10)
    p.gcyl(0.33, 0.33, 0.06, (0, 0.8, 0), K.STONE_DARK, sides=10)
    p.gball(0.28, (0, 0.92, 0), K.LEAF_GREEN, detail=1, squash=0.6, wobble=0.1, seed=3)
    for i in range(5):
        a = i * 2 * math.pi / 5
        p.gball(0.07, (0.18 * math.cos(a), 1.02, 0.18 * math.sin(a)), K.MAPLE if i % 2 else hexc("F2E6F0"), detail=0)
    return p.finish()


def parterre(name):
    """Four low box-hedge squares with gravel between them and a gold mum in each middle."""
    p = K.KPiece(name)
    p.gbox((3.0, 0.04, 3.0), (0, 0.02, 0), hexc("CFC0A2"))
    for sx in (-0.75, 0.75):
        for sz in (-0.75, 0.75):
            for (w, d, ox, oz) in ((1.2, 0.18, 0, -0.51), (1.2, 0.18, 0, 0.51), (0.18, 0.84, -0.51, 0), (0.18, 0.84, 0.51, 0)):
                p.gbox((w, 0.35, d), (sx + ox, 0.2, sz + oz), K.BOX_GREEN)
            p.gball(0.18, (sx, 0.18, sz), K.MUM_COLOURS[int((sx + sz) * 2) % 3], detail=1, squash=0.7)
    return p.finish()


def sundial(name):
    p = K.KPiece(name)
    p.gcyl(0.35, 0.3, 0.15, (0, 0, 0), K.STONE_DARK, sides=8)
    p.gcyl(0.15, 0.18, 0.75, (0, 0.15, 0), K.STONE, sides=8)
    p.gcyl(0.32, 0.32, 0.05, (0, 0.9, 0), K.BRASS, sides=12)
    p.gprism([(-0.01, 0.95), (0.2, 0.95), (-0.01, 1.15)], 0.02, 0.01, K.BRASS)
    return p.finish()


def garden_bench(name):
    p = K.KPiece(name)
    for x in (-0.65, 0.65):
        p.gbox((0.08, 0.45, 0.45), (x, 0.22, 0), K.WHITE)
        p.gbox((0.08, 0.25, 0.06), (x, 0.6, 0.18), K.WHITE)
    for k in range(4):
        p.gbox((1.5, 0.04, 0.09), (0, 0.46, -0.17 + k * 0.11), K.WHITE)
    for k in range(3):
        p.gbox((1.5, 0.07, 0.03), (0, 0.62 + k * 0.12, -0.24), K.WHITE)
    return p.finish()


def bench(name):
    """A plain park bench (the depot's and the green's): iron ends, wooden slats."""
    p = K.KPiece(name)
    for x in (-0.7, 0.7):
        p.gbox((0.08, 0.45, 0.5), (x, 0.22, 0), K.IRON)
        p.gbox((0.08, 0.4, 0.06), (x, 0.65, -0.24), K.IRON)
    for k in range(4):
        p.gbox((1.6, 0.04, 0.1), (0, 0.46, -0.18 + k * 0.12), K.WOOD_LIGHT)
    for k in range(2):
        p.gbox((1.6, 0.1, 0.03), (0, 0.65 + k * 0.17, -0.26), K.WOOD_LIGHT)
    return p.finish()


def trail_sign(name):
    p = K.KPiece(name)
    p.gbox((0.12, 1.6, 0.12), (0, 0.8, 0), K.WOOD_DARK)
    p.gprism([(-0.05, 1.25), (0.6, 1.25), (0.75, 1.4), (0.6, 1.55), (-0.05, 1.55)], 0.05, 0.085, K.WOOD_LIGHT)
    p.gprism([(0.05, 0.85), (-0.6, 0.85), (-0.75, 1.0), (-0.6, 1.15), (0.05, 1.15)], 0.05, 0.085, K.WOOD_LIGHT)
    p.gcyl(0.08, 0.02, 0.12, (0, 1.6, 0), K.WOOD_DARK, sides=4)
    return p.finish()


def trail_arch(name):
    """The wooden trail arch, 4.6 m wide (posts outside the 2.6 m trail), 3.6 m tall; the sign
    board says "Ash Trail"."""
    p = K.KPiece(name)
    for x in (-2.05, 2.05):
        p.gbox((0.6, 0.4, 0.6), (x, 0.2, 0), K.ROCK, bevel=0.05)
        p.gcyl(0.16, 0.14, 3.3, (x, 0.4, 0), K.WOOD_DARK, sides=8)
        p.gbeam((x, 2.4, 0), (x * 0.75, 3.15, 0), 0.1, K.WOOD_DARK)
    p.gbox((4.7, 0.2, 0.22), (0, 3.25, 0), K.WOOD_DARK, bevel=0.03)
    p.gbox((2.8, 0.55, 0.08), (0, 2.85, 0.08), K.WOOD_LIGHT, bevel=0.02)
    p.gtext("Ash Trail", 0.3, (0, 2.85, 0.123), K.SOOT)
    p.gbox((2.9, 0.06, 0.1), (0, 3.14, 0.09), K.WOOD_DARK)
    for x in (-1.3, 1.3):
        p.gbeam((x, 3.15, 0.08), (x, 3.1, 0.08), 0.02, K.IRON, sides=3)
    # oak leaves on the beam ends
    for x in (-2.3, 2.3):
        p.gball(0.3, (x, 3.4, 0), K.OAK, detail=1, squash=0.7, wobble=0.2, seed=int(x * 10))
    return p.finish()


def dock(name):
    """A plank dock 3.2 m long (along -z from the shore, before turning), 1.4 m wide, on posts."""
    p = K.KPiece(name)
    p.gbox((1.4, 0.08, 3.2), (0, 0.3, 0), K.WOOD, bevel=0.01)
    for k in range(9):
        p.gbox((1.42, 0.01, 0.02), (0, 0.345, -1.5 + k * 0.38), K.WOOD_DARK)
    for x in (-0.65, 0.65):
        for z in (-1.5, 0.0, 1.5):
            p.gcyl(0.08, 0.08, 0.7, (x, -0.3, z), K.WOOD_DARK, sides=6)
    p.gcyl(0.1, 0.1, 0.9, (0.65, 0, -1.55), K.WOOD_DARK, sides=6)
    p.gcyl(0.14, 0.14, 0.12, (0.65, 0.5, -1.55), hexc("C9A870"), sides=8)
    return p.finish()


def cattails(name):
    p = K.KPiece(name)
    rng = random.Random(11)
    p.gball(0.35, (0, -0.05, 0), hexc("4A3E28"), detail=1, squash=0.3, wobble=0.15, seed=5)
    for i in range(10):
        a = i * 2 * math.pi / 10 + rng.uniform(-0.2, 0.2)
        r = rng.uniform(0.05, 0.3)
        x, z = r * math.cos(a), r * math.sin(a)
        p.blade(tuple(K.g(x, -0.05, z)), (0.2 * math.cos(a), -0.2 * math.sin(a)), rng.uniform(0.7, 1.0), 0.06,
                hexc("4E5A28"), hexc("B0A050"))
    for i in range(3):
        a = i * 2.1
        x, z = 0.12 * math.cos(a), 0.12 * math.sin(a)
        tall = 1.0 + 0.1 * i
        p.gcyl(0.01, 0.01, tall, (x, -0.05, z), hexc("4E5A28"), sides=3)
        p.gcyl(0.035, 0.035, 0.18, (x, tall - 0.3, z), hexc("5A3420"), sides=5)
    return p.finish()


def asters(name):
    p = K.KPiece(name)
    rng = random.Random(13)
    cols = [hexc("8E7AC8"), hexc("B9A6E0"), hexc("F2E6C8")]
    for i in range(5):
        a = i * 2 * math.pi / 5 + rng.uniform(-0.3, 0.3)
        r = rng.uniform(0.05, 0.3)
        x, z = r * math.cos(a), r * math.sin(a)
        tall = rng.uniform(0.25, 0.4)
        p.blade(tuple(K.g(x, 0, z)), (0.0, 0.0), tall, 0.03, K.LEAF_GREEN, K.LEAF_GREEN)
        p.gcyl(0.08, 0.0, 0.05, (x, tall, z), cols[i % 3], sides=5)
    return p.finish()


def leaf_litter(name):
    """A drift of fallen leaves: flat cards in oak, maple and gold, 1 m across, a hair off the ground."""
    p = K.KPiece(name)
    rng = random.Random(17)
    cols = [K.OAK, K.MAPLE, K.GOLD, hexc("8A4A1E")]
    for i in range(10):
        x, z = rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4)
        s = rng.uniform(0.09, 0.14)
        p.gbox((s, 0.006, s * 0.7), (x, 0.012 + i * 0.0015, z), cols[i % 4], turn_deg=rng.uniform(0, 180))
    return p.finish()


def boxwood(name):
    """A clipped boxwood ball, 0.7 m round, in a low stone ring."""
    p = K.KPiece(name)
    p.gcyl(0.36, 0.36, 0.1, (0, 0, 0), K.STONE_DARK, sides=8)
    p.gball(0.35, (0, 0.42, 0), K.BOX_GREEN, detail=2, wobble=0.05, seed=2)
    p.gball(0.12, (0.1, 0.68, 0.12), hexc("5A7A40"), detail=1)
    return p.finish()


def fence_rail(name):
    """A 2 m piece of split-rail fence (the mill's; its words are build_signs.py's sign-mill)."""
    p = K.KPiece(name)
    for x in (-1.0, 1.0):
        p.gbox((0.12, 1.1, 0.12), (x, 0.55, 0), K.WOOD_DARK)
    for y in (0.45, 0.85):
        p.gbox((2.1, 0.09, 0.07), (0, y, 0), K.WOOD, tilt=K.Matrix.Rotation(0.02, 4, "Y"))
    return p.finish()


# ---------------------------------------------------------------- Ash Trail

def map_board(name):
    """The trailhead's map table: a slanted board on two log legs, tipped up toward +z so the game's
    high camera reads it: the trail painted on it (olive hills, the blue lake, the red switchbacks, a
    gold "you are here" dot, the white Star Dome at the top) under a cream "Trail Map" strip.
    1.3 m wide, 1.1 m tall."""
    p = K.KPiece(name)
    tilt = K.Matrix.Rotation(math.radians(50.0), 4, "X")
    for x in (-0.5, 0.5):
        p.gbox((0.12, 0.95, 0.12), (x, 0.47, 0.0), K.WOOD_DARK)
    centre = (0.0, 1.0, 0.0)

    def on_board(u, v, lift):
        """A point u across and v up the board (from its middle), `lift` off its face."""
        a = math.radians(50.0)
        return (u, centre[1] + v * math.sin(a) + lift * math.cos(a), centre[2] - v * math.cos(a) + lift * math.sin(a))

    p.gbox((1.3, 0.06, 0.9), centre, K.WOOD, tilt=tilt, bevel=0.01)
    p.gbox((1.18, 0.012, 0.66), on_board(0.0, -0.06, 0.03), hexc("8E9A55"),
           tilt=tilt)
    p.gbox((0.34, 0.012, 0.2), on_board(-0.32, -0.15, 0.04), hexc("4F8AA0"), tilt=tilt)
    pts = [(0.0, -0.36), (0.0, -0.26), (-0.18, -0.16), (0.16, -0.04), (-0.14, 0.07), (0.12, 0.17), (0.02, 0.24)]
    for a, b in zip(pts, pts[1:]):
        p.gbeam(on_board(a[0], a[1], 0.045), on_board(b[0], b[1], 0.045), 0.03, K.MAPLE, sides=3)
    p.gbox((0.06, 0.012, 0.06), on_board(0.0, -0.36, 0.05), K.GOLD, tilt=tilt)
    p.gbox((0.1, 0.012, 0.07), on_board(0.32, 0.2, 0.045), K.WHITE, tilt=tilt)
    p.gbox((0.9, 0.012, 0.13), on_board(0.0, 0.36, 0.04), K.CREAM, tilt=tilt)
    # the words lie on the board: stood up as gtext makes them, then tipped back with it
    n = len(p.parts)
    p.gtext("Trail Map", 0.08, (0.0, 0.0, 0.0), K.SOOT)
    ob = p.parts[n][0]
    stand = K.Matrix.Rotation(math.radians(-40.0), 4, "X")
    ob.data.transform(stand)
    ob.data.transform(K.Matrix.Translation(K.g(*on_board(0.0, 0.36, 0.05))))
    return p.finish()


def fire_ring(name):
    """The camp's fire ring: a ring of rocks round crossed logs and glowing coals (Glow: embers at
    night). 1.1 m round."""
    p = K.KPiece(name)
    rng = random.Random(21)
    for i in range(9):
        a = i * 2 * math.pi / 9
        p.gball(0.13, (0.48 * math.cos(a), 0.0, 0.48 * math.sin(a)), K.mix(K.ROCK, K.ROCK_DARK, rng.random()),
                detail=0, squash=0.7, wobble=0.2, seed=i, floor=0.0)
    p.gcyl(0.36, 0.36, 0.03, (0, 0.0, 0), K.COAL, sides=10)
    p.gcyl(0.26, 0.2, 0.04, (0, 0.03, 0), K.EMBER, sides=8, glow="ember")
    for a in (20.0, 80.0, 140.0):
        r = math.radians(a)
        dx, dz = 0.3 * math.cos(r), 0.3 * math.sin(r)
        p.gbeam((-dx, 0.06, -dz), (dx, 0.16, dz), 0.08, K.WOOD_DARK, sides=5)
    for i in range(5):
        a = i * 1.3
        p.gcyl(0.05, 0.0, 0.16, (0.12 * math.cos(a), 0.06, 0.12 * math.sin(a)), K.EMBER, sides=4, glow="ember")
    # the campfire itself, by night: tongues of flame over the logs, their halo, and the light round the ring
    for (x, h, w) in ((-0.14, 0.6, 0.2), (0.13, 0.5, 0.18), (0.0, 0.95, 0.2)):
        for c in (K.FIRE, K.FIRE_DEEP):
            p.gfan((x, 0.1 + h * 0.5, 0.05), (w, 0, 0), (x * 0.4, h * 0.6, -h * 0.5), c, sides=8, core=0.5, mid=0.7)
    p.halo((0, 0.5, 0.1), 1.3, K.FIRE)
    p.pool(0, 0.0, 2.6, 2.4, K.mix(K.DARK, K.FIRE, 0.8))
    return p.finish()


def log_seat(name):
    """A log on its side to sit on, 1.1 m long, its cut ends pale."""
    p = K.KPiece(name)
    p.gcyl(0.2, 0.2, 1.1, (-0.55, 0.2, 0), K.WOOD, sides=8, axis="x")
    for x in (-0.555, 0.555):
        p.gcyl(0.17, 0.17, 0.01, (x if x < 0 else x - 0.01, 0.2, 0), K.WOOD_LIGHT, sides=8, axis="x")
    p.gbox((0.9, 0.02, 0.16), (0, 0.395, 0), K.WOOD_LIGHT)
    return p.finish()


def fern(name):
    """A woodland fern: eight fronds arching out from a mossy foot, 0.8 m across."""
    p = K.KPiece(name)
    rng = random.Random(23)
    p.gball(0.12, (0, 0, 0), K.MOSS, detail=0, squash=0.5)
    for i in range(8):
        a = i * 2 * math.pi / 8 + rng.uniform(-0.2, 0.2)
        x, z = 0.05 * math.cos(a), 0.05 * math.sin(a)
        p.blade(tuple(K.g(x, 0.02, z)), (0.4 * math.cos(a), -0.4 * math.sin(a)), rng.uniform(0.35, 0.5), 0.12,
                hexc("4E6230"), hexc("8A8A3A") if i % 3 else hexc("B07A2E"))
    return p.finish()


def mushroom_log(name):
    """A fallen, mossy oak log along x (2 m), shelf fungi on its side, three red-capped toadstools and a
    fern at its foot."""
    p = K.KPiece(name)
    p.gcyl(0.26, 0.22, 2.0, (-1.0, 0.24, 0), K.WOOD_DARK, sides=8, axis="x")
    p.gcyl(0.2, 0.2, 0.01, (-1.005, 0.24, 0), K.WOOD_LIGHT, sides=8, axis="x")
    p.gball(0.3, (0.2, 0.42, 0), K.MOSS, detail=1, squash=0.35, stretch=(2.6, 1.0), wobble=0.2, seed=4)
    for (x, y) in ((-0.5, 0.3), (-0.2, 0.22), (0.4, 0.28), (0.7, 0.2)):
        p.gcyl(0.13, 0.1, 0.03, (x, y, 0.2), hexc("D9B07A"), sides=6)
    for (x, z, h) in ((-0.8, 0.45, 0.16), (-0.65, 0.55, 0.11), (0.9, -0.42, 0.14)):
        p.gcyl(0.02, 0.02, h, (x, 0.0, z), K.CREAM, sides=4)
        p.gball(0.07, (x, h, z), K.APPLE, detail=1, squash=0.55, floor=h - 0.01)
        p.gball(0.012, (x + 0.03, h + 0.035, z + 0.02), K.WHITE, detail=0)
    for i in range(5):
        a = 0.6 + i * 0.5
        p.blade(tuple(K.g(1.1, 0.0, -0.3)), (0.35 * math.cos(a), -0.35 * math.sin(a)), 0.4, 0.1,
                hexc("4E6230"), hexc("8A8A3A"))
    return p.finish()


def scope(name):
    """A park viewing scope on an iron post, its brass barrel tipped up and pointing +z. 1.4 m."""
    p = K.KPiece(name)
    p.gcyl(0.14, 0.1, 0.06, (0, 0, 0), K.IRON, sides=8)
    p.gcyl(0.05, 0.05, 1.1, (0, 0.05, 0), K.IRON, sides=6)
    p.gbox((0.2, 0.16, 0.2), (0, 1.18, 0), K.IRON_LIGHT)
    p.gbeam((0, 1.24, -0.28), (0, 1.42, 0.3), 0.16, K.BRASS, sides=8)
    p.gbeam((0, 1.42, 0.3), (0, 1.46, 0.38), 0.2, K.BRASS, sides=8)
    p.gbeam((-0.09, 1.2, -0.1), (-0.09, 1.28, -0.34), 0.07, K.IRON, sides=5)
    return p.finish()


def lookout_deck(name):
    """Dome View: a low plank deck 3.0 x 2.4 m on log footings with a split-log rail round its north and
    east sides, an old lantern post (Glow) at its corner, and a painted board of the Star Dome and its
    stars at the rail. Its open side faces +z (the trail)."""
    p = K.KPiece(name)
    w, d, h = 3.0, 2.4, 0.32
    for x in (-1.35, 0.0, 1.35):
        for z in (-1.05, 1.05):
            p.gcyl(0.11, 0.11, h, (x, 0.0, z), K.WOOD_DARK, sides=6)
    p.gbox((w, 0.08, d), (0, h, 0), K.WOOD, bevel=0.01)
    for k in range(11):
        p.gbox((0.015, 0.01, d), (-1.4 + k * 0.28, h + 0.045, 0), K.WOOD_DARK)
    # rail posts and two rails along the north (-z) and east (+x) edges
    for (x, z) in ((-1.45, -1.15), (0.0, -1.15), (1.45, -1.15), (1.45, 0.0), (1.45, 1.15)):
        p.gbox((0.1, 1.0, 0.1), (x, h + 0.5, z), K.WOOD_DARK)
    for y in (h + 0.55, h + 0.95):
        p.gbox((3.0, 0.08, 0.08), (0, y, -1.15), K.WOOD_LIGHT)
        p.gbox((0.08, 0.08, 2.3), (1.45, y, 0), K.WOOD_LIGHT)
    # the board: the Star Dome on the crest under stars, "Star Dome" over it
    p.gbox((0.9, 0.6, 0.05), (-0.75, h + 0.9, -1.09), K.TEAL_DARK)
    p.gball(0.2, (-0.75, h + 0.68, -1.06), K.WHITE, detail=1, squash=1.0, floor=h + 0.68)
    p.gbox((0.42, 0.06, 0.02), (-0.75, h + 0.66, -1.06), K.STONE)
    for (x, y) in ((-1.05, 1.08), (-0.5, 1.1), (-0.95, 0.95), (-0.42, 0.98), (-0.75, 1.12)):
        p.gcyl(0.02, 0.02, 0.01, (x, h + y, -1.06), K.GOLD, sides=5, axis="south")
    p.gtext("Star Dome", 0.07, (-0.75, h + 1.13, -1.062), K.CREAM)
    # the lantern post at the south-west corner (lit at night)
    p.gbox((0.1, 1.5, 0.1), (-1.45, h + 0.75, 1.1), K.WOOD_DARK)
    p.gbox((0.3, 0.05, 0.05), (-1.33, h + 1.48, 1.1), K.IRON)
    p.gbox((0.14, 0.2, 0.14), (-1.2, h + 1.3, 1.1), K.EMBER, glow="ember")
    p.gcyl(0.1, 0.0, 0.08, (-1.2, h + 1.4, 1.1), K.IRON, sides=4)
    return p.finish()


def tent(name):
    """A small orange camp tent (an A-frame), its flap tied open on the +z end. 1.3 x 1.8 m, 1.1 m tall."""
    p = K.KPiece(name)
    p.gprism([(-0.7, 0.0), (0.0, 1.1), (0.7, 0.0)], 1.8, 0.9, hexc("A8552A"))
    p.gbeam((0.0, 1.11, 0.9), (0.0, 1.11, -0.9), 0.06, hexc("6E3A22"), sides=4)
    for z in (-0.5, 0.0, 0.5):
        for sgn in (-1, 1):
            p.gbeam((0.0, 1.1, z), (sgn * 0.7, 0.0, z), 0.03, hexc("7E4426"), sides=3)
    p.gprism([(-0.42, 0.0), (0.0, 0.7), (0.42, 0.0)], 0.02, 0.915, hexc("3A2A20"))
    p.gprism([(0.0, 0.0), (0.0, 0.72), (0.38, 0.0)], 0.02, 0.93, hexc("C87A3A"))
    p.gbeam((0.0, 1.1, 1.0), (0.0, 1.1, -1.0), 0.04, K.WOOD_DARK, sides=4)
    for z in (1.15, -1.15):
        p.gbeam((0.0, 1.14, z * 0.9), (0.95 if z > 0 else -0.95, 0.0, z), 0.012, K.CREAM, sides=3)
    return p.finish()


def camp_lantern(name):
    """A hook post with a camp lantern hanging from it (Glow: an ember light at night). 1.3 m."""
    p = K.KPiece(name)
    p.gcyl(0.04, 0.035, 1.3, (0, 0, 0), K.WOOD_DARK, sides=5)
    p.gbeam((0, 1.25, 0), (0.25, 1.28, 0), 0.03, K.IRON, sides=4)
    # its own glow surface, apart from the camp's fire ring, so each is small enough for its own pool of light
    p.gbox((0.12, 0.16, 0.12), (0.25, 1.06, 0), K.EMBER, glow="lamp")
    p.gcyl(0.08, 0.0, 0.06, (0.25, 1.14, 0), K.IRON, sides=4)
    p.gcyl(0.07, 0.07, 0.02, (0.25, 0.97, 0), K.IRON, sides=6)
    p.halo((0.25, 1.06, 0.08), 0.65, K.LAMP, sides=10)
    return p.finish()


BUILDERS = {
    "double-lamp": double_lamp, "station-clock": station_clock, "luggage-cart": luggage_cart,
    "mailbox": mailbox, "market-stall": market_stall, "apple-crates": apple_crates,
    "pumpkin-pile": pumpkin_pile, "cider-barrel": cider_barrel, "hand-cart": hand_cart,
    "a-board": a_board, "planter": planter, "bike-rack": bike_rack, "drinking-fountain": drinking_fountain,
    "bunting": bunting, "curved-bench": curved_bench, "ticket-booth": ticket_booth,
    "balloon-cart": balloon_cart, "popcorn-cart": popcorn_cart, "iron-ring-fence": iron_ring_fence,
    "string-lights": string_lights, "gumball-machine": gumball_machine, "fruit-crates": fruit_crates,
    "flower-buckets": flower_buckets, "bicycle": bicycle, "sack-trolley": sack_trolley,
    "brazier": brazier, "anvil-stump": anvil_stump, "ore-cart": ore_cart, "coal-pile": coal_pile,
    "tool-crate": tool_crate, "rain-barrel": rain_barrel, "stagecoach": stagecoach,
    "hitching-post": hitching_post, "water-trough": water_trough, "hay-bale": hay_bale,
    "barrels": barrels, "lantern-post": lantern_post, "stone-urn": stone_urn, "parterre": parterre,
    "sundial": sundial, "garden-bench": garden_bench, "bench": bench, "trail-sign": trail_sign,
    "trail-arch": trail_arch, "dock": dock, "cattails": cattails, "asters": asters,
    "leaf-litter": leaf_litter, "boxwood": boxwood, "fence-rail": fence_rail,
    "map-board": map_board, "fire-ring": fire_ring, "log-seat": log_seat, "fern": fern,
    "mushroom-log": mushroom_log, "scope": scope, "lookout-deck": lookout_deck, "tent": tent,
    "camp-lantern": camp_lantern,
}

BUDGETS = K.budgets("props")

if __name__ == "__main__":
    K.run(BUILDERS, BUDGETS)
