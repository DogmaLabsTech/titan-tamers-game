"""Builds the star gate in headless Blender as assets/story/star-gate/star-gate.glb: the old stone arch that
opens after the ending (scripts/story/star_gate.gd), and the star floor before it.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P scripts/story/blender/build_star_gate.py -- \
      --out assets/story/star-gate --blend-dir <scratch folder>

Origin: the middle of the arch on the ground; it looks the same from both sides (the way in and the way
home), its front facing south (+z). Mesh nodes, each named, each with its own origin at the gate's:
- "Arch": the pillars, the band and the keystone's gold star;
- "Door": the stone slab that sinks into the ground;
- "Floor": the round star floor, FLOOR_AT metres south of the arch;
- "Crest0".."Crest4" on the arch and "Mark0".."Mark4" in the floor: the five crests, in the gyms' order
  (green, blue, orange, yellow, violet). star_gate.gd lights the ones the player has won.
Keep HALF, FLOOR_AT and FLOOR_RADIUS as star_gate.gd's.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hearth_kit import GLOW, Model, args, export, tris  # noqa: E402

HALF = 1.3               # half the opening's width
SPRING = 2.5             # where the round arch starts
OUTER = 2.2              # the band's outer radius
FLOOR_AT = 2.75
FLOOR_RADIUS = 2.05
CRESTS = ["73f259", "59bfff", "ff7a2e", "ffe04d", "c98cff"]
STONE = ["777e9c", "959cb7", "676e90", "a0acc4"]
STONE_DARK = "353c60"
MOSS = ["6f9a4a", "86b356"]
GOLD = "ffca55"
GOLD_DARK = "cc8d32"
FLOOR_BLUE = "39406e"
FLOOR_LIGHT = "565f96"
BUDGET = 7000


def star(points: int, outer: float, inner: float, turn: float = 0.0) -> list:
    out = []
    for i in range(points * 2):
        a = turn + math.pi * i / points
        r = outer if i % 2 == 0 else inner
        out.append((math.sin(a) * r, math.cos(a) * r))
    return out


def flat_star(m: Model, at: tuple, up: tuple, outer: float, inner: float, colour: str, points: int = 5, slot: int = 0) -> None:
    """A star lying on the floor: one kite per point (each convex), `up` = (bottom, top)."""
    ring = star(points, outer, inner)
    n = len(ring)
    for i in range(0, n, 2):
        tip, left, right = ring[i], ring[i - 1], ring[(i + 1) % n]
        corners = [(at[0], up[0], at[1])] + [(at[0] + p[0], up[0], at[1] - p[1]) for p in (left, tip, right)]
        m.quad_slab(corners, up[1] - up[0], colour, slot)


def arch() -> object:
    m = Model("Arch", seed=7)
    rng = random.Random(7)
    for side in (-1, 1):
        # A wide foot, then courses of worn blocks, each turned a hair its own way.
        m.box((side * 1.78, 0.14, 0.0), (1.3, 0.5, 1.7), STONE_DARK, 0.08)
        up = 0.36
        for k in range(4):
            tall = [0.6, 0.52, 0.56, 0.5][k]
            wide = 0.96 + rng.uniform(-0.05, 0.05)

            def block(up=up, tall=tall, wide=wide, k=k) -> None:
                m.box((side * 1.78, up + tall / 2, 0.0), (wide, tall - 0.03, 1.2 + rng.uniform(-0.06, 0.06)), STONE[(k + (side > 0)) % 4], 0.07)
            m.turned(rng.uniform(-3.0, 3.0), (side * 1.78, 0.0, 0.0), block)
            up += tall
        # Gold bands, front and back, and a shoulder stone where the arch springs.
        for z in (-1, 1):
            m.box((side * 1.78, 1.45, z * 0.6), (0.34, 1.5, 0.06), GOLD_DARK, 0.02)
            m.box((side * 1.78, 1.45, z * 0.62), (0.2, 1.34, 0.06), GOLD, 0.02)
            # Enamel boss in the long brass strap, mirrored on the way home.
            for r, face, tone in ((.27, .66, GOLD), (.19, .68, "263659"), (.105, .70, "79daca")):
                x = side * 1.78
                m.plate([(x, 1.45+r*1.45), (x+r, 1.45), (x, 1.45-r*1.45), (x-r, 1.45)],
                        min(z*(face-.055), z*face), max(z*(face-.055), z*face), tone)
        m.box((side * 1.78, SPRING + 0.03, 0.0), (1.22, 0.2, 1.42), STONE_DARK, 0.06)
        # Moss at the foot and on the shoulder.
        for k in range(5):
            m.ball((side * (1.78 + rng.uniform(-0.6, 0.6)), 0.36, rng.uniform(-0.75, 0.85)), rng.uniform(0.16, 0.3), MOSS[k % 2],
                   (1.3, 0.45, 1.1), 8, lumpy=0.2)
        for k in range(3):
            m.ball((side * (1.95 + rng.uniform(-0.2, 0.35)), SPRING + 0.14, rng.uniform(-0.5, 0.5)), rng.uniform(0.14, 0.22), MOSS[k % 2],
                   (1.4, 0.4, 1.3), 8, lumpy=0.2)
    # The band: eleven wedge stones with a dark joint between them, the middle one the keystone.
    stones = 11
    for k in range(stones):
        a0 = math.pi * k / stones + 0.012
        a1 = math.pi * (k + 1) / stones - 0.012
        key = k == stones // 2
        m.arch(0.0, SPRING + 0.1, HALF - 0.04, OUTER + (0.24 if key else rng.uniform(-0.03, 0.05)), -0.62 if key else -0.55,
               0.62 if key else 0.55, "b4b8c9" if key else STONE[k % 4], sides=2, start=a0, end=a1)
    m.arch(0.0, SPRING + 0.1, HALF + 0.02, OUTER - 0.08, -0.52, 0.52, STONE_DARK, sides=22)
    # Gold lines round the band, front and back.
    for z0, z1 in ((0.55, 0.6), (-0.6, -0.55)):
        m.arch(0.0, SPRING + 0.1, HALF + 0.1, HALF + 0.2, z0, z1, GOLD, sides=22)
        m.arch(0.0, SPRING + 0.1, OUTER - 0.24, OUTER - 0.16, z0, z1, GOLD_DARK, sides=22)
    # Moss over the top of the band.
    for k in range(9):
        a = math.pi * (0.14 + 0.72 * k / 8.0)
        if abs(a - math.pi / 2) < 0.2:
            continue
        r = OUTER + 0.04
        m.ball((math.cos(a) * r, SPRING + 0.1 + math.sin(a) * r, rng.uniform(-0.3, 0.3)), rng.uniform(0.16, 0.26), MOSS[k % 2],
               (1.2, 0.5, 1.7), 8, lumpy=0.25)
    # The crests' gold cups on the band's outside, and the big gold star over the keystone.
    for side in (-1, 1):
        m.disc((0, 4.36, .61 if side > 0 else -.66), .31, .05, STONE_DARK, 14)
        outline = star(5, .27, .12)
        for k in range(0, 10, 2):
            m.plate([(0, 4.36)] + [(x, 4.36+y) for x,y in (outline[k-1], outline[k], outline[(k+1)%10])],
                    .65 if side > 0 else -.69, .69 if side > 0 else -.65, GOLD)
    for spot in crest_spots():
        m.cylinder((spot[0], spot[1] - 0.24, 0.0), 0.17, 0.2, GOLD_DARK, top=0.3, sides=12)
        m.cylinder((spot[0], spot[1] - 0.07, 0.0), 0.31, 0.07, GOLD, top=0.31, sides=12)
    return m.finish()


def crest_spots() -> list:
    out = []
    for k in range(5):
        a = math.pi * (0.9 - 0.8 * k / 4.0)
        r = OUTER + (0.62 if k == 2 else 0.38)
        out.append((math.cos(a) * r, SPRING + 0.1 + math.sin(a) * r))
    return out


def own_light(ob: object) -> object:
    """Its material is lit by star_gate.gd, not with the town's lamps (DayCycle's "Glow")."""
    ob.data.materials[0].name = "Crest"
    return ob


def crest(index: int) -> object:
    x, up = crest_spots()[index]
    m = Model("Crest%d" % index)
    size = 0.3 if index == 2 else 0.25
    m.ball((x, up + 0.06, 0.0), size, CRESTS[index], (1.0, 1.15, 1.0), 8, slot=GLOW, smooth=False)
    return own_light(m.finish())


def door() -> object:
    m = Model("Door", seed=3)
    m.arched_pane(0.0, -0.05, HALF * 2.0 + 0.06, SPRING + 0.1, -0.16, 0.16, "3b4871", sides=14)
    for z0, z1, s in ((0.16, 0.22, 1), (-0.22, -0.16, -1)):
        # The door is one sliding slab. Stop its joint at the setting on both faces.
        for bottom, top in ((.30, .88), (2.63, SPRING + HALF)):
            m.span((-.018, .018), (bottom, top), (z0, z1 + (.005 if s > 0 else 0)), STONE_DARK)
        m.span((-HALF, HALF), (0.0, 0.3), (z0, z1), "293856")
        # The carved ring and its star (kites, front and back).
        m.arch(0.0, 1.75, 0.78, 0.9, z0, z1, GOLD_DARK, sides=24, start=0.0, end=math.pi * 2.0 - 0.001)
        m.disc((0, 1.75, .155 if s > 0 else -.20), .79, .045, "1c2d52", 24)
        # Scattered glints on the slab, clear of the sliding edge.
        for x, y, r in ((.48, 2.83, .115), (.96, 2.45, .072), (.73, .64, .09)):
            for side in (-1, 1):
                mid = side * x
                m.plate([(mid-r,y), (mid,y+r*1.65), (mid+r,y), (mid,y-r*1.65)], z0, z1, "88d9db")
        ring = star(5, 0.72, 0.3)
        for i in range(0, 10, 2):
            tip, left, right = ring[i], ring[i - 1], ring[(i + 1) % 10]
            m.plate([(0.0, 1.75), (left[0], 1.75 + left[1]), (tip[0], 1.75 + tip[1]), (right[0], 1.75 + right[1])], z0, z1, "ffe185")
    return m.finish()


def floor() -> object:
    m = Model("Floor", seed=5)
    z = FLOOR_AT
    # A shallow round stone floor: a skirt into the ground, a ring of pale slabs, the night-blue middle, a gold star.
    m.cylinder((0.0, -0.5, z), FLOOR_RADIUS, 0.54, STONE_DARK, sides=40)
    for k in range(20):
        a0, a1 = 2 * math.pi * (k + 0.03) / 20, 2 * math.pi * (k + 0.97) / 20
        r0, r1 = 1.52, FLOOR_RADIUS - 0.04
        corners = [(math.sin(a) * r, 0.03, z + math.cos(a) * r) for a, r in ((a0, r0), (a0, r1), (a1, r1), (a1, r0))]
        m.quad_slab(corners, 0.03, STONE[k % 4])
    m.cylinder((0.0, 0.02, z), 1.5, 0.035, GOLD_DARK, sides=40)
    m.cylinder((0.0, 0.03, z), 1.42, 0.03, FLOOR_BLUE, sides=40)
    flat_star(m, (0.0, z), (0.058, 0.066), 1.0, 0.44, FLOOR_LIGHT)
    flat_star(m, (0.0, z), (0.062, 0.074), 0.62, 0.27, GOLD)
    # Two glints in each gap between the five lights.
    for k in range(10):
        a, r = math.tau * (k + .5) / 10, 1.16 if k % 2 else 1.25
        flat_star(m, (math.sin(a) * r, z + math.cos(a) * r), (0.06, 0.068), 0.085, 0.03, "dfe6ff", 4)
    # The way from the floor to the arch.
    for k in range(3):
        m.box((0.0, 0.0, 0.05 + k * 0.4), (2.3 - 0.1 * (k % 2), 0.12, 0.36), STONE[(k + 1) % 4], 0.03)
    return m.finish()


def mark(index: int) -> object:
    a = 2 * math.pi * index / 5
    m = Model("Mark%d" % index)
    at = (math.sin(a) * 1.18, FLOOR_AT - math.cos(a) * 1.18)
    m.cylinder((at[0], 0.055, at[1]), 0.2, 0.03, CRESTS[index], sides=16, slot=GLOW)
    return own_light(m.finish())


def main() -> None:
    import bpy
    a = args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obs = [arch(), door(), floor()] + [crest(k) for k in range(5)] + [mark(k) for k in range(5)]
    total = sum(tris(ob) for ob in obs)
    if total > BUDGET:
        raise SystemExit("star-gate: %d triangles, over its %d" % (total, BUDGET))
    export(obs, os.path.join(a.out, "star-gate.glb"), os.path.join(a.blend_dir, "star-gate.blend"))


main()
