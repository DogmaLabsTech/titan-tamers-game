"""More of Galecrest's props: Windy Pass's storm hut, storm glass, trail
lanterns, lightning rods, footbridge, map board and undergrowth, and the car park's cars and planters.
build_props.py adds BUILDERS below to its own, so they are built and joined into sets the same way.
"""

import math
import random

import mathutils as mu
from bkit import C, Part, at

INK = C("1d1d22")
CHALK = C("f4f1ea")
BRASS = C("e8b03a")
COPPER = C("b8683a")
WEST_BLUE = C("2a569c")
EAST_RED = C("c03a28")
WOOD = C("8a5a36")
WOOD_DARK = C("5a3a26")
STEEL = C("8a929c")
IRON = C("2a2a30")
GLASS = C("ffb03c")
CYAN = C("12c4ff")
VIOLET = C("9a3cff")
ROCK = C("6a6258")
FLAT = mu.Matrix.Rotation(math.pi / 2, 4, "X")


def body(m: Part) -> list:
    return [m.mesh("Body")]


def blade(m: Part, x: float, z: float, lean: float, turn: float, h: float, r: float, colour: tuple) -> None:
    """One grass blade: an open three-sided spike leaning over (3 triangles)."""
    spin = mu.Matrix.Translation(at(x, 0.0, z)) @ mu.Matrix.Rotation(turn, 4, "Z") @ mu.Matrix.Rotation(lean, 4, "X")
    import bmesh
    bm = bmesh.new()
    ring = [bm.verts.new((r * math.cos(k * 2.0944), r * math.sin(k * 2.0944), 0.0)) for k in range(3)]
    tip = bm.verts.new((0.0, 0.0, h))
    for k in range(3):
        bm.faces.new((ring[k], ring[(k + 1) % 3], tip))
    m.add(bm, colour, False, spin)


def tuft(colours: tuple, seed: int, n: int = 9, h: float = 0.5) -> list:
    rng = random.Random(seed)
    m = Part()
    for k in range(n):
        a = k * 6.283 / n + rng.uniform(-0.3, 0.3)
        blade(m, math.cos(a) * 0.12, math.sin(a) * 0.12, rng.uniform(0.2, 0.75), rng.uniform(0, 6.28), h * rng.uniform(0.7, 1.25), 0.05,
              colours[k % len(colours)])
    return body(m)


def fern() -> list:
    m = Part()
    for k in range(7):
        a = k * 0.897
        out = (math.cos(a) * 0.55, 0.3, math.sin(a) * 0.55)
        mid = (math.cos(a) * 0.28, 0.38, math.sin(a) * 0.28)
        if k % 2:  # every other frond is one straight leaf, to keep the triangles down
            m.beam((0, 0.05, 0), (math.cos(a) * 0.42, 0.42, math.sin(a) * 0.42), 0.13, 0.02, C("3f7a34"))
            continue
        m.beam((0, 0.05, 0), mid, 0.16, 0.02, C("2f6630"))
        m.beam(mid, out, 0.1, 0.02, C("5a9440"))
    return body(m)


def shrub(colours: tuple, seed: int) -> list:
    """A low bush of two lumps, with berries or blooms of the last colour."""
    rng = random.Random(seed)
    m = Part()
    for k in range(2):
        a = k * 2.8 + rng.uniform(-0.4, 0.4)
        m.ball((math.cos(a) * 0.32, 0.51 + 0.06 * k, math.sin(a) * 0.28), rng.uniform(0.5, 0.58), colours[k % 2], sq=(1.1, 0.85, 1.1), seg=5, lumpy=0.16)
    for k in range(5):
        a = rng.uniform(0, 6.28)
        m.nub((math.cos(a) * 0.6, rng.uniform(0.45, 0.85), math.sin(a) * 0.56), 0.09, colours[2])
    return body(m)


def reeds() -> list:
    rng = random.Random(71)
    m = Part()
    for k in range(9):
        blade(m, rng.uniform(-0.4, 0.4), rng.uniform(-0.25, 0.25), rng.uniform(0.0, 0.3), rng.uniform(0, 6.28), rng.uniform(0.7, 1.25), 0.04,
              C("6a8a3a") if k % 3 else C("a89a4a"))
    for k in range(3):
        x, z = rng.uniform(-0.35, 0.35), rng.uniform(-0.2, 0.2)
        m.rod((x, 0, z), (x, 1.15, z), 0.015, C("7a8a42"))
        m.cyl((x, 1.2, z), 0.05, 0.26, C("6a3f22"), seg=4)
    return body(m)


def storm_glass(seed: int, size: float) -> list:
    """Storm glass: where lightning struck the ridge, the ground fused into a spray of blue and violet
    crystals on black rock. It glows at night (each colour its own Glow material)."""
    rng = random.Random(seed)
    m = Part()
    for k in range(5):
        a = k * 1.257
        m.nub((math.cos(a) * 0.4 * size, 0.15 * size, math.sin(a) * 0.36 * size), 0.26 * size, C("35303a") if k % 2 else C("4a4450"), sq=(1.2, 0.7, 1.0))
    for k in range(7):
        a = k * 0.9 + rng.uniform(-0.2, 0.2)
        lean = 0.0 if k == 0 else rng.uniform(0.25, 0.6)
        h = size * (1.25 if k == 0 else rng.uniform(0.45, 0.85))
        r = size * (0.17 if k == 0 else rng.uniform(0.08, 0.13))
        spin = mu.Matrix.Translation(at(math.cos(a) * 0.16 * size * (k > 0), 0.05 * size * (k > 0), math.sin(a) * 0.16 * size * (k > 0))) @ \
            mu.Matrix.Rotation(-a + math.pi / 2, 4, "Z") @ mu.Matrix.Rotation(lean, 4, "X")
        import bmesh
        bm = bmesh.new()
        low = [bm.verts.new((r * math.cos(j * 1.2566), r * math.sin(j * 1.2566), 0.0)) for j in range(5)]
        high = [bm.verts.new((r * 1.1 * math.cos(j * 1.2566), r * 1.1 * math.sin(j * 1.2566), h * 0.72)) for j in range(5)]
        tip = bm.verts.new((r * 0.2, 0.0, h))
        for j in range(5):
            n = (j + 1) % 5
            bm.faces.new((low[j], low[n], high[n], high[j]))
            bm.faces.new((high[j], high[n], tip))
        m.add(bm, CYAN if k % 3 else VIOLET, True, spin)
    return body(m)


def trail_lantern() -> list:
    """A crooked post with a storm lantern hung from its arm."""
    m = Part()
    m.bar((0, 0, 0), (0.05, 1.75, 0), 0.06, WOOD_DARK, sides=5)
    m.beam((-0.05, 1.68, 0), (0.55, 1.74, 0), 0.07, 0.07, WOOD_DARK)
    m.rod((0.05, 1.35, 0), (0.35, 1.68, 0), 0.03, WOOD)
    m.rod((0.48, 1.7, 0), (0.48, 1.55, 0), 0.012, IRON)
    m.cyl((0.48, 1.52, 0), 0.13, 0.08, COPPER, r2=0.04, seg=6)
    m.cyl((0.48, 1.37, 0), 0.09, 0.22, C("ffb43c"), seg=6, glow=True)
    m.cyl((0.48, 1.24, 0), 0.12, 0.05, COPPER, seg=6)
    for k in range(3):
        m.nub((math.cos(k * 2.1) * 0.16, 0.1, math.sin(k * 2.1) * 0.16), 0.13, ROCK)
    return body(m)


def lightning_rod() -> list:
    """A storm catcher: a copper rod on a stone foot, two blue glass balls, a brass arrow."""
    m = Part()
    m.cyl((0, 0.2, 0), 0.34, 0.4, ROCK, r2=0.26, seg=7)
    m.cyl((0, 1.75, 0), 0.045, 2.8, COPPER, r2=0.025, seg=6)
    m.cyl((0, 3.35, 0), 0.05, 0.5, BRASS, r2=0.0, seg=6)
    for y in (1.5, 2.6):
        m.cyl((0, y - 0.16, 0), 0.1, 0.05, BRASS, seg=6)
        m.ball((0, y, 0), 0.16, CYAN, seg=6, glow=True)
    m.beam((-0.5, 2.95, 0), (0.45, 2.95, 0), 0.03, 0.03, IRON)
    m.prism_at([(0.0, -0.13), (0.3, 0.0), (0.0, 0.13)], 0.03, BRASS, (0.4, 2.95, 0))
    m.prism_at([(0.0, 0.0), (-0.22, 0.16), (-0.1, 0.0), (-0.22, -0.16)], 0.03, EAST_RED, (-0.35, 2.95, 0))
    # The earth wire, coiled at the foot.
    m.rod((0.03, 2.2, 0.05), (0.3, 0.38, 0.12), 0.012, COPPER)
    return body(m)


def foot_bridge() -> list:
    """Planks over the rill, flat enough to walk over without a step: 3 m wide, 1.9 m along the path."""
    rng = random.Random(73)
    m = Part()
    for k in range(8):
        z = -0.84 + k * 0.24
        m.box((rng.uniform(-0.06, 0.06), 0.045, z), (3.0, 0.05, 0.21), (WOOD, C("7a4e2e"), C("9a6a42"))[k % 3], turn=rng.uniform(-0.02, 0.02))
    for sx in (-1, 1):
        m.bar((sx * 1.52, 0.1, -1.05), (sx * 1.52, 0.1, 1.05), 0.1, WOOD_DARK, sides=6)
        for z in (-0.95, 0.95):
            m.box((sx * 1.52, 0.4, z), (0.11, 0.8, 0.11), WOOD_DARK)
            m.box((sx * 1.52, 0.82, z), (0.16, 0.05, 0.16), EAST_RED if sx > 0 else WEST_BLUE)
        for a, b in (((-0.95, 0.72), (0.0, 0.56)), ((0.0, 0.56), (0.95, 0.72))):
            m.rod((sx * 1.52, a[1], a[0]), (sx * 1.52, b[1], b[0]), 0.03, C("c8ac78"))
    return body(m)


def map_board() -> list:
    """The trail map under its own little roof: the ridge, the path, the spring, a red "here" dot."""
    m = Part()
    for sx in (-1, 1):
        m.box((sx * 0.8, 0.95, 0), (0.12, 1.9, 0.12), WOOD_DARK)
    tilt = 0.45
    plane = mu.Matrix.Translation(at(0, 1.15, 0.05)) @ mu.Matrix.Rotation(-tilt, 4, "X")
    m.board((0, 1.15, 0.05), 1.6, 1.0, C("e2d3a4"), "", INK, 0.2, depth=0.06, frame=WOOD, tilt=tilt)

    def patch(outline, colour, lift):
        import bmesh
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((x, 0.0, y)) for x, y in outline])
        m.add(bm, colour, False, plane @ mu.Matrix.Translation((0, -0.032 - lift, 0)), recalc=False)

    patch([(-0.72, -0.42), (0.72, -0.42), (0.72, 0.12), (0.4, 0.3), (0.1, 0.16), (-0.3, 0.36), (-0.72, 0.14)], C("6f9a4a"), 0.002)
    patch([(-0.06, -0.42), (0.08, -0.42), (0.1, -0.1), (-0.06, 0.18), (-0.14, 0.16), (-0.02, -0.1)], C("c89a5a"), 0.004)
    patch([(-0.56, -0.1), (-0.36, -0.14), (-0.3, 0.02), (-0.46, 0.08)], C("3f8ac0"), 0.004)
    patch([(0.36, -0.2), (0.44, -0.28), (0.52, -0.2), (0.44, -0.12)], EAST_RED, 0.006)
    m.words("TRAILS", plane @ mu.Matrix.Translation((0.25, -0.036, 0.4)), 0.17, INK, 0.8)
    m.prism_at([(-1.1, 0.0), (0.0, 0.42), (1.1, 0.0), (1.1, -0.08), (0.0, 0.33), (-1.1, -0.08)], 0.8, C("2f6a78"), (0, 1.9, -0.1))
    return body(m)


def log_bench() -> list:
    m = Part()
    m.bar((-0.85, 0.42, 0), (0.85, 0.42, 0), 0.2, C("5e4a38"), sides=8)
    m.box((0, 0.58, 0), (1.66, 0.04, 0.34), C("9a8468"))
    for sx in (-1, 1):
        m.cyl((sx * 0.55, 0.15, 0), 0.2, 0.3, WOOD_DARK, seg=7)
        m.cyl((sx * 0.853, 0.42, 0), 0.15, 0.01, C("d8b07a"), seg=7, m=mu.Matrix.Rotation(math.pi / 2, 4, "Y"))
    return body(m)


def mushroom_stump() -> list:
    rng = random.Random(74)
    m = Part()
    m.cyl((0, 0.25, 0), 0.42, 0.5, C("5f4630"), r2=0.36, seg=8)
    m.cyl((0, 0.505, 0), 0.34, 0.02, C("d0a56c"), seg=9)
    m.cyl((0, 0.518, 0), 0.18, 0.01, C("a87c48"), seg=8)
    for k in range(5):
        a = k * 1.256
        m.beam((math.cos(a) * 0.3, 0.12, math.sin(a) * 0.3), (math.cos(a) * 0.7, 0.02, math.sin(a) * 0.7), 0.14, 0.12, C("523a28"))
    for k in range(6):
        a = rng.uniform(0, 6.28)
        r, h = rng.uniform(0.45, 0.8), rng.uniform(0.12, 0.26)
        x, z = math.cos(a) * r, math.sin(a) * r
        m.cyl((x, h / 2, z), 0.035, h, C("efe4cc"), seg=3)
        m.cyl((x, h + 0.04, z), 0.12, 0.1, C("d8562e") if k % 2 else C("e89a3a"), r2=0.02, seg=5)
    return body(m)


def storm_hut() -> list:
    """The storm watch hut: weatherboard in slate teal on a stone foot, a ribbed tin roof in rust and blue, a
    porch on two posts with a lamp, a yellow door with a bolt, a shuttered window, a radar dish, a wind
    sock, a rain barrel and a lightning rod. 2.9 m wide, its door to +z."""
    m = Part()
    wall, dark, trim = C("3f6f78"), C("335b64"), C("e2d3a4")
    m.box((0, 0.12, 0), (2.7, 0.24, 2.3), ROCK)
    m.box((0, 1.2, -0.15), (2.5, 2.0, 1.8), wall)
    for k in range(6):
        m.box((0, 0.4 + k * 0.32, -0.15), (2.54, 0.04, 1.84), dark)
    for sx in (-1, 1):
        for sz in (-1.05, 0.75):
            m.box((sx * 1.24, 1.2, sz), (0.14, 2.0, 0.14), trim)
    # The roof: two slopes with ribs, over the porch too.
    for sx, tone in ((-1, C("8a5038")), (1, C("965a40"))):
        m.beam((sx * 1.62, 2.12, 0.1), (0.0, 3.0, 0.1), 2.75, 0.07, tone)
        for k in range(6):
            z = -1.15 + k * 0.5
            m.beam((sx * 1.64, 2.18, z), (0.0, 3.06, z), 0.05, 0.05, C("7a3c22") if k % 2 else C("3f6f9a"))
    m.box((0, 3.04, 0.1), (0.2, 0.08, 2.8), C("7a3c22"))
    m.prism_at([(-1.2, 0.0), (1.2, 0.0), (0.0, 0.68)], 0.06, wall, (0, 2.2, 0.72))
    # The porch.
    m.box((0, 0.15, 1.15), (2.6, 0.1, 0.8), WOOD)
    for sx in (-1, 1):
        m.box((sx * 1.2, 1.15, 1.42), (0.1, 2.0, 0.1), trim)
        m.rod((sx * 1.2, 0.75, 1.42), (sx * 0.55, 0.75, 1.42), 0.03, trim)
    m.box((0, 1.1, 0.77), (0.8, 1.75, 0.05), C("e8b03a"))
    m.prism_at([(0.08, 0.36), (-0.2, -0.04), (-0.02, -0.02), (-0.1, -0.38), (0.2, 0.08), (0.02, 0.06)], 0.03, INK, (0, 1.35, 0.81))
    m.box((0.85, 1.3, 0.77), (0.5, 0.5, 0.05), trim)
    m.box((0.85, 1.3, 0.8), (0.4, 0.4, 0.03), GLASS, glow=True)
    m.box((0.85, 1.3, 0.82), (0.04, 0.4, 0.02), trim)
    m.box((0.85, 1.3, 0.82), (0.4, 0.04, 0.02), trim)
    m.cyl((-0.85, 1.95, 1.2), 0.08, 0.18, C("ffb43c"), seg=6, glow=True)
    m.board((0, 2.5, 1.5), 1.9, 0.42, C("e8b03a"), "STORM WATCH", INK, 0.24, depth=0.05, frame=INK, tilt=0.5)
    # On the roof: the radar dish with its blue eye, the sock, the aerial.
    m.bar((-0.75, 2.55, -0.5), (-0.75, 3.35, -0.5), 0.05, STEEL, sides=5)
    dish = mu.Matrix.Rotation(-0.9, 4, "X")
    m.cyl((-0.75, 3.5, -0.4), 0.16, 0.26, C("d8dce0"), r2=0.55, seg=10, m=dish)
    m.ball((-0.75, 3.78, -0.05), 0.1, CYAN, seg=6, glow=True)
    m.bar((0.9, 2.5, -0.7), (0.9, 4.3, -0.7), 0.035, STEEL, sides=5)
    for k, tone in enumerate((C("f07a2a"), CHALK, C("f07a2a"), CHALK)):
        m.cyl((1.05 + k * 0.2, 4.15 - k * 0.03, -0.7), 0.15 - k * 0.025, 0.2, tone, r2=0.125 - k * 0.025, seg=7, m=mu.Matrix.Rotation(math.pi / 2, 4, "Y"))
    # The rain barrel, a crate and a pair of boots.
    m.cyl((1.15, 0.62, 1.05), 0.24, 0.75, C("6a4630"), seg=9)
    for y in (0.4, 0.82):
        m.cyl((1.15, y, 1.05), 0.255, 0.05, IRON, seg=9)
    m.box((-1.0, 0.4, 1.05), (0.42, 0.4, 0.42), C("a8743f"))
    for x in (-0.55, -0.42):
        m.box((x, 0.32, 1.1), (0.1, 0.24, 0.12), EAST_RED)
    return body(m)


# ------------------------------------------------------------------ the car park
def car(colour: tuple, kind: str) -> list:
    """A parked car, 2.6 m long, nose to -z (north): wheels, bumpers, glass, lamps; "wagon" has a guitar case
    and a blanket on its roof rack, "pickup" hay in its bed."""
    m = Part()
    dark = tuple(c * 0.72 for c in colour)
    m.box((0, 0.48, 0), (1.3, 0.42, 2.6), colour, bevel=0.07)
    m.box((0, 0.3, 0), (1.34, 0.12, 2.5), dark)
    for sz in (-1, 1):
        m.box((0, 0.38, sz * 1.32), (1.26, 0.14, 0.08), C("c8ccd2"))
        for sx in (-1, 1):
            m.cyl((sx * 0.62, 0.26, sz * 0.82), 0.26, 0.2, INK, seg=9, m=mu.Matrix.Rotation(math.pi / 2, 4, "Y"))
            m.cyl((sx * 0.73, 0.26, sz * 0.82), 0.13, 0.02, C("d8dce0"), seg=7, m=mu.Matrix.Rotation(math.pi / 2, 4, "Y"))
            m.box((sx * 0.45, 0.55, sz * 1.31), (0.26, 0.14, 0.04), C("fff2c8") if sz < 0 else C("a8201c"))
    glass = C("2c3f52")
    if kind == "pickup":
        z0, long = -0.15, 0.95
        m.box((0, 0.72, 0.8), (1.16, 0.1, 0.96), C("3a3a42"))
        for sx in (-1, 1):
            m.box((sx * 0.6, 0.78, 0.8), (0.1, 0.2, 1.0), colour)
        m.box((0, 0.78, 1.26), (1.3, 0.2, 0.08), colour)
        m.box((-0.15, 0.95, 0.75), (0.75, 0.4, 0.45), C("d8b45a"))
        m.box((0.2, 0.92, 1.05), (0.6, 0.3, 0.3), C("c8a04a"), turn=0.3)
    else:
        z0, long = (0.35, 1.65) if kind == "wagon" else (0.12, 1.3)
    m.box((0, 0.87, z0), (1.12, 0.4, long), glass)
    m.box((0, 1.1, z0), (1.14, 0.08, long - 0.12), colour)
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((sx * 0.55, 0.88, z0 + sz * (long / 2 - 0.05)), (0.08, 0.4, 0.1), colour)
        m.box((sx * 0.57, 0.88, z0), (0.04, 0.4, 0.07), colour)
    if kind == "wagon":
        for dz in (-0.45, 0.45):
            m.box((0, 1.18, z0 + dz), (1.1, 0.05, 0.05), STEEL)
        m.box((-0.2, 1.27, z0 - 0.1), (0.34, 0.14, 0.95), INK)
        m.cyl((-0.2, 1.27, z0 + 0.35), 0.28, 0.14, INK, seg=9)
        m.box((0.3, 1.26, z0), (0.3, 0.14, 0.8), C("e8b03a"))
    elif kind == "racer":
        m.box((0, 1.15, z0), (0.36, 0.02, long - 0.1), CHALK)
        m.box((0, 0.7, -0.85), (0.36, 0.02, 0.8), CHALK)
        m.box((0, 1.0, 1.2), (1.2, 0.05, 0.28), INK)
        m.flat_words("7", (0, 1.17, z0), 0.55, INK, 0.4)
    return body(m)


def state_planter(box: tuple, petals: tuple, seed: int) -> list:
    """A long trough of flowers in one state's colours."""
    rng = random.Random(seed)
    m = Part()
    m.box((0, 0.22, 0), (2.0, 0.44, 0.6), box)
    m.box((0, 0.46, 0), (2.08, 0.06, 0.68), C("cbbd98"))
    m.box((0, 0.47, 0), (1.9, 0.06, 0.5), C("3a2a20"))
    for k in range(14):
        x, z = -0.88 + k * 0.135, rng.uniform(-0.16, 0.16)
        m.nub((x, 0.56, z), 0.15, C("3f7a34") if k % 2 else C("559040"))
        m.nub((x + 0.04, 0.72 + rng.uniform(0, 0.1), z), 0.11, petals[k % len(petals)], sq=(1.0, 0.6, 1.0))
    return body(m)


def banner(colour: tuple, word: str) -> list:
    """A street banner on an iron pole: the state's colour, its letters, a brass star."""
    m = Part()
    m.cyl((0, 0.1, 0), 0.16, 0.2, IRON, seg=7)
    m.cyl((0, 1.6, 0), 0.04, 3.1, IRON, seg=5)
    m.ball((0, 3.2, 0), 0.09, BRASS, seg=6)
    side = 1.0
    m.rod((0, 3.0, 0), (side * 0.75, 3.0, 0), 0.025, IRON)
    tilt = 0.3
    plane = mu.Matrix.Translation(at(side * 0.42, 2.35, 0)) @ mu.Matrix.Rotation(-tilt, 4, "X")
    m.board((side * 0.42, 2.35, 0), 0.62, 1.2, colour, "", CHALK, 0.3, depth=0.03, frame=None, tilt=tilt)
    m.words(word, plane @ mu.Matrix.Translation((0, -0.02, 0.22)), 0.42, CHALK, 0.54)
    m.words("\u2605", plane @ mu.Matrix.Translation((0, -0.02, -0.28)), 0.4, BRASS, 0.5)
    return body(m)


def park_sign() -> list:
    m = Part()
    m.cyl((0, 0.8, 0), 0.04, 1.6, STEEL, seg=6)
    m.board((0, 1.55, 0.04), 0.8, 0.8, WEST_BLUE, "P", CHALK, 0.6, depth=0.05, frame=CHALK, tilt=0.5)
    return body(m)


GREENS = (C("3f7030"), C("5a8c3a"), C("78a044"))
BUILDERS = {
    "storm-hut": storm_hut, "tuft-green": lambda: tuft(GREENS, 81), "tuft-gold": lambda: tuft((C("b8963a"), C("d0b050"), C("8a8a3a")), 82, 9, 0.62),
    "fern": fern, "shrub-berry": lambda: shrub((C("2a5228"), C("3a692e"), C("a82a26")), 83),
    "shrub-azalea": lambda: shrub((C("35602c"), C("467434"), C("d8682c")), 84), "reeds": reeds,
    "storm-glass-big": lambda: storm_glass(85, 1.25), "storm-glass-small": lambda: storm_glass(86, 0.75),
    "trail-lantern": trail_lantern, "lightning-rod": lightning_rod, "foot-bridge": foot_bridge, "map-board": map_board,
    "log-bench": log_bench, "mushroom-stump": mushroom_stump,
    "car-red": lambda: car(C("b83226"), "racer"), "car-blue": lambda: car(C("2f5f9e"), "sedan"), "car-mint": lambda: car(C("5aa08c"), "wagon"),
    "car-gold": lambda: car(C("d09a30"), "pickup"), "car-cream": lambda: car(C("cdbd98"), "sedan"),
    "planter-west": lambda: state_planter(C("2a4678"), (C("5a86e0"), C("e8e4f0"), C("3a5ac0")), 87),
    "planter-east": lambda: state_planter(C("8a3426"), (C("e8452e"), C("f2b83a"), C("e8e0d0")), 88),
    "banner-west": lambda: banner(WEST_BLUE, "W"), "banner-east": lambda: banner(EAST_RED, "E"), "park-sign": park_sign,
}
