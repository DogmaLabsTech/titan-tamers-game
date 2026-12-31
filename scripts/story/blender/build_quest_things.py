"""Builds what the secret quests put into the world, in headless Blender, into assets/story/quests/: the old stump with a door and
no handle, the four horn pipes before it, a titan's nest, its eggs (one warm, one gone gray), and the hood of the Hush.

Run from the repo root (never in a live Blender window):
  blender -b --factory-startup -P scripts/story/blender/build_quest_things.py -- --out assets/story/quests --blend-dir <scratch folder> \
      [--only stump,nest]

Godot's axes (x, up, south); a thing's front looks south (+z), but the hood's looks north (-z) as people's do, and its origin is the
middle of the head (PeopleLooks.HEADS), made for a head of size 1. Named parts the game moves or lights: the stump's "Door" (its hinge
is its origin) and "Lamp0" to "Lamp2", a pipe's "Glow", an egg's "Top" (its origin where it breaks).
QuestPipes.PLACES says where the pipes stand; scripts/story/quests/quest_thing.gd loads them all.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from hearth_kit import Model, args, colour, export, tris  # noqa: E402
from quest_kit import BARK, COPPER, COPPER_DARK, HOLE, HOOD, HOOD_DARK, MARK, MOSS, SCARF, VERDIGRIS, WOOD, WOOD_DARK, lerp, loft, own_origin  # noqa: E402

BUDGETS = {"stump": 5200, "pipe-0": 2400, "pipe-1": 2400, "pipe-2": 2400, "pipe-3": 2400, "nest": 3600, "egg-warm": 1500, "egg-gray": 1500,
           "hush-hood": 3400}
# ------------------------------------------------------------------ the stump
def stump() -> list:
    m = Model("Stump", seed=4)
    rng = random.Random(4)
    sides, levels = 44, 11
    roots = [0.35, 1.25, 2.35, 3.3, 4.25, 5.3]

    def radius(a: float, u: float) -> float:
        r = 0.86 - 0.1 * u + 0.05 * math.sin(3 * a + 0.6)
        flare = 0.0
        for k, root in enumerate(roots):
            off = abs(math.atan2(math.sin(a - root), math.cos(a - root)))
            flare = max(flare, math.exp(-(off / 0.27) ** 2) * (0.9 + 0.18 * math.sin(k * 2.2)))
        r += 0.5 * flare * (1.0 - u) ** 3.2 + 0.07 * (1.0 - u) ** 2
        return r + 0.028 * math.sin(a * 17 + 2.0 * math.sin(u * 3)) + 0.016 * math.sin(a * 29 + u * 5)

    def top(a: float) -> float:
        return 1.62 + 0.17 * math.sin(2 * a + 0.4) + 0.08 * math.sin(5 * a) + 0.05 * math.sin(11 * a + 1)

    def point(a: float, u: float) -> tuple:
        # The front (a = 0, south) is flat enough for the door.
        r = radius(a, u)
        return (math.sin(a) * r, u * top(a) - 0.06 * (1 - u), math.cos(a) * r)

    def bark(i, j, p):
        a = 2 * math.pi * j / sides
        k = 0.5 + 0.5 * math.sin(a * 17 + 2.0 * math.sin(i / levels * 3))
        base = lerp(BARK[2], BARK[1], k)
        low = min(1.0, p[1] / 0.35)
        moss = max(0.0, 1.0 - p[1] / (0.3 + 0.24 * math.sin(a * 5 + 1.0))) if math.sin(a * 5 + 1) > -0.4 else 0.0
        shade = 0.62 + 0.38 * low
        green = colour(MOSS[(j // 4) % 3])
        return tuple((base[c] * (1 - 0.75 * moss) + green[c] * 0.75 * moss) * shade for c in range(3))
    loft(m, [[point(2 * math.pi * j / sides, i / levels) for j in range(sides)] for i in range(levels + 1)], bark)
    # The rim and the hollow top: rings of the old tree, sunk a little.
    rings = [(1.0, 0.0), (0.9, 0.02), (0.86, -0.1), (0.5, -0.13), (0.0, -0.12)]

    def rim(i, j, p):
        return lerp(WOOD, WOOD_DARK, [0.35, 0.0, 0.75, 0.55, 0.9][i] + 0.25 * math.sin(j * 1.7))
    rows = []
    for share, down in rings:
        rows.append([(math.sin(a) * radius(a, 1.0) * share, top(a) * (share if share else 0) + 1.6 * (1 - share) + down, math.cos(a) * radius(a, 1.0) * share)
                     for a in (2 * math.pi * j / sides for j in range(sides))])
    loft(m, rows, rim)
    for k in range(9):
        a = rng.uniform(0.9, 5.4)
        m.ball((math.sin(a) * radius(a, 1.0) * 0.95, top(a) + 0.0, math.cos(a) * radius(a, 1.0) * 0.95), rng.uniform(0.13, 0.24), MOSS[k % 3],
               (1.4, 0.42, 1.3), 10, lumpy=0.2)
    # Shelf mushrooms up one side, and a sprig on top.
    for k, (a, up, r) in enumerate([(1.25, 0.72, 0.2), (1.45, 0.98, 0.15), (1.12, 1.16, 0.12)]):
        out = radius(a, up / 1.6)
        m.ball((math.sin(a) * out, up, math.cos(a) * out), r, ["e8b25c", "f0c878", "e09a4a"][k], (1.0, 0.34, 1.0), 12, floor=up - 0.03)
    # The doorway: a frame of root wood round a dark hole, and the three lamps' brackets over it.
    front = 0.93
    m.arched_pane(0.0, 0.0, 0.84, 0.66, front - 0.32, front - 0.02, HOLE, sides=12)
    m.arch(0.0, 0.66, 0.36, 0.5, front - 0.3, front + 0.07, WOOD_DARK, sides=14)
    for side in (-1, 1):
        m.box((side * 0.43, 0.31, front - 0.12), (0.14, 0.74, 0.38), WOOD_DARK, 0.03)
    m.box((0.0, 0.02, front + 0.02), (1.02, 0.1, 0.36), "8b8794", 0.03)
    body = m.finish()
    d = Model("Door", seed=5)
    planks = [-0.26, -0.09, 0.09, 0.26]
    for k, x in enumerate(planks):
        tall = 0.62 + math.sqrt(max(0.0, 0.345 ** 2 - x * x))
        d.box((x, 0.05 + tall / 2, front + 0.0), (0.165, tall, 0.07), [WOOD_DARK, WOOD, "b3854f", WOOD_DARK][k], 0.012)
    for up in (0.24, 0.72):
        d.box((0.0, up, front + 0.045), (0.6, 0.07, 0.03), "4a4654", 0.008)
    # The mark of the Hush, small and pale: a closed eye.
    for k in range(9):
        a0, a1 = math.pi * (0.12 + 0.76 * k / 9), math.pi * (0.12 + 0.76 * (k + 1) / 9)
        d.rod((math.cos(a0) * 0.12, 0.56 - math.sin(a0) * 0.09, front + 0.05), (math.cos(a1) * 0.12, 0.56 - math.sin(a1) * 0.09, front + 0.05), 0.013, MARK, 5)
    for a in (0.28, 0.5, 0.72):
        x, y = math.cos(math.pi * a), math.sin(math.pi * a)
        d.rod((x * 0.12, 0.56 - y * 0.09, front + 0.05), (x * 0.18, 0.56 - y * 0.145, front + 0.05), 0.012, MARK, 5)
    door = own_origin(d.finish(), (-0.35, 0.0, front - 0.02))
    lamps = []
    for k in range(3):
        a = math.pi * (0.72 - 0.22 * k)
        spot = (math.cos(a) * 0.62, 0.66 + math.sin(a) * 0.62, front + 0.02)
        lamp = Model("Lamp%d" % k)
        lamp.ball(spot, 0.075, "ffffff", detail=14)
        lamps.append(own_origin(lamp.finish(), spot))
        body_extra = Model("Cup%d" % k)
        body_extra.ring((spot[0], spot[1], spot[2]), 0.082, 0.02, "d9a441", 14, 6)
        lamps.append(body_extra.finish())
    return [body, door] + lamps


# ------------------------------------------------------------------ the pipes
def pipe(index: int) -> list:
    """A copper pipe out of the ground, bent forward into a horn; the lowest note is the tallest. Its colour is on the bell's lip,
    its throat and the shape it wears: a ring, a triangle, a leaf, a drop."""
    tall = [1.28, 1.12, 0.98, 0.84][index]
    thick = [0.105, 0.098, 0.09, 0.083][index]
    m = Model("Pipe", seed=index)
    g = Model("Glow", seed=index)
    sides = 16
    # The middle line: straight up, then round to the front.
    line = [(0.0, -0.1, 0.0), (0.0, tall * 0.35, 0.0), (0.0, tall - 0.2, 0.0)]
    bend = 0.2
    for k in range(1, 7):
        a = math.pi / 2 * 0.86 * k / 6
        line.append((0.0, tall - 0.2 + math.sin(a) * bend, bend - math.cos(a) * bend))
    end_a = math.pi / 2 * 0.86
    way = (0.0, math.cos(end_a), math.sin(end_a))
    last = line[-1]
    for k in range(1, 5):
        line.append((0.0, last[1] + way[1] * 0.075 * k, last[2] + way[2] * 0.075 * k))
    flare = [1.0] * 9 + [1.12, 1.45, 2.0, 2.75]

    def ring(k: int, r: float) -> list:
        p, q = line[max(0, k - 1)], line[min(len(line) - 1, k + 1)]
        d = (q[1] - p[1], q[2] - p[2])
        n = math.hypot(*d)
        up = (-d[1] / n, d[0] / n)  # across the line, in its plane (up, south)
        return [(math.cos(2 * math.pi * j / sides) * r, line[k][1] + math.sin(2 * math.pi * j / sides) * r * up[0],
                 line[k][2] + math.sin(2 * math.pi * j / sides) * r * up[1]) for j in range(sides)]

    def copper(i, j, p):
        k = 0.5 + 0.5 * math.sin(2 * math.pi * j / sides + 0.8)
        green = max(0.0, 0.8 - p[1] / 0.35) + 0.25 * max(0.0, math.sin(j * 1.9 + i * 2.3))
        a, b = lerp(COPPER_DARK, COPPER, 0.35 + 0.65 * k), colour(VERDIGRIS)
        return tuple(a[c] * (1 - 0.6 * min(1, green)) + b[c] * 0.6 * min(1, green) for c in range(3))
    loft(m, [ring(k, thick * flare[k]) for k in range(len(line))], copper)
    white = colour("ffffff")
    # The throat of the horn, seen from the front, and its lip.
    n = len(line) - 1
    loft(g, [ring(n, thick * 2.75), ring(n, thick * 2.5), ring(n - 1, thick * 1.7), ring(n - 2, thick * 1.0), ring(n - 3, thick * 0.4)],
         lambda i, j, p: tuple(c * [1.0, 0.95, 0.62, 0.35, 0.12][i] for c in white), flip=False)
    for up in (0.12, tall * 0.62):
        m.ring((0.0, up, 0.0), thick * 1.06, 0.022, "d9a441", 18, 6, axis="up")
    # Its plaque.
    z, y = thick + 0.012, tall * 0.4
    m.cylinder((0.0, y, thick - 0.03), 0.125, 0.045, "4a3527", sides=20, axis="south", smooth=False)
    shapes = [
        [(math.cos(2 * math.pi * k / 18) * 0.075, math.sin(2 * math.pi * k / 18) * 0.075) for k in range(18)],
        [(-0.085, -0.055), (0.085, -0.055), (0.0, 0.088)],
        [(0.0, -0.09), (0.05, -0.03), (0.055, 0.02), (0.035, 0.065), (0.0, 0.095), (-0.035, 0.065), (-0.055, 0.02), (-0.05, -0.03)],
        [(0.0, 0.1), (0.032, 0.035), (0.062, -0.015), (0.05, -0.062), (0.0, -0.085), (-0.05, -0.062), (-0.062, -0.015), (-0.032, 0.035)],
    ]
    g.plate([(x, y + u) for x, u in shapes[index]], z, z + 0.022, "ffffff")
    # Stones and moss where it comes out of the ground.
    rng = random.Random(40 + index)
    for k in range(6):
        a = 2 * math.pi * k / 6 + rng.uniform(-0.3, 0.3)
        m.ball((math.sin(a) * 0.17, 0.0, math.cos(a) * 0.17), rng.uniform(0.07, 0.11), ["8b8794", "a09ca8", MOSS[1]][k % 3], (1.2, 0.7, 1.0), 8, lumpy=0.2)
    return [m.finish(), g.finish()]


# ------------------------------------------------------------------ the nest and the eggs
def nest() -> list:
    m = Model("Nest", seed=9)
    rng = random.Random(9)
    straw = ["b48a52", "9a7340", "c9a468", "7d5c36", "a67f4a"]

    def bowl(i, j, p):
        return lerp("5d452b", "93703f", 0.2 + 0.2 * i + 0.2 * math.sin(j * 2.3))
    prof = [(0.0, 0.05), (0.26, 0.055), (0.4, 0.13), (0.47, 0.2), (0.56, 0.16), (0.63, 0.02)]
    loft(m, [[(math.sin(2 * math.pi * j / 26) * r, u + 0.012 * math.sin(j * 2.9), math.cos(2 * math.pi * j / 26) * r) for j in range(26)] for r, u in reversed(prof)], bowl)
    for k in range(120):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.42, 0.6)
        span = rng.uniform(0.28, 0.55)
        up = 0.2 - 1.1 * (r - 0.48) ** 2 * 9 + rng.uniform(-0.04, 0.05)
        b = a + span / r * (1 if k % 2 else -1)
        r2 = r + rng.uniform(-0.06, 0.09)
        m.rod((math.sin(a) * r, max(0.03, up), math.cos(a) * r), (math.sin(b) * r2, max(0.03, up + rng.uniform(-0.07, 0.07)), math.cos(b) * r2),
              rng.uniform(0.008, 0.017), straw[k % 5], 4)
    for k in range(9):
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.5, 0.64)
        m.ball((math.sin(a) * r, 0.07, math.cos(a) * r), rng.uniform(0.07, 0.12), MOSS[k % 3], (1.3, 0.55, 1.2), 8, lumpy=0.2)
    m.leaf_fan((0.52, 0.1, 0.18), 4, 0.26, 0.09, "7fae4c", seed=3, rise=0.45)
    m.leaf_fan((-0.5, 0.1, -0.2), 4, 0.24, 0.09, "93bf5a", seed=5, rise=0.45)
    return [m.finish()]


def egg(gray: bool) -> list:
    """Two halves of a shell that meet in a zigzag, each with an inside, so it can open."""
    tall, wide, sides = 0.36, 0.135, 26
    spots = [(0.5, 0.35, 0.3), (2.1, 0.62, 0.24), (3.6, 0.42, 0.33), (5.0, 0.66, 0.26), (1.3, 0.82, 0.2), (4.3, 0.2, 0.28), (5.9, 0.4, 0.2), (2.9, 0.16, 0.24)]

    def shell(a: float, u: float, less: float = 1.0) -> tuple:
        y = u * tall
        r = wide * math.sin(math.pi * u ** 0.82) ** 0.72 * less if 0 < u < 1 else 0.0
        return (math.sin(a) * r, tall / 2 + (y - tall / 2) * less, math.cos(a) * r)

    def skin(a: float, u: float) -> tuple:
        near = 0.0
        for sa, su, size in spots:
            off = math.hypot(math.atan2(math.sin(a - sa), math.cos(a - sa)) * math.sin(math.pi * u) * 0.9, (u - su) * 1.9)
            near = max(near, 1.0 if off < size else 0.0)
        if gray:
            drip = 1.0 if u > 0.62 + 0.13 * math.sin(a * 4) + 0.06 * math.sin(a * 7) else 0.0
            return lerp("8e8c96", "6d6b78", near * 0.55) if not drip else lerp("b9b6c6", "a5a2b4", near)
        glow = lerp("f4ecc8", "fff8de", u)
        return colour("7fb84e") if near else glow

    def cut(j: int) -> float:
        return 0.56 + (0.045 if j % 2 else -0.045)

    parts = []
    for name, share in (("Bottom", (0.0, None)), ("Top", (None, 1.0))):
        m = Model(name)
        for less, flip in ((1.0, False), (0.93, True)):
            rows = []
            steps = 8 if less == 1.0 else 4
            for i in range(steps + 1):
                row = []
                for j in range(sides):
                    lo, hi = (share[0], cut(j)) if name == "Bottom" else (cut(j), share[1])
                    u = lo + (hi - lo) * i / steps
                    row.append((2 * math.pi * j / sides, u))
                rows.append(row)
            inside = colour("77747f") if gray else colour("fff1cf")
            loft(m, [[shell(a, u, less) for a, u in row] for row in rows],
                 (lambda i, j, p, rows=rows: skin(*rows[i][j])) if less == 1.0 else (lambda i, j, p: inside), flip=flip)
        ob = m.finish()
        parts.append(own_origin(ob, (0.0, 0.56 * tall, 0.0)) if name == "Top" else ob)
    return parts


# ------------------------------------------------------------------ the hood of the Hush
def hood() -> list:
    m = Model("Hood", seed=2)
    around, deep = 34, 12
    rx, ry, rz = 0.186, 0.226, 0.206

    def cloth(b: float, g: float, less: float = 1.0) -> tuple:
        """`b` from the opening (front) to the back, `g` round it."""
        x, y, z = math.sin(b) * math.cos(g) * rx, math.sin(b) * math.sin(g) * ry, -math.cos(b) * rz
        back = max(0.0, (b - 1.9) / 1.2)
        # A soft point behind, hanging a little, and folds that run back from the face.
        z += 0.1 * back ** 2
        y -= 0.05 * back ** 2
        fold = 1.0 + 0.022 * math.sin(g * 7 + 1.2) * math.sin(b) * (0.3 + back)
        return (x * fold * less, (y * fold + 0.012) * less, z * less + 0.004)
    b0, b1 = 0.86, math.pi
    rows = [[cloth(b0 + (b1 - b0) * i / deep, 2 * math.pi * j / around) for j in range(around)] for i in range(deep + 1)]
    loft(m, rows, lambda i, j, p: lerp(HOOD_DARK, HOOD, 0.55 + 0.45 * math.sin(j * 7 * 2 * math.pi / around + 1.2) * 0.35 + 0.28 * (p[1] / ry) + 0.12), flip=False)
    inner = [[cloth(b0 + (3.08 - b0) * i / 6, 2 * math.pi * j / around, 0.955) for j in range(around)] for i in range(7)]
    loft(m, inner, lambda i, j, p: colour(HOOD_DARK), flip=True)
    rim = [cloth(b0, 2 * math.pi * j / around) for j in range(around)]
    for j in range(around):
        m.rod(rim[j], rim[(j + 1) % around], 0.0125, "7a7694", 6)
    # The cowl on the shoulders.
    prof = [(0.13, -0.17), (0.17, -0.2), (0.215, -0.262), (0.232, -0.33), (0.222, -0.338), (0.2, -0.3)]

    def cowl(i, j, p):
        return lerp(HOOD_DARK, HOOD, 0.45 + 0.4 * math.sin(j * 1.5) * 0.4 + 0.3 * (1 - i / 5))
    loft(m, [[(math.sin(2 * math.pi * j / 32) * r * (1 + 0.035 * math.sin(j * 1.5)) * 1.04, u - 0.012 * math.sin(j * 1.5 + 0.7),
               math.cos(2 * math.pi * j / 32) * r * (1 + 0.035 * math.sin(j * 1.5)) * 0.9) for j in range(32)] for r, u in prof], cowl, flip=True)
    # The scarf over the mouth, up to the nose, with their mark on it.
    span, steps = 1.42, 22
    prof = [(0.136, -0.045), (0.156, -0.062), (0.163, -0.1), (0.156, -0.15), (0.135, -0.19), (0.11, -0.205)]

    def wrap(i, j):
        a = -span + 2 * span * j / steps
        r, u = prof[i]
        crease = 1 + 0.012 * math.sin(a * 6 + i * 1.9)
        return (math.sin(a) * r * crease * 0.98, u + 0.02 * (1 - math.cos(a)) + 0.004 * math.sin(a * 5 + i), -math.cos(a) * (r + 0.012) * crease)
    loft(m, [[wrap(i, j) for j in range(steps + 1)] for i in range(len(prof))],
         lambda i, j, p: lerp("262433", SCARF, 0.5 + 0.5 * math.sin(j * 0.9 + i * 1.3) * 0.5 + 0.25), closed=False, flip=False)

    def on_scarf(x: float, u: float) -> tuple:
        a = math.asin(max(-1.0, min(1.0, x / 0.163)))
        return (x, u, -math.cos(a) * 0.1775 - 0.004)
    lid = [(math.cos(math.pi * k / 10 * 0.8 + math.pi * 0.1) * 0.052, -0.095 - math.sin(math.pi * k / 10 * 0.8 + math.pi * 0.1) * 0.026) for k in range(11)]
    for p, q in zip(lid, lid[1:]):
        m.rod(on_scarf(*p), on_scarf(*q), 0.0062, MARK, 6)
    for k in (2, 5, 8):
        x, u = lid[k]
        m.rod(on_scarf(x, u), on_scarf(x * 1.42, u - 0.021), 0.0056, MARK, 6)
    return [m.finish()]


THINGS = {"stump": stump, "nest": nest, "egg-warm": lambda: egg(False), "egg-gray": lambda: egg(True), "hush-hood": hood,
          **{"pipe-%d" % k: (lambda k=k: pipe(k)) for k in range(4)}}


def main() -> None:
    a = args()
    for name in (a.only.split(",") if a.only else THINGS):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obs = THINGS[name]()
        total = sum(tris(ob) for ob in obs)
        print("%s: %d triangles" % (name, total))
        if total > BUDGETS[name]:
            raise SystemExit("%s: %d triangles, over its %d" % (name, total, BUDGETS[name]))
        export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))


main()
