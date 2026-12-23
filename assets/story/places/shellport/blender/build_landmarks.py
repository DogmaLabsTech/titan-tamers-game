"""Builds Shellport's landmarks and scene pieces into
assets/story/places/shellport/landmarks/.

Run from the repo root in headless Blender:
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/shellport/blender/build_landmarks.py -- \
      --out assets/story/places/shellport [--only covered-bridge,mill-wheel] [--blend-dir <scratch>]

Each is a landmark in place.gd ("landmarks": drawn with its own materials, a draw call per mesh and material,
its "Glow" lit at night). Origins: a model named for one thing has its origin at its foot (the spot
place.gd gives it); the scene pieces that hold many things at once (town-edges, town-dressing,
gorge-cliffs, gorge-dressing, valley) are made in the place's own metres (origin at the place's
middle, x east, +z south) and stand at (0, 0), so a whole screenful of small things costs few draw
calls; the long ones are cut into stretches (`parts` and `stretches`, at the end), so a view draws only those it sees. What blocks the tamer is not in the model: place.gd gives each landmark its box, and the
small posts their own blocking props.
"""

import math
import os
import random
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shell_kit as kit  # noqa: E402
from shell_kit import GLOW, Model  # noqa: E402

RED = ["9a3f2e", "8c3828", "a64634", "93402f"]
SILVER = "a8a293"
DARK = "6e5a46"
CEDAR = "7a5636"
CREAM = "f2ede2"
IRON = "2b2b2e"
GLASS = "ffcc77"
STONE = ["929993", "9b9484", "a39c8a", "868e89", "aa9c80", "979d95"]
RIVER_STONE = ["8a9794", "7d8a88", "a0aba4", "aa9c80", "929d96", "707b78"]
MOSS = ["5e8a45", "4f7a3c", "6b9a4e"]
FOAM = "e6f4f2"
SHALLOW = "5fb0b2"
DEEP = "2e6f7e"
HALL = "1a1412"
LEAF = ["24473a", "2f5a3c", "3a6a46"]
FLAGS = ["9a3f2e", "f2ede2", "3d8fa0", "e8c13a", "e07aa6"]


# ===================================================================== small shared parts
def lantern_post(m: Model, x: float, z: float, h: float = 3.0, slot: int = GLOW) -> None:
    """A black iron lantern post: a stone foot, a fluted post, an arm and a glass lantern that glows."""
    m.cylinder((x, 0.0, z), 0.2, 0.25, STONE[0], sides=8)
    m.cylinder((x, 0.25, z), 0.07, h - 0.85, IRON, top=0.05, sides=8)
    m.cylinder((x, h - 0.6, z), 0.11, 0.08, IRON, sides=8)
    m.box((x, h - 0.32, z), (0.26, 0.44, 0.26), GLASS, slot=slot)
    for sx in (-0.13, 0.13):
        for sz in (-0.13, 0.13):
            m.box((x + sx, h - 0.32, z + sz), (0.03, 0.46, 0.03), IRON)
    m.cylinder((x, h - 0.1, z), 0.2, 0.18, IRON, top=0.03, sides=8)
    m.ball((x, h + 0.1, z), 0.04, IRON, segments=6)


## Signs stand this much larger than life.
SIGN = 1.3


def board(m: Model, x: float, y: float, z: float, w: float, h: float, lines: list, colour: str = "e8dcc0",
          ink: str = "3a2a1a", yaw: float = 0.0, post: str = CEDAR, posts: int = 2, size: float = 0.16) -> None:
    """A sign board on posts facing south (turned by yaw about its middle), with words; `SIGN` times the size given,
    to be read from the game's camera."""
    w, h, size = w * SIGN, h * SIGN, size * SIGN * 1.06
    y = max(y, h / 2 + 0.35)
    def turn(px: float, pz: float) -> tuple:
        a = math.radians(yaw)
        return (x + px * math.cos(a) + pz * math.sin(a), z - px * math.sin(a) + pz * math.cos(a))
    if posts == 2:
        for sx in (-w / 2 + 0.08, w / 2 - 0.08):
            px, pz = turn(sx, -0.05)
            m.box((px, (y + h / 2) / 2, pz), (0.1, y + h / 2, 0.1), post, yaw=yaw)
    elif posts == 1:
        px, pz = turn(0.0, -0.05)
        m.box((px, (y + h / 2) / 2, pz), (0.12, y + h / 2, 0.12), post, yaw=yaw)
    m.box((x, y, z), (w, h, 0.06), colour, yaw=yaw, bevel=0.01)
    m.box((x, y, z - 0.01), (w + 0.08, h + 0.08, 0.04), post, yaw=yaw)
    n = len(lines)
    for i, text in enumerate(lines):
        ly = y + (n - 1) * size * 0.65 - i * size * 1.3
        px, pz = turn(0.0, 0.035)
        m.words(text, (px, ly, pz), size, ink, 0.012, max_width=w - 0.12, yaw=yaw)


def bunting(m: Model, a: tuple, b: tuple, sag: float = 0.4, step: float = 0.38, seed: int = 0) -> None:
    """A line of little flags hanging from a to b (Godot points), sagging in the middle."""
    pa, pb = a, b
    length = math.dist((pa[0], pa[2]), (pb[0], pb[2]))
    n = max(int(length / step), 2)
    prev = None
    for i in range(n + 1):
        t = i / n
        p = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t - sag * 4 * t * (1 - t), pa[2] + (pb[2] - pa[2]) * t)
        if prev is not None:
            m.beam(prev, p, 0.015, "f2ede2")
            mid = ((prev[0] + p[0]) / 2, (prev[1] + p[1]) / 2, (prev[2] + p[2]) / 2)
            dx, dz = (p[0] - prev[0]) * 0.4, (p[2] - prev[2]) * 0.4
            m.quad([(mid[0] - dx, mid[1], mid[2] - dz), (mid[0] + dx, mid[1], mid[2] + dz), (mid[0], mid[1] - 0.24, mid[2])],
                   FLAGS[(i + seed) % len(FLAGS)])
        prev = p


def stone_row(m: Model, a: tuple, b: tuple, height: float, thick: float, palette: list, size: float = 0.5,
              courses: int = 3, round_stones: bool = False, cap: str = "", south_only: bool = False) -> None:
    """A dry-stone wall from a to b ((x, z) points): a dark core and stones on both faces and the top.
    `south_only` dresses only the face toward +z: the game's camera always looks north, so it never
    sees a wall's north face."""
    ax, az = a
    bx, bz = b
    length = math.dist(a, b)
    yaw = math.degrees(math.atan2(-(bz - az), bx - ax))
    cx, cz = (ax + bx) / 2, (az + bz) / 2
    m.box((cx, height / 2, cz), (length, height, thick - 0.1), "4f585c", yaw=yaw)
    ux, uz = (bx - ax) / length, (bz - az) / length
    nx, nz = -uz, ux
    h = height / courses
    for side in (-1, 1):
        if south_only and nz * side < 0:
            continue
        for c in range(courses):
            t = m.rng.uniform(0.0, size * 0.5) if c % 2 else 0.0
            if t > 0.08 and not round_stones:  # the short stone at the course's start, else its dark core shows
                m.box((ax + ux * t / 2 + nx * side * (thick / 2 - 0.05), h * (c + 0.5), az + uz * t / 2 + nz * side * (thick / 2 - 0.05)),
                      (t - 0.04, h - 0.04, 0.16), palette[c % len(palette)], yaw=yaw)
            while t < length - 0.05:
                w = min(m.rng.uniform(size * 0.7, size * 1.3), length - t)
                px = ax + ux * (t + w / 2) + nx * side * (thick / 2 - 0.05)
                pz = az + uz * (t + w / 2) + nz * side * (thick / 2 - 0.05)
                col = palette[m.rng.randrange(len(palette))]
                y = h * (c + 0.5)
                if round_stones:
                    m.blob((px, y, pz), min(w, h) * 0.62, col, squash=(w / min(w, h), 0.8, 0.7), wobble=0.12, detail=0)
                else:
                    m.box((px, y, pz), (w - 0.04, h - 0.04, 0.16), col, yaw=yaw)
                t += w
    t = 0.0
    while t < length - 0.05:
        w = min(m.rng.uniform(size * 0.9, size * 1.5), length - t)
        px, pz = ax + ux * (t + w / 2), az + uz * (t + w / 2)
        m.paint = "" if cap else "stone"  # a tan stone would pass for wood
        m.box((px, height + 0.06, pz), (w - 0.03, 0.14, thick + 0.06), cap or palette[m.rng.randrange(len(palette))], yaw=yaw)
        m.paint = ""
        t += w


# ===================================================================== the covered bridge
## Where the covered bridge splits: below it (the abutments, the deck, the lower walls and the
## lemonade counter) is "covered-bridge" and never fades; above it (the upper walls, the window slits,
## the gables, the name boards and the roof) is "covered-bridge-roof", a landmark whose box sits up
## there (over the tamer's head: it blocks nothing) so it fades as a house roof does when it hides the
## tamer at the town's start (Story Mode's camera looks over it from the south).
BRIDGE_SPLIT = 2.6


def _bridge_wall(lo: Model, hi: Model, centre: tuple, size: tuple, hex_code: str) -> None:
    """A wall box cut at BRIDGE_SPLIT: its lower part into `lo`, its upper part into `hi`."""
    y0, y1 = centre[1] - size[1] / 2, centre[1] + size[1] / 2
    if y0 < BRIDGE_SPLIT:
        top = min(y1, BRIDGE_SPLIT)
        lo.box((centre[0], (y0 + top) / 2, centre[2]), (size[0], top - y0, size[2]), hex_code)
    if y1 > BRIDGE_SPLIT:
        bottom = max(y0, BRIDGE_SPLIT)
        hi.box((centre[0], (bottom + y1) / 2, centre[2]), (size[0], y1 - bottom, size[2]), hex_code)


def covered_bridge_parts() -> tuple:
    """The covered bridge over the Tide River: 14 m long (along z), red board walls with window slits, a
    red shingle roof with moss and a silver ridge cap, stone abutments, dark mouths with cream trim and
    a name board over each; close up: chalk drawings on the floor planks, swallows' nests under the
    eaves and a lemonade counter that closes the town mouth (the tamer stops there). Returns the two
    halves (below and above BRIDGE_SPLIT); lanterns at both mouths glow at night."""
    m = Model("CoveredBridge", 1882)
    r = Model("CoveredBridgeRoof", 1883)
    half_l, half_w, deck, eave, ridge = 7.0, 2.2, 0.7, 3.6, 5.6
    # Abutments (river stone) at both ends, and the deck beams over the water.
    for end in (-1, 1):
        z0 = end * (half_l - 0.6)
        m.box((0.0, deck / 2 - 0.4, z0 + end * 0.45), (half_w * 2 + 1.0, deck + 0.8, 2.2), "6f7a80")
        for k in range(10):
            sx = -half_w - 0.4 + k * 0.53
            m.blob((sx, deck - 0.1, z0 + end * 1.5), 0.32, RIVER_STONE[k % 6], squash=(1.0, 0.75, 0.7), wobble=0.15)
    for x in (-1.6, -0.5, 0.5, 1.6):
        m.box((x, deck - 0.35, 0.0), (0.24, 0.5, half_l * 2 - 0.4), "3e342c")
    m.box((0.0, deck - 0.12, 0.0), (half_w * 2 + 0.3, 0.24, half_l * 2), DARK)
    # The floor planks (seen through the mouths, and from above while the roof fades) and the chalk
    # drawings near the town mouth.
    for k in range(28):
        z = -half_l + 0.25 + k * 0.5
        m.box((0.0, deck + 0.01, z), (half_w * 2 - 0.1, 0.02, 0.46), ["9a7650", "8a6644", "a8825a"][k % 3])
    def chalk(points: list, colour: str, closed: bool = True) -> None:
        for (ax, az), (bx, bz) in zip(points, points[1:] + points[:1] if closed else points[1:]):
            n = math.dist((ax, az), (bx, bz)) or 1.0
            ox, oz = -(bz - az) / n * 0.022, (bx - ax) / n * 0.022
            m.quad([(ax - ox, deck + 0.026, az - oz), (bx - ox, deck + 0.026, bz - oz), (bx + ox, deck + 0.026, bz + oz),
                    (ax + ox, deck + 0.026, az + oz)], colour, two_sided=False)
    # A sun with its rays, a flower, and a hopscotch court.
    chalk([(-0.95 + 0.24 * math.cos(k / 10 * math.tau), -5.3 + 0.24 * math.sin(k / 10 * math.tau)) for k in range(10)], "f7e08a")
    for k in range(8):
        a = k / 8 * math.tau
        chalk([(-0.95 + 0.32 * math.cos(a), -5.3 + 0.32 * math.sin(a)), (-0.95 + 0.45 * math.cos(a), -5.3 + 0.45 * math.sin(a))], "f7e08a", False)
    for k in range(5):
        a = k / 5 * math.tau
        chalk([(0.95 + 0.16 * math.cos(a) + 0.1 * math.cos(b), -5.4 + 0.16 * math.sin(a) + 0.1 * math.sin(b))
               for b in (j / 6 * math.tau for j in range(6))], "f3b6d0")
    for x, z in ((-0.55, -2.4), (-0.75, -2.8), (-0.35, -2.8), (-0.55, -3.2), (-0.75, -3.6), (-0.35, -3.6)):
        chalk([(x - 0.18, z - 0.18), (x + 0.18, z - 0.18), (x + 0.18, z + 0.18), (x - 0.18, z + 0.18)], "f4f4ec")
    m.words("hi!", (0.7, deck + 0.025, -3.6), 0.3, "f4f4ec", 0.005, flat=True)
    # The walls: red boards with battens and the window slits every 2.4 m.
    for side in (-1, 1):
        x = side * half_w
        _bridge_wall(m, r, (x, (deck + eave) / 2, 0.0), (0.12, eave - deck, half_l * 2), RED[0])
        for k in range(46):
            z = -half_l + 0.15 + k * 0.3
            _bridge_wall(m, r, (x + side * 0.07, (deck + eave) / 2, z), (0.03, eave - deck, 0.07), RED[1 + k % 3])
        for k in range(5):
            z = -4.8 + k * 2.4
            # Each slit cut at the split as its wall is, its sill under it on the lower walls.
            _bridge_wall(m, r, (x + side * 0.09, 2.55, z), (0.04, 0.32, 0.62), HALL)
            m.box((x + side * 0.1, 2.36, z), (0.06, 0.05, 0.72), CREAM)
        m.box((x + side * 0.09, deck + 0.1, 0.0), (0.06, 0.2, half_l * 2 + 0.02), DARK)
    # The two portal ends: boards round a dark mouth, cream trim, the gable and a name board.
    mouth_w, mouth_h = 3.3, 3.25
    for end in (-1, 1):
        z = end * half_l
        for sx in (-1, 1):
            _bridge_wall(m, r, (sx * (half_w - (half_w - mouth_w / 2) / 2), (deck + eave) / 2, z), (half_w - mouth_w / 2, eave - deck, 0.14), RED[0])
            _bridge_wall(m, r, (sx * mouth_w / 2, deck + mouth_h / 2, z + end * 0.08), (0.12, mouth_h, 0.06), CREAM)
        # The board band over the mouth, from the mouth's top to the gable's foot (the eave line is
        # under the mouth's top, so the band is |eave - mouth top| high).
        r.box((0.0, (deck + mouth_h + eave) / 2, z), (half_w * 2, abs(eave - deck - mouth_h), 0.14), RED[0])
        r.box((0.0, deck + mouth_h, z + end * 0.08), (mouth_w + 0.12, 0.12, 0.06), CREAM)
        r.prism((-half_w - 0.05, half_w + 0.05), eave, ridge - 0.1, (z - 0.07, z + 0.07), RED[0])
        for k in range(14):
            x = -half_w + 0.15 + k * 0.32
            top = eave + (ridge - 0.1 - eave) * (1 - abs(x) / half_w) - 0.06
            r.box((x, (eave + top) / 2, z + end * 0.08), (0.06, top - eave, 0.03), RED[2])
        r.box((0.0, 4.05, z + end * 0.1), (2.7, 0.55, 0.06), CREAM, bevel=0.01)
        r.box((0.0, 4.05, z + end * 0.08), (2.82, 0.67, 0.04), "5a3020")
        yaw = 0.0 if end > 0 else 180.0
        r.words("Shellport", (0.0, 4.05, z + end * 0.135), 0.32, "5a3020", 0.02, max_width=2.5, yaw=yaw)
        if end > 0:
            _bridge_wall(m, r, (0.0, 2.0, z - end * 0.6), (mouth_w, deck + mouth_h, 0.05), HALL)
        # A lantern on each side of the mouth (iron bracket, warm glass that glows at night: each its own
        # glow material, so each gets its pool of lamplight).
        for li, sx in enumerate((-1, 1)):
            lamp = kit.LAMPS[(0 if end < 0 else 2) + li]
            lx = sx * (mouth_w / 2 + 0.3)
            m.box((lx, 2.1, z + end * 0.16), (0.05, 0.05, 0.22), IRON)
            m.box((lx, 1.88, z + end * 0.26), (0.2, 0.06, 0.2), IRON)
            m.box((lx, 1.72, z + end * 0.26), (0.15, 0.26, 0.15), GLASS, slot=lamp)
            m.box((lx, 1.57, z + end * 0.26), (0.19, 0.05, 0.19), IRON)
    r.box((0.0, (deck + eave) / 2 + 1.0, 0.0), (half_w * 2 - 0.2, 0.02, half_l * 2 - 1.3), HALL)
    # The roof: red shingle rows with moss, a silver ridge cap, and swallows' nests under the eaves.
    rows, cols = 8, 7
    r.paint = "shingle"
    for side in (-1, 1):
        for row in range(rows):
            k0, k1 = row / rows, min((row + 1) / rows + 0.05, 1.0)
            for c in range(cols):
                za = -half_l - 0.45 + (half_l * 2 + 0.9) * c / cols
                zb = -half_l - 0.45 + (half_l * 2 + 0.9) * (c + 1) / cols
                xa, ya = side * (half_w + 0.45) * (1 - k0), eave - 0.3 + (ridge + 0.05 - eave + 0.3) * k0
                xb, yb = side * (half_w + 0.45) * (1 - k1), eave - 0.3 + (ridge + 0.05 - eave + 0.3) * k1
                col = RED[(row * 5 + c * 3) % 4]
                r.slab([(xa, ya - 0.03 * ((row + c) % 2), za), (xa, ya, zb), (xb, yb, zb), (xb, yb, za)], 0.07, col)
    r.paint = ""
    # Moss in soft clumps on the shingles' lower, shadier rows (whole mossy shingles read as stripes).
    for k in range(18):
        side = -1 if k % 2 else 1
        t = r.rng.uniform(0.08, 0.5)
        z = r.rng.uniform(-half_l, half_l)
        x = side * (half_w + 0.45) * (1 - t)
        y = eave - 0.3 + (ridge + 0.05 - eave + 0.3) * t + 0.04
        r.blob((x, y, z), r.rng.uniform(0.18, 0.34), MOSS[k % 3], squash=(1.3, 0.35, 1.0), wobble=0.3)
    r.beam((0.0, ridge + 0.12, -half_l - 0.5), (0.0, ridge + 0.12, half_l + 0.5), 0.22, SILVER)
    for side in (-1, 1):
        for z in (-5.2, -1.0, 3.6):
            r.blob((side * (half_w + 0.15), eave - 0.2, z), 0.13, "8a6a4a", squash=(0.8, 0.7, 1.2), wobble=0.2)
    # The lemonade counter that closes the town mouth: cloth to the deck, jugs and baskets on top.
    cz = -half_l + 0.05
    m.box((0.0, 0.72, cz), (mouth_w - 0.1, 1.44, 1.25), CREAM)
    for k in range(9):
        m.box((-1.5 + k * 0.375, 1.0, cz + 0.63), (0.18, 0.75, 0.02), ["e07aa6", "f2ede2"][k % 2])
    m.box((0.0, 1.47, cz), (mouth_w, 0.06, 1.35), "c49a5a")
    m.cylinder((-0.9, 1.5, cz + 0.2), 0.12, 0.3, "fff4b0", sides=10)
    m.cylinder((-0.9, 1.8, cz + 0.2), 0.05, 0.06, "e8c13a", sides=8)
    for k in range(4):
        m.cylinder((-0.45 + k * 0.18, 1.5, cz + 0.35), 0.05, 0.13, "f4f0e4", sides=8)
    m.cylinder((0.8, 1.5, cz), 0.25, 0.22, "b08a5a", sides=10)
    for k in range(6):
        m.ball((0.72 + (k % 3) * 0.08, 1.75, cz - 0.08 + (k // 3) * 0.14), 0.07, "c8352a", segments=8)
    board(m, 0.0, 1.05, cz + 0.68, 1.46, 0.32, ["Bridge Days!"], colour="f2d56a", posts=0, size=0.2)
    return m, r


def covered_bridge() -> list:
    """The covered bridge below BRIDGE_SPLIT (never fades)."""
    low, _roof = covered_bridge_parts()
    return [low.finish()]


def covered_bridge_roof() -> list:
    """The covered bridge above BRIDGE_SPLIT (fades when it hides the tamer)."""
    _low, roof = covered_bridge_parts()
    return [roof.finish()]


# ===================================================================== the waterwheel and flume
def mill_wheel() -> list:
    """The overshot waterwheel against the mill's south wall (it faces the camera: 18 paddles, 8
    spokes, an iron hub), its stone pit with foam, the flume on posts from the north wall's blue sluice
    gate down the race and along to the wheel's top, and the water spilling onto the paddles."""
    m = Model("MillWheel", 1780)
    axle_y, r, half = 1.55, 1.8, 0.33
    # The pit: a stone rim round dark water and foam.
    m.span((-2.1, 2.1), (-0.3, 0.03), (-0.5, 0.5), DEEP)
    white = Model("WheelFoam")
    white.foam([(-2.3 + k * 0.55, 0.0) for k in range(9)], 1.1, 0.08, 0.72)
    for z in (-0.55, 0.55):
        for k in range(8):
            x = -2.1 + k * 0.6
            m.box((x + 0.3, 0.12, z), (0.58, 0.3, 0.22), STONE[k % 6])
    for x in (2.2,):
        m.box((x, 0.12, 0.0), (0.22, 0.3, 1.3), STONE[2])
    # The wheel: two rims, spokes, paddles, the hub.
    segs = 18
    for zs in (-half, half):
        for k in range(segs):
            a0, a1 = k / segs * math.tau, (k + 1) / segs * math.tau
            p0 = (r * math.cos(a0), axle_y + r * math.sin(a0), zs)
            p1 = (r * math.cos(a1), axle_y + r * math.sin(a1), zs)
            m.beam(p0, p1, 0.12, "5a4a3a")
            q0 = (r * 0.82 * math.cos(a0), axle_y + r * 0.82 * math.sin(a0), zs)
            q1 = (r * 0.82 * math.cos(a1), axle_y + r * 0.82 * math.sin(a1), zs)
            m.beam(q0, q1, 0.08, "5a4a3a")
        for k in range(8):
            a = k / 8 * math.tau + 0.2
            m.beam((0.0, axle_y, zs), (r * math.cos(a), axle_y + r * math.sin(a), zs), 0.09, DARK)
    for k in range(segs):
        a = (k + 0.5) / segs * math.tau
        c, s = math.cos(a), math.sin(a)
        m.beam((r * 0.8 * c, axle_y + r * 0.8 * s, -half), (r * 0.8 * c, axle_y + r * 0.8 * s, half), 0.06, DARK)
        m.slab([(r * 0.8 * c, axle_y + r * 0.8 * s, -half), (r * 0.8 * c, axle_y + r * 0.8 * s, half),
                (r * 1.02 * c, axle_y + r * 1.02 * s, half), (r * 1.02 * c, axle_y + r * 1.02 * s, -half)], 0.04, "7a5636")
    m.cylinder((0.0, axle_y, -half - 0.3), 0.22, half * 2 + 0.35, IRON, axis="south", sides=12)
    m.cylinder((0.0, axle_y, -half - 0.4), 0.09, half * 2 + 0.6, "4a4a4e", axis="south", sides=8)
    # Water spilling from the flume's end onto the top paddles and dripping off the west side.
    for k in range(4):
        x = -0.35 + k * 0.08
        m.box((x, 3.15, -0.05 + (k - 1.5) * 0.12), (0.06, 0.55, 0.08), [FOAM, SHALLOW][k % 2])
    for k in range(7):
        a = math.radians(100 + k * 16)
        m.blob((r * 1.03 * math.cos(a), axle_y + r * 1.03 * math.sin(a), 0.0), 0.12, FOAM, squash=(0.8, 1.0, 2.2), wobble=0.3)
    for k in range(4):
        m.box((-1.9, 1.1 - k * 0.35, (k - 1.5) * 0.15), (0.05, 0.25, 0.05), "bfe6ea")
    # The flume: a trough 0.7 wide, 4.1 m up, on post pairs over the race, then east to the wheel.
    fx, fz0, fz1 = -2.85, -10.75, -0.05
    tb = 3.7
    water = Model("FlumeWater")

    def trough(a: tuple, b: tuple) -> None:
        ax, az = a
        bx, bz = b
        along_z = abs(bz - az) > abs(bx - ax)
        if along_z:
            m.span((ax - 0.35, ax + 0.35), (tb - 0.06, tb), (min(az, bz), max(az, bz)), CEDAR)
            for sx in (-0.35, 0.35):
                m.span((ax + sx - 0.04, ax + sx + 0.04), (tb, tb + 0.4), (min(az, bz), max(az, bz)), SILVER)
            water.brook([(ax, az + (bz - az) * k / 8) for k in range(9)], [0.62] * 9, tb + 0.28)
        else:
            m.span((min(ax, bx), max(ax, bx)), (tb - 0.06, tb), (az - 0.35, az + 0.35), CEDAR)
            for sz in (-0.35, 0.35):
                m.span((min(ax, bx), max(ax, bx)), (tb, tb + 0.4), (az + sz - 0.04, az + sz + 0.04), SILVER)
            water.brook([(ax + (bx - ax) * k / 3, az) for k in range(4)], [0.62] * 4, tb + 0.285)
    trough((fx, fz0), (fx, fz1 - 0.35))
    trough((fx - 0.35, fz1), (-0.25, fz1))
    for z in (-10.0, -7.6, -5.2, -2.8, -0.6):
        for px in (fx - 0.63, fx + 0.63):
            m.box((px, (tb - 0.06) / 2, z), (0.14, tb - 0.06, 0.14), DARK)
        m.box((fx, tb - 0.14, z), (1.45, 0.14, 0.16), DARK)
        m.beam((fx - 0.63, 0.5, z), (fx + 0.63, tb - 0.25, z), 0.07, DARK)
    for px in (-1.6, -0.6):
        m.box((px, (tb - 0.06) / 2, 0.65), (0.14, tb - 0.06, 0.14), DARK)
        m.beam((px, tb - 0.1, 0.65), (px, tb - 0.1, fz1), 0.1, DARK)
    # The blue sluice gate in the north wall with its crank wheel.
    sz = -11.05
    for px in (fx - 0.7, fx + 0.7):
        m.box((px, 1.2, sz), (0.16, 2.4, 0.2), "3d6fa0")
    m.box((fx, 2.35, sz), (1.6, 0.16, 0.22), "3d6fa0")
    m.box((fx, 0.9, sz + 0.02), (1.24, 1.0, 0.08), "4f7fae")
    m.cylinder((fx, 2.43, sz), 0.03, 0.6, IRON, sides=6)
    m.cylinder((fx, 3.0, sz - 0.03), 0.28, 0.05, IRON, axis="south", sides=12)
    for k in range(4):
        a = k / 4 * math.pi
        m.beam((fx - 0.27 * math.cos(a), 3.0 - 0.27 * math.sin(a), sz + 0.0), (fx + 0.27 * math.cos(a), 3.0 + 0.27 * math.sin(a), sz),
               0.03, IRON)
    return [m.finish(), water.finish(), white.finish()]


# ===================================================================== the millrace channel
def millrace() -> list:
    """The stone-lined millrace (1 m of water between 0.25 m walls) from the north wall to the Tide River:
    coping stones with moss, a handrail on its east wall (gaps where the wheel's pit opens), a little
    weir step with a splash, and the low culvert arch with an iron grate through the south wall.
    Origin at (-14.25, 1.0); it runs along z from -17.5 to 17.5. The water is the kit's river."""
    m = Model("Millrace", 1930)
    z0, z1 = -17.5, 17.5
    m.span((-0.5, 0.5), (-0.4, -0.02), (z0, z1), "24525e")
    for side in (-1, 1):
        x = side * 0.625
        m.span((x - 0.125, x + 0.125), (-0.4, 0.08), (z0, z1), "5f6a70")
        z = z0
        while z < z1 - 0.05:
            w = min(m.rng.uniform(0.6, 1.0), z1 - z)
            col = STONE[m.rng.randrange(6)]
            m.box((x, 0.12, z + w / 2), (0.32, 0.1, w - 0.04), col)
            z += w
    # The handrail on the east wall: posts and two rails, open by the wheel's pit (z -6.45..-5.45).
    rx = 0.7
    for a, b in ((-15.8, -6.6), (-5.3, 6.8), (8.4, 14.6)):
        n = max(int((b - a) / 1.6), 1)
        for k in range(n + 1):
            z = a + (b - a) * k / n
            m.box((rx, 0.6, z), (0.08, 1.0, 0.08), CEDAR)
        m.box((rx, 1.08, (a + b) / 2), (0.07, 0.07, b - a), CEDAR)
        m.box((rx, 0.62, (a + b) / 2), (0.05, 0.05, b - a), DARK)
    # The weir step (z 12 in the town = 11 here) with foam and a splash.
    m.span((-0.5, 0.5), (-0.02, 0.1), (10.9, 11.1), STONE[1])
    white = Model("RaceFoam")
    white.foam([(-0.7 + k * 0.28, 11.35) for k in range(6)], 0.7, 0.07, 1.0)
    # The culvert through the south wall (z 16 = 15 here): a low stone arch, dark, with a grate.
    cz = 15.0
    for k in range(9):
        a = math.pi * k / 8
        m.box((-0.75 * math.cos(a), 0.45 + 0.75 * math.sin(a) * 0.9, cz - 0.62), (0.3, 0.26, 0.26), STONE[k % 6],
              roll=-math.degrees(a - math.pi / 2))
    m.span((-0.5, 0.5), (-0.1, 1.0), (cz - 0.5, cz - 0.45), HALL)
    for k in range(5):
        m.box((-0.4 + k * 0.2, 0.45, cz - 0.6), (0.04, 0.95, 0.04), IRON)
    m.box((0.0, 0.7, cz - 0.6), (1.0, 0.04, 0.04), IRON)
    return [m.finish(), white.finish()]


# ===================================================================== the bandstand
def bandstand() -> list:
    """The bandstand: an octagon with white posts and railings, a green octagonal roof with a gold
    finial and bunting under its eaves; close up: a fiddle and a banjo on a chair, music stands and a
    hand-painted "Bridge Days" board."""
    m = Model("Bandstand", 1999)
    n = 8
    r_base, r_post, r_roof = 1.6, 1.42, 1.95
    pts = [(math.cos((k + 0.5) / n * math.tau), math.sin((k + 0.5) / n * math.tau)) for k in range(n)]
    m.cylinder((0.0, 0.0, 0.0), r_base, 0.45, "b8b0a2", sides=8, smooth=False)
    m.cylinder((0.0, 0.45, 0.0), r_base - 0.05, 0.05, "c9a77a", sides=8, smooth=False)
    for k in range(3):
        m.box((r_base + 0.18 + k * 0.0, 0.11 + k * 0.15 - 0.0, 0.0), (0.36 - k * 0.12, 0.15 * (k + 1), 1.1), "b8b0a2")
    for k, (c, s) in enumerate(pts):
        m.cylinder((c * r_post, 0.5, s * r_post), 0.06, 2.45, "ffffff", sides=8)
        c2, s2 = pts[(k + 1) % n]
        if k not in (7,):
            m.beam((c * r_post, 1.4, s * r_post), (c2 * r_post, 1.4, s2 * r_post), 0.06, "ffffff")
            m.beam((c * r_post, 0.62, s * r_post), (c2 * r_post, 0.62, s2 * r_post), 0.05, "ffffff")
            for j in range(1, 6):
                t = j / 6
                bx, bz = c + (c2 - c) * t, s + (s2 - s) * t
                m.box((bx * r_post, 1.0, bz * r_post), (0.03, 0.78, 0.03), "f4f0e4")
        m.beam((c * r_post, 2.9, s * r_post), (c2 * r_post, 2.9, s2 * r_post), 0.1, "ffffff")
    # The roof: eight green panels, a gold finial; bunting from post to post under the eave.
    for k, (c, s) in enumerate(pts):
        c2, s2 = pts[(k + 1) % n]
        m.quad([(c2 * r_roof, 2.93, s2 * r_roof), (c * r_roof, 2.93, s * r_roof), (0.0, 3.9, 0.0)], "d9d2bd", two_sided=True)
        m.paint = "shingle"
        for row in range(4):
            t0, t1 = row / 4, min((row + 1) / 4 + 0.05, 1.0)
            low, high = r_roof * 1.03 * (1 - t0), r_roof * 1.03 * (1 - t1)
            y0, y1 = 2.99 + t0 * 1.02, 2.96 + t1 * 1.02
            m.slab([(c * low, y0, s * low), (c2 * low, y0, s2 * low), (c2 * high, y1, s2 * high), (c * high, y1, s * high)], 0.045,
                   ["5f9068", "568560", "68996f"][(k + row * 2) % 3])
        m.paint = ""
        m.beam((c * r_roof, 2.97, s * r_roof), (c2 * r_roof, 2.97, s2 * r_roof), 0.08, "3f6a4a")
        bunting(m, (c * r_post, 2.8, s * r_post), (c2 * r_post, 2.8, s2 * r_post), sag=0.18, step=0.32, seed=k)
    m.cylinder((0.0, 3.9, 0.0), 0.05, 0.25, "d9b45a", sides=8)
    m.ball((0.0, 4.2, 0.0), 0.1, "d9b45a", segments=8)
    # A chair with a fiddle and a banjo, two music stands.
    m.box((0.2, 0.75, -0.3), (0.45, 0.06, 0.45), "8a5d32")
    for sx in (-0.18, 0.18):
        for sz in (-0.18, 0.18):
            m.box((0.2 + sx, 0.6, -0.3 + sz), (0.04, 0.3, 0.04), "6b4428")
    m.box((0.2, 1.05, -0.52), (0.45, 0.6, 0.04), "8a5d32")
    m.ball((0.12, 0.85, -0.25), 0.13, "a0522d", squash=(1.0, 0.25, 1.6), segments=8)
    m.box((0.12, 0.86, 0.05), (0.04, 0.03, 0.4), "3a2a1a")
    m.cylinder((0.36, 0.8, -0.2), 0.14, 0.06, "f4f0e4", sides=12)
    m.box((0.36, 0.85, 0.15), (0.04, 0.03, 0.5), "6b4428")
    for sx in (-0.6, 0.7):
        m.cylinder((sx, 0.5, 0.4), 0.015, 0.95, IRON, sides=4)
        m.box((sx, 1.5, 0.4), (0.4, 0.3, 0.02), IRON, pitch=-20.0)
        m.box((sx, 1.5, 0.41), (0.32, 0.22, 0.01), "f4f0e4", pitch=-20.0)
    board(m, 1.9, 0.8, 0.9, 1.0, 0.5, ["Bridge", "Days"], colour="e8c13a", ink="9a3f2e", yaw=-60.0, size=0.15)
    return [m.finish()]


# ===================================================================== the old fort's blockhouse
def blockhouse() -> list:
    """The fort's two-storey blockhouse: a log lower storey, an overhanging upper one with loopholes,
    a shingle hip roof, a door on the west with a carved "Old Fort" board, and a woodpile."""
    m = Model("Blockhouse", 1780)
    logs = ["8a6a46", "7a5a3a", "96764e"]
    lo, up = 1.8, 2.2
    for c in range(9):
        y = 0.15 + c * 0.27
        for side in (-1, 1):
            m.cylinder((-lo - 0.15, y, side * lo), 0.14, lo * 2 + 0.3, logs[c % 3], axis="x", sides=7)
            m.cylinder((side * lo, y + 0.13, -lo - 0.15), 0.14, lo * 2 + 0.3, logs[(c + 1) % 3], axis="south", sides=7)
    m.box((0.0, 1.25, 0.0), (lo * 2 - 0.1, 2.5, lo * 2 - 0.1), "5a4630")
    m.box((0.0, 2.55, 0.0), (up * 2 + 0.2, 0.2, up * 2 + 0.2), "5a4630")
    for c in range(8):
        y = 2.75 + c * 0.27
        for side in (-1, 1):
            m.cylinder((-up - 0.15, y, side * up), 0.14, up * 2 + 0.3, logs[(c + 2) % 3], axis="x", sides=7)
            m.cylinder((side * up, y + 0.13, -up - 0.15), 0.14, up * 2 + 0.3, logs[c % 3], axis="south", sides=7)
    m.box((0.0, 3.85, 0.0), (up * 2 - 0.1, 2.3, up * 2 - 0.1), "5a4630")
    for side in (-1, 1):
        for k in (-1, 1):
            m.box((k * 1.0, 3.6, side * (up + 0.13)), (0.3, 0.14, 0.05), HALL)
            m.box((side * (up + 0.13), 3.6, k * 1.0), (0.05, 0.14, 0.3), HALL)
            m.box((k * 0.9, 1.6, side * (lo + 0.13)), (0.24, 0.12, 0.05), HALL)
    # The hip roof (four shingle slopes) and a chimney-less cap.
    eave_y, top_y, ov = 4.95, 6.6, up + 0.45
    corners = [(-ov, -ov), (ov, -ov), (ov, ov), (-ov, ov)]
    m.paint = "shingle"
    for k in range(4):
        a, b = corners[k], corners[(k + 1) % 4]
        for r in range(5):
            t0, t1 = r / 5, min((r + 1) / 5 + 0.06, 1.0)
            pa0 = (a[0] * (1 - t0), eave_y + (top_y - eave_y) * t0, a[1] * (1 - t0))
            pb0 = (b[0] * (1 - t0), eave_y + (top_y - eave_y) * t0, b[1] * (1 - t0))
            pa1 = (a[0] * (1 - t1), eave_y + (top_y - eave_y) * t1, a[1] * (1 - t1))
            pb1 = (b[0] * (1 - t1), eave_y + (top_y - eave_y) * t1, b[1] * (1 - t1))
            m.quad([pa0, pb0, pb1, pa1], ["80644a", "775d45", "8a6d50"][(r + k) % 3])
    m.paint = ""
    # Split logs over the four hips hide where the courses meet.
    for sx, sz in corners:
        m.beam((sx * 1.0, eave_y + 0.05, sz * 1.0), (0.0, top_y + 0.06, 0.0), 0.2, "6d543c", round_sides=6)
    m.cylinder((0.0, top_y - 0.1, 0.0), 0.12, 0.3, "5f4f3f", sides=6)
    # The west door, the "Old Fort" board over it, and the woodpile against the north wall.
    m.box((-lo - 0.12, 1.0, 0.0), (0.06, 1.9, 0.95), "4a3a2a")
    for k in range(4):
        m.box((-lo - 0.16, 1.0, -0.36 + k * 0.24), (0.02, 1.85, 0.03), "3a2a1a")
    m.box((-lo - 0.17, 2.15, 0.0), (0.05, 0.32, 0.9), "c49a5a")
    m.words("Old Fort", (-lo - 0.2, 2.15, 0.0), 0.16, "3a2a1a", 0.02, yaw=-90.0)
    for row in range(3):
        for k in range(7 - row):
            m.cylinder((-1.4 + k * 0.4 + row * 0.2, 0.15 + row * 0.27, -lo - 0.5), 0.13, 0.6, ["b08a5a", "9a7448"][k % 2],
                       axis="south", sides=6)
    return [m.finish()]


# ===================================================================== the rail trestle
BENTS = [-19.2 + 3.2 * k for k in range(13) if abs(-19.2 + 3.2 * k) > 0.01 and abs(-19.2 + 3.2 * k - 3.2) > 0.01]


def trestle_parts() -> tuple:
    """The old rail trestle across the gorge at z -42, its deck 6.2 m up: silver timber bents with
    splayed legs and cross braces (none at x 0 and 3.2, where a deeper beam spans the trail), a dark
    deck of ties, two steel rails; close up: an old blue hand-car parked on the line and a bird's nest
    on a brace. The stone pads under each leg are their own blocking props (footing.glb). Returns its two
    halves: the bents, which always stand, and what they carry, a landmark of its own that fades when it hides
    the tamer (cut away with it, the bents read as loose sticks)."""
    m = Model("Trestle", 1882)
    d = Model("TrestleDeck", 1883)
    deck = 6.2
    for x in BENTS:
        for side in (-1, 1):
            m.beam((x, 0.0, side * 1.6), (x, deck - 0.2, side * 0.85), 0.24, SILVER)
            m.beam((x, 0.0, side * 0.45), (x, deck - 0.2, side * 0.35), 0.22, "9a9485")
        m.box((x, deck - 0.15, 0.0), (0.3, 0.26, 2.3), DARK)
        for y0, y1 in ((0.9, 3.2), (3.2, 5.6)):
            w0 = 1.55 - (1.55 - 0.85) * (y0 - 0.25) / (deck - 0.45)
            w1 = 1.55 - (1.55 - 0.85) * (y1 - 0.25) / (deck - 0.45)
            m.beam((x + 0.14, y0, -w0), (x + 0.14, y1, w1), 0.12, "8f897a")
            m.beam((x + 0.14, y0, w0), (x + 0.14, y1, -w1), 0.12, "8f897a")
            m.box((x + 0.14, y1, 0.0), (0.12, 0.14, w1 * 2 + 0.1), "8f897a")
    # The deck: stringers, a deep beam over the trail's span, ties and rails, a little walkway.
    for z in (-0.7, 0.7):
        d.box((0.0, deck, z), (42.0, 0.3, 0.3), "4a3e34")
    d.box((1.6, deck - 0.45, -0.8), (10.0, 0.9, 0.2), DARK)
    d.box((1.6, deck - 0.45, 0.8), (10.0, 0.9, 0.2), DARK)
    for k in range(9):
        x = -3.2 + k * 1.2
        d.beam((x, deck - 0.85, 0.82), (x + 0.6, deck - 0.05, 0.82), 0.08, SILVER)
    for k in range(70):
        x = -20.7 + k * 0.6
        d.box((x, deck + 0.2, 0.0), (0.24, 0.12, 2.2), ["3e342c", "4a3e34", "352d26"][k % 3])
    for z in (-0.55, 0.55):
        d.box((0.0, deck + 0.3, z), (42.0, 0.09, 0.08), "6a6a70")
    for z in (-1.12, 1.12):
        d.box((0.0, deck + 0.7, z), (42.0, 0.07, 0.07), DARK)
        for k in range(15):
            d.box((-21.0 + k * 3.0, deck + 0.45, z), (0.07, 0.5, 0.07), DARK)
    # The blue hand-car at x -10 and a nest on a brace.
    hx = -10.0
    for k in range(6):
        d.box((hx - 0.625 + k * 0.25, deck + 0.64, 0.0), (0.23, 0.06, 1.4), ["9a7650", "8a6644"][k % 2])
    for sz in (-0.62, 0.62):
        d.box((hx, deck + 0.53, sz), (1.55, 0.16, 0.1), "4a78a4")
    for sx in (-0.72, 0.72):
        d.box((hx + sx, deck + 0.53, 0.0), (0.1, 0.16, 1.3), "4a78a4")
    for sx in (-0.5, 0.5):
        for sz in (-0.55, 0.55):
            d.cylinder((hx + sx, deck + 0.42, sz - 0.04), 0.16, 0.08, IRON, axis="south", sides=10)
    d.box((hx, deck + 0.95, 0.0), (0.12, 0.6, 0.12), IRON)
    d.box((hx, 1.0 + deck + 0.25, 0.0), (1.1, 0.07, 0.07), IRON, roll=12.0)
    m.blob((BENTS[2] + 0.2, 3.35, 0.3), 0.18, "8a6a4a", squash=(1.0, 0.5, 1.0), wobble=0.25)
    for k in range(3):
        m.ball((BENTS[2] + 0.15 + k * 0.06, 3.45, 0.28), 0.03, "bfe0ee", segments=6)
    return m, d


def trestle() -> list:
    """The trestle's bents (never fade)."""
    legs, _deck = trestle_parts()
    return [legs.finish()]


def trestle_deck() -> list:
    """The trestle's deck, rails and hand-car (fade when they hide the tamer)."""
    _legs, deck = trestle_parts()
    return [deck.finish()]


# ===================================================================== the edges of the town
def town_edges() -> list:
    """Everything round the town, in the place's metres (stands at (0, 0)): the dry-stone wall along
    the north with its opening (the trail arch over it is trail_arch), the river-stone wall along the south (the
    bridge's mouth and the race's culvert in it), and the rhododendron banks (earth berms) west and
    east. They stand where the kit's
    hedges would (not drawn, but blocking: "edge": "none")."""
    m = Model("TownEdges", 1601)
    # North: two halves of dry-stone wall from the opening (x +-2.2) to the wild area's sides.
    for side in (-1, 1):
        stone_row(m, (side * 2.25, -16.0), (side * 21.0, -16.0), 1.5, 1.25, STONE, size=0.85, courses=3, south_only=True)
        # The wall's end by the opening: three courses, over its bare core.
        for c in range(3):
            m.box((side * 2.22, 0.25 + 0.5 * c, -16.0), (0.14, 0.46, 1.17), STONE[(c * 2 + side) % 6])
    # South: the river-stone wall (z 16), from the west edge to the bridge and on to the east edge.
    stone_row(m, (-16.6, 16.0), (-2.25, 16.0), 1.5, 1.25, RIVER_STONE, size=0.85, courses=3, round_stones=True, south_only=True)
    stone_row(m, (2.25, 16.0), (16.6, 16.0), 1.5, 1.25, RIVER_STONE, size=0.85, courses=3, round_stones=True, south_only=True)
    # The rhododendron banks west and east: an earth berm with a mossy, stony face.
    for side in (-1, 1):
        x = side * 16.0
        m.paint = "leaf"
        m.box((x, 0.55, 0.0), (1.9, 1.1, 32.6), "5c7040")
        m.prism((x - 0.95, x + 0.95), 1.1, 1.55, (-16.3, 16.3), "4d6c3c")
        m.paint = ""
        for k in range(40):
            z = -15.6 + k * 0.8
            m.blob((x - side * 0.95, 0.35, z), 0.32, ["4a5a36", "56683e", "5e8a45"][k % 3], squash=(0.7, 1.0, 1.3), wobble=0.2,
                   detail=0)
            if k % 3 == 0:
                m.blob((x - side * 1.05, 0.12, z + 0.3), 0.16, RIVER_STONE[k % 6], squash=(1.0, 0.7, 1.0), wobble=0.2, detail=0)
    return [m.finish()]


def trail_arch() -> list:
    """The log arch over the opening to the gorge (origin on the ground in its middle, facing south): two posts, a
    crossbar, a cream sign. A landmark of its own, so its crossbar and sign fade over the tamer (its box is up there)."""
    m = Model("TrailArch", 1602)
    for side in (-1, 1):
        m.cylinder((side * 2.75, 0.0, 0.0), 0.2, 3.4, "8a6a46", sides=8)
        m.cylinder((side * 2.75, 1.5, 0.0), 0.26, 0.3, "7a5636", sides=8)
    m.cylinder((-3.2, 3.15, 0.0), 0.18, 6.4, "8a6a46", axis="x", sides=8)
    m.cylinder((-3.0, 2.75, 0.0), 0.1, 6.0, "7a5636", axis="x", sides=6)
    for side in (-1, 1):
        m.beam((side * 2.75, 2.4, 0.0), (side * 1.9, 3.1, 0.0), 0.12, "7a5636")
    m.box((0.0, 2.6, 0.15), (2.9, 0.55, 0.08), "f2e6c8", bevel=0.015)
    m.box((0.0, 2.6, 0.1), (3.02, 0.67, 0.04), "7a5636")
    m.words("Gorge Trail", (0.0, 2.6, 0.2), 0.34, "2f5a3c", 0.025, max_width=2.6)
    for k in range(3):
        m.blob((-1.5 + k * 1.5, 3.4, 0.0), 0.22, "3a6a46", squash=(1.4, 0.5, 0.8), wobble=0.2)
        m.ball((-1.4 + k * 1.5, 3.5, 0.15), 0.07, "e07aa6", segments=6)
    return [m.finish()]


# ===================================================================== the gorge's walls and falls
## The gorge's rock: warm grey-brown storeys, each its own tone, with moss on every ledge.
ROCK = ["8f8577", "9c907e", "857d72", "a3967f", "8b8a80"]
CLIFF_MOSS = ["5f8a45", "6f9a4c", "547c40"]


def _soft(rng: random.Random, count: int, step: float) -> list:
    """`count` numbers from -1 to 1 that change softly, a new one every `step` or so."""
    keys = [rng.uniform(-1.0, 1.0) for _ in range(int(count / step) + 3)]
    out = []
    for i in range(count):
        k, t = divmod(i / step, 1.0)
        t = t * t * (3.0 - 2.0 * t)
        out.append(keys[int(k)] * (1.0 - t) + keys[int(k) + 1] * t)
    return out


def _cliff(m: Model, rng: random.Random, a: tuple, b: tuple, face: tuple, hmin: float, hmax: float) -> None:
    """A rock wall from `a` to `b` ((x, z) at its foot) facing `face`: three storeys of great worn blocks, each
    storey standing back on the last. Every block has its own height, depth and lean, moss lying thick on its
    top and hanging over its lip, so the ledges step and the skyline is broken."""
    length = math.dist(a, b)
    ways = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
    tall = _soft(rng, int(length) + 3, 5.0)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    tints: list = []
    stone_top, stone_high = kit.TRIM["stone"]
    leaf_top, leaf_high = kit.TRIM["leaf"]

    def vert(along: float, y: float, back: float, tint: tuple, dim: float) -> tuple:
        tints.append((*[max(0.0, min(1.0, c * dim)) for c in tint], 1.0))
        spot = kit.at(a[0] + ways[0] * along - face[0] * back, y, a[1] + ways[1] * along - face[1] * back)
        return bm.verts.new(spot), along, y, back

    def quad(corners: list, band: str, low: float, slide: float) -> None:
        f = bm.faces.new([c[0] for c in corners])
        f.smooth = True
        for loop, (_v, along, y, back) in zip(f.loops, corners):
            if band == "stone":
                row = min((y - low + 0.1) * kit.TEXEL * 0.75, stone_high - 12) + 6
                loop[uv].uv = ((along - back * 0.7) * kit.TEXEL * 0.8 / kit.SHEET + slide, 1.0 - (stone_top + stone_high - row) / kit.SHEET)
            else:
                row = min(max(back - corners[0][3], 0.0) * 42.0, leaf_high - 8) + 4
                loop[uv].uv = (along * kit.TEXEL / kit.SHEET + slide, 1.0 - (leaf_top + leaf_high - row) / kit.SHEET)

    for level in range(3):
        share = [0.42, 0.74, 1.0][level]
        below = [0.0, 0.3, 0.62][level]
        stand = 0.95 * level
        along = -rng.uniform(0.0, 0.8)
        while along < length:
            wide = rng.uniform(1.4, 4.4)
            here = hmin + (hmax - hmin) * (0.5 + 0.5 * tall[min(max(int(along), 0), len(tall) - 1)])
            head = here * share * rng.uniform(0.88, 1.1) + rng.uniform(-0.25, 0.25)
            foot = here * below - 0.5 if level else -0.1
            out = stand + rng.uniform(-0.35, 0.35)
            lean, turn = rng.uniform(0.1, 0.4), rng.uniform(-0.25, 0.25)
            base = kit.colour(ROCK[rng.randrange(len(ROCK))])
            moss = kit.colour(CLIFF_MOSS[rng.randrange(3)])
            hang = rng.uniform(0.1, 0.75)
            slide = rng.random()
            rows = []
            for up, tuck, dim, grown in ((0.0, 0.0, 0.66 if level == 0 else 0.74, 0.0), (0.55, 0.0, 0.98, 0.0),
                                         (0.88, 0.06, 1.08, hang), (1.0, 0.3, 1.06, 0.9)):
                row = []
                for k, deep in ((0.0, 1.3), (0.09, 0.16), (0.5, -0.1), (0.91, 0.16), (1.0, 1.3)):
                    y = foot + (head - foot) * up + (rng.uniform(-0.12, 0.12) if up else 0.0) + (rng.uniform(-0.3, 0.3) if up == 0.55 else 0.0)
                    chip = rng.uniform(-0.24, 0.14) if up == 0.55 else rng.uniform(-0.06, 0.06)
                    tint = tuple(c * (1 - grown) + q * grown for c, q in zip(base, moss))
                    row.append(vert(along + (k * 1.12 - 0.06) * wide, y, out + deep + tuck + lean * up + turn * (k - 0.5) * 2 + chip,
                                    tint, dim * (0.8 if deep > 1.0 else 1.0)))
                rows.append(row)
            for low_row, up_row in zip(rows, rows[1:]):
                for k in range(4):
                    quad([low_row[k], low_row[k + 1], up_row[k + 1], up_row[k]], "stone", foot, slide)
            # Its top, deep in moss, up to the storey behind (or, on the highest, back over the rim).
            reach = 1.6 if level < 2 else 3.4
            top = [vert(v[1], head + 0.1, out + lean + reach, moss, rng.uniform(0.82, 1.0)) for v in rows[-1]]
            lip = [vert(v[1], v[2], v[3], moss, rng.uniform(0.98, 1.14)) for v in rows[-1]]
            for k in range(4):
                quad([lip[k], lip[k + 1], top[k + 1], top[k]], "leaf", foot, slide)
            along += wide
    bm.normal_update()
    # The faces look toward `face` and the sky.
    look = kit.at(face[0], 0.6, face[1])
    for f in list(bm.faces):
        if f.normal.dot(look) < 0:
            f.normal_flip()
    # Where the stone broke, its edge is hard; the rest is worn round.
    for e in bm.edges:
        if e.is_manifold and e.calc_face_angle(0.0) > 0.45:
            e.smooth = False
    bm.verts.index_update()
    m.add(bm, "ffffff", smooth=None, tints=tints)


def _falls_water(m: Model, x0: float, x1: float, top: float, z: float) -> None:
    """The falls' water (FALLS; falls.gdshader reads each vertex's colour: across in red, its width / 8 m in
    green, how far down / 16 m in alpha; 1 in blue for foam, its cover in alpha): one curved sheet that slides
    over the lip, bounds off a ledge half way and widens to its foot, where rings of foam spread over the pool."""
    bm = bmesh.new()
    tints, grid, gone = [], [], 0.0
    cols, steps = 10, 18
    path = []
    for i in range(steps + 1):
        t = i / steps
        if t < 0.12:
            path.append((top + 0.1 - 0.12 * (t / 0.12) ** 2, z - 1.4 + 1.5 * t / 0.12))
        else:
            k = (t - 0.12) / 0.88
            bound = 0.42 * kit.eased((k - 0.42) / 0.2)
            path.append((top - 0.02 - (top + 0.02) * k ** 1.12, z + 0.1 + 0.42 * k ** 0.6 + bound))
    for i, (y, zz) in enumerate(path):
        if i:
            gone += math.dist(path[i - 1], path[i])
        spread = 1.0 + 0.16 * (i / steps) ** 1.5
        line = []
        for j in range(cols + 1):
            t = j / cols
            bow = 0.35 * math.sin(math.pi * t) * min(i / 5, 1.0)
            line.append(bm.verts.new(kit.at((x0 + x1) / 2 + (t - 0.5) * (x1 - x0) * spread, y, zz + bow)))
            tints.append((t, (x1 - x0) / 8.0, 0.0, gone / 16.0))
        grid.append(line)
    for i in range(steps):
        for j in range(cols):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    # The foam on the pool, spreading from the falls' foot.
    rings = []
    for i, (r, cover) in enumerate(((0.0, 1.0), (0.6, 0.8), (1.3, 0.55), (2.1, 0.3), (3.0, 0.0))):
        line = []
        for j in range(cols + 3):
            a = math.pi * j / (cols + 2)
            line.append(bm.verts.new(kit.at((x0 + x1) / 2 - ((x1 - x0) * 0.5 - 0.3 * r) * math.cos(a), 0.1 - 0.008 * i, z + 0.5 + (0.45 + r) * math.sin(a) ** 0.7)))
            tints.append((0.5, 0.0, 1.0, cover * (0.35 if j in (0, cols + 2) else 1.0)))
        rings.append(line)
    for i in range(4):
        for j in range(cols + 2):
            bm.faces.new((rings[i][j], rings[i + 1][j], rings[i + 1][j + 1], rings[i][j + 1]))
    bm.normal_update()
    look = kit.at(0.0, 0.6, 1.0)
    for f in list(bm.faces):
        if f.normal.dot(look) < 0:
            f.normal_flip()
    bm.verts.index_update()
    m.add(bm, "ffffff", kit.FALLS, smooth=True, tints=tints)


def gorge_cliffs() -> list:
    """The gorge's walls in the place's metres (stands at (0, 0)): cliffs of layered, blocky stone with mossy
    ledges along x +-20.5 (5 to 9 m) and the north wall at z -57.5 (8 to 10 m), fallen boulders at their
    feet, and the falls in a cleft of the north wall at x -11.2 to -4.8: a stone lip, a ledge half way, and
    the water (a mesh of its own, FALLS). They stand where the kit's hedges would (not drawn, but blocking: "edge": "none")."""
    m = Model("GorgeCliffs", 1955)
    rng = random.Random(55)
    _cliff(m, rng, (-20.3, -57.6), (-20.3, -16.2), (1.0, 0.0), 5.5, 8.5)
    _cliff(m, rng, (20.3, -57.6), (20.3, -16.2), (-1.0, 0.0), 5.5, 8.5)
    _cliff(m, rng, (-21.8, -57.4), (-11.3, -57.4), (0.0, 1.0), 8.2, 10.0)
    _cliff(m, rng, (-4.7, -57.4), (21.8, -57.4), (0.0, 1.0), 8.2, 10.0)
    # The cleft the falls drop through: a wet dark wall behind, shoulders at its sides, the lip, the ledge.
    fx0, fx1, top = -11.2, -4.8, 8.3
    mid = (fx0 + fx1) / 2
    m.box((mid, top * 0.5 - 0.1, -59.4), (fx1 - fx0 + 1.6, top, 2.2), "5b5c56")
    for sx, r, y in ((fx0 - 0.15, 1.25, 0.9), (fx0 + 0.05, 1.05, 3.4), (fx0 - 0.25, 1.2, 6.2), (fx1 + 0.15, 1.3, 0.8), (fx1 - 0.05, 1.0, 3.2), (fx1 + 0.3, 1.2, 6.0)):
        m.boulder((sx, y, -57.9), r, ROCK[rng.randrange(5)], CLIFF_MOSS[rng.randrange(3)], squash=(0.95, 1.5, 1.0), detail=2, cover=0.6)
    for k in range(5):
        m.boulder((fx0 + 0.9 + k * 1.15, top * 0.47, -57.75), 0.75, ROCK[k % 5], squash=(1.1, 0.5, 1.0))
        m.boulder((fx0 + 0.9 + k * 1.15, top - 0.3, -58.4), 0.8, ROCK[(k + 2) % 5], squash=(1.1, 0.45, 1.0))
    # Boulders at the falls' foot and fallen ones under the cliffs, outside the wild area's edge (x +-19.5, z -55.5).
    for x, z, r in ((-10.9, -56.2, 0.8), (-5.1, -56.3, 0.85), (-9.7, -55.9, 0.4), (-6.5, -55.9, 0.36), (-12.0, -56.1, 0.5), (-4.0, -56.1, 0.45),
                    (-20.7, -47.6, 0.85), (-20.5, -31.0, 0.75), (-20.1, -23.4, 0.6), (20.5, -27.4, 0.75), (20.8, -34.6, 0.9), (20.6, -47.4, 0.8),
                    (8.4, -56.5, 0.75), (9.5, -56.2, 0.4), (15.4, -56.5, 0.85), (2.6, -56.4, 0.5), (-14.6, -56.4, 0.8), (-15.8, -56.1, 0.4)):
        m.boulder((x, r * 0.3, z), r, RIVER_STONE[rng.randrange(6)] if -12.5 < x < -3.5 else ROCK[rng.randrange(5)],
                  CLIFF_MOSS[rng.randrange(3)] if r > 0.45 else "", detail=2 if r > 0.45 else 1)
    # Rubble along the foot of the north wall, so it does not meet the lawn in one line.
    for x in (-18.4, -17.2, -13.3, -1.9, -0.6, 0.9, 4.0, 5.3, 6.9, 10.8, 12.3, 13.7, 17.0, 18.3):
        r = rng.uniform(0.28, 0.6)
        m.boulder((x + rng.uniform(-0.3, 0.3), r * 0.15, rng.uniform(-57.0, -56.5)), r, ROCK[rng.randrange(5)], detail=0)
    water = Model("FallsWater")
    _falls_water(water, fx0 + 0.55, fx1 - 0.55, top, -57.5)
    return [m.finish(), water.finish()]


# ===================================================================== the valley round the place
def valley() -> list:
    """The valley the town sits in (stands at (0, 0); scenery only): wide green slopes rising east
    and west beyond the place's ground, a far skirt of grass so no edge shows, and far ridges (Ember River
    and Lynn mountains' kind) in the haze north and south."""
    m = Model("Valley", 1960)
    grass, slope_c, far = "3d6b3c", "35603a", "4f7a74"
    m.span((-220.0, 220.0), (-0.12, -0.06), (-240.0, 200.0), grass)
    for side in (-1, 1):
        for k in range(6):
            z0, z1 = -90.0 + k * 30.0, -60.0 + k * 30.0
            x0 = side * (38.0 + 3.0 * math.sin(k * 1.7))
            x1 = side * 110.0
            m.slab([(x0, -0.05, z0), (x0, -0.05, z1), (x1, 22.0 + 6.0 * math.sin(k), z1), (x1, 18.0 + 6.0 * math.cos(k), z0)], 0.1,
                   [slope_c, grass][k % 2])
    rng = random.Random(7)
    for end, zc in ((-1, -150.0), (1, 130.0)):
        for k in range(9):
            x = -160.0 + k * 40.0 + rng.uniform(-10.0, 10.0)
            h = rng.uniform(25.0, 50.0)
            m.cylinder((x, -0.2, zc + rng.uniform(-15.0, 15.0)), rng.uniform(30.0, 45.0), h, [far, "5a8076", "47706c"][k % 3],
                       top=rng.uniform(3.0, 8.0), sides=6, smooth=True)
    return [m.finish()]


# ===================================================================== the Bridge Days market
def market() -> list:
    """The Bridge Days market (origin (8.3, -12.2), facing south): stalls "Quilts", "Honey" and
    "Apples" with striped awnings and goods on their counters, the apple-butter kettle on its tripod
    over a glowing fire, and a line of bunting over the stalls on two poles."""
    m = Model("Market", 2026)
    stalls = [(-3.4, "e07aa6", "Quilts"), (0.0, "e8c13a", "Honey"), (3.4, "9a3f2e", "Apples")]
    for x, col, name in stalls:
        m.box((x, 0.5, 0.2), (2.3, 1.0, 0.7), "b08a5a")
        m.box((x, 1.02, 0.2), (2.4, 0.05, 0.8), "c49a5a")
        for k in range(6):
            m.box((x - 1.0 + k * 0.4, 0.5, 0.56), (0.02, 0.95, 0.02), "8a6a46")
        for sx in (-1.15, 1.15):
            for sz in (-0.55, 0.55):
                high = 2.4 if sz < 0 else 2.12  # under the awning, which slopes down to the front
                m.box((x + sx, high / 2, sz), (0.08, high, 0.08), "8a6a46")
        for k in range(8):
            c = col if k % 2 == 0 else CREAM
            m.slab([(x - 1.3 + k * 0.325, 2.45, -0.7), (x - 1.3 + (k + 1) * 0.325, 2.45, -0.7),
                    (x - 1.3 + (k + 1) * 0.325, 2.05, 0.95), (x - 1.3 + k * 0.325, 2.05, 0.95)], 0.03, c)
        for k in range(9):
            m.box((x - 1.2 + k * 0.3, 2.0, 0.96), (0.2, 0.2, 0.02), col if k % 2 else CREAM, roll=45.0)
        # The name on the counter's front: under the awning's edge the bunting would hang before it.
        m.box((x, 0.52, 0.59), (1.4, 0.4, 0.05), "f4ead0")
        m.words(name, (x, 0.52, 0.62), 0.24, "3a2a1a", 0.015, max_width=1.25)
    # Goods: folded quilts, honey jars, apple crates.
    q = ["e07aa6", "f3ecef", "c95a8a", "3d8fa0", "f5b8d0"]
    for k in range(6):
        m.box((-4.2 + (k % 3) * 0.55, 1.1 + (k // 3) * 0.1, 0.25), (0.5, 0.1, 0.45), q[k % 5])
    m.box((-3.4, 1.4, -0.45), (1.9, 0.75, 0.04), "e07aa6")
    for i in range(4):
        for j in range(2):
            m.box((-3.4 - 0.75 + i * 0.5 + 0.22, 1.25 + j * 0.37, -0.42), (0.23, 0.18, 0.02), q[(i + j * 2 + 1) % 5])
    for k in range(10):
        x = -0.85 + (k % 5) * 0.4
        z = 0.05 + (k // 5) * 0.32
        m.cylinder((x, 1.05, z), 0.08, 0.17, "e8a82a", sides=8)
        m.cylinder((x, 1.22, z), 0.085, 0.04, "f2ede2", sides=8)
    for k in range(3):
        cx = 2.75 + k * 0.65
        m.box((cx, 1.15, 0.2), (0.55, 0.22, 0.45), "a07a4a")
        for j in range(6):
            m.ball((cx - 0.15 + (j % 3) * 0.15, 1.3, 0.1 + (j // 3) * 0.18), 0.075, ["c8352a", "d94a2f", "9cc43a"][(j + k) % 3],
                   segments=8)
    # The kettle on its tripod over a glowing fire, at (14.2, -12.6) = (5.9, -0.4) here.
    kx, kz = 5.9, -0.4
    for k in range(3):
        a = k / 3 * math.tau
        m.beam((kx + 0.55 * math.cos(a), 0.0, kz + 0.55 * math.sin(a)), (kx, 1.6, kz), 0.07, CEDAR)
    m.beam((kx, 1.6, kz), (kx, 1.25, kz), 0.02, IRON)
    m.ball((kx, 1.05, kz), 0.28, IRON, squash=(1.0, 0.8, 1.0), segments=10)
    m.cylinder((kx, 1.15, kz), 0.22, 0.06, "6b3a1a", sides=10)
    for k in range(7):
        a = k / 7 * math.tau
        m.box((kx + 0.32 * math.cos(a), 0.06, kz + 0.32 * math.sin(a)), (0.35, 0.08, 0.1), "5a4630", yaw=math.degrees(-a))
    # The fire licks up under the hanging kettle, bright enough to read at night from the camera.
    m.blob((kx, 0.12, kz), 0.26, "ff9a3a", squash=(1.2, 0.6, 1.2), wobble=0.3, slot=GLOW)
    for k in range(3):
        a = k / 3 * math.tau + 0.4
        m.blob((kx + 0.1 * math.cos(a), 0.38, kz + 0.1 * math.sin(a)), 0.12, "ffb347", squash=(1.0, 2.2, 1.0), wobble=0.3, slot=GLOW)
    m.blob((kx, 0.5, kz), 0.1, "ffd640", squash=(1.0, 2.0, 1.0), wobble=0.3, slot=GLOW)
    # Bunting over the stalls on two poles (z -10.3 = 1.9 here).
    for px in (-4.8, 4.8):
        m.cylinder((px, 0.0, 1.9), 0.06, 3.3, "8a6a46", sides=6)
        m.ball((px, 3.35, 1.9), 0.08, "d9b45a", segments=6)
    bunting(m, (-4.8, 3.2, 1.9), (4.8, 3.2, 1.9), sag=0.5)
    m.box((0.0, 2.68, 1.9), (1.8, 0.4, 0.04), "f4ead0")
    m.words("Bridge Days!", (0.0, 2.68, 1.93), 0.22, "9a3f2e", 0.015, max_width=1.65)
    return [m.finish()]


def river_shores() -> list:
    """The Tide River's gravel shores past the town's wall, in the place's metres (stands at (0, 0))."""
    m = Model("DoeShores", 1605)
    # The Tide River's gravel shores, both sides, with stones along the water.
    near = [(-38.0, 17.0), (-30.0, 17.35), (-22.0, 17.75), (-14.0, 17.95), (-6.0, 18.05), (0.0, 18.1), (6.0, 17.9), (12.0, 17.55), (20.0, 17.3), (28.0, 17.6), (38.0, 18.3)]
    far = [(38.0, 28.55), (28.0, 27.85), (20.0, 27.35), (12.0, 27.6), (6.0, 27.95), (0.0, 28.2), (-6.0, 28.05), (-14.0, 27.8), (-22.0, 27.5), (-30.0, 27.05), (-38.0, 26.7)]
    for k, line in enumerate((near, far)):
        fine = [(a[0] + (b[0] - a[0]) * t / 6, a[1] + (b[1] - a[1]) * t / 6) for a, b in zip(line, line[1:]) for t in range(6)] + [line[-1]]
        m.shore(fine, [1.15] * len(fine), "d3c29b", "8f8468", seed=60 + k)
    for k in range(34):
        x = -24.0 + k * 1.45 + m.rng.uniform(-0.5, 0.5)
        z = 17.75 + m.rng.uniform(-0.25, 0.35)
        if abs(x) < 3.6 or abs(x + 14.25) < 1.0:
            continue
        r = m.rng.uniform(0.12, 0.34)
        m.blob((x, r * 0.2, z), r, RIVER_STONE[m.rng.randrange(6)], squash=(1.3, 0.65, 1.0), wobble=0.14, detail=0 if r < 0.24 else 1, fade="5f665f")
    return [m.finish()]


# ===================================================================== the town's dressing
LANTERNS = [(-2.2, 14.6), (2.2, 14.6), (-2.2, -6.0), (13.0, 1.3), (-13.0, 0.95), (2.2, 5.0)]
SIGNPOST = (-2.9, 12.6)


def town_dressing() -> list:
    """The town's small fixed things in the place's metres (stands at (0, 0)): the lantern posts
    (their glass glows at night), bunting across Main Street, the signpost's town arms, and every
    plaque and board with words: "Old Bridge. Walk slow.", "Help ring", "Come in! New stuff!",
    "Water Gym. Leader: Marlo", "Deep water. Stay back.". Each post that could be walked into has a
    blocking prop of its own in place.gd."""
    m = Model("TownDressing", 1603)
    # Each lamp its own glow surface, so each lights its own pool on the ground.
    for (x, z), slot in zip(LANTERNS, kit.LAMPS):
        lantern_post(m, x, z, slot=slot)
    # Bunting across Main Street at z -3.2 on two poles.
    for px in (-2.1, 2.1):
        m.cylinder((px, 0.0, -3.2), 0.06, 3.6, "8a6a46", sides=6)
        m.ball((px, 3.65, -3.2), 0.08, "d9b45a", segments=6)
    bunting(m, (-2.1, 3.45, -3.2), (2.1, 3.45, -3.2), sag=0.35, step=0.34, seed=2)
    # The signpost's arms over the shared post (the kit draws the post and its panel).
    sx, sz = SIGNPOST
    m.cylinder((sx, 0.0, sz - 0.35), 0.07, 3.0, "8a6a46", sides=6)
    arms = [("Hearthfield 4", -8.0, 2.65, "3d8fa0"), ("Fernwick 24", 172.0, 2.25, "d8642f")]
    for text, yaw, y, col in arms:
        a = math.radians(yaw)
        ox, oz = 0.75 * math.cos(a), -0.75 * math.sin(a)
        m.box((sx + ox, y, sz - 0.35 + oz), (1.5, 0.3, 0.05), col, yaw=yaw)
        tip_x, tip_z = sx + 1.55 * math.cos(a), sz - 0.35 - 1.55 * math.sin(a)
        m.quad([(tip_x - 0.05 * math.sin(a), y + 0.15, tip_z - 0.05 * math.cos(a)), (tip_x - 0.05 * math.sin(a), y - 0.15, tip_z - 0.05 * math.cos(a)),
                (tip_x + 0.2 * math.cos(a), y, tip_z - 0.2 * math.sin(a))], col)
        # The letters face south whichever way the arm points; they stand on its south face.
        face = yaw if abs(yaw) < 90 else yaw - 180.0
        f = math.radians(face)
        m.words(text, (sx + ox + 0.026 * math.sin(f), y, sz - 0.35 + oz + 0.026 * math.cos(f)), 0.15, "f4f0e4", 0.012,
                max_width=1.35, yaw=face)
    # A little trail picture beside "Fernwick": a green track with two trees.
    m.box((sx - 0.95, 1.85, sz - 0.33), (0.5, 0.32, 0.04), "f4ead0")
    m.box((sx - 0.95, 1.8, sz - 0.3), (0.44, 0.05, 0.01), "8a6a46")
    for k in (-1, 1):
        m.quad([(sx - 0.95 + k * 0.13, 1.88, sz - 0.3), (sx - 0.95 + k * 0.13 - 0.06, 1.82, sz - 0.3),
                (sx - 0.95 + k * 0.13 + 0.06, 1.82, sz - 0.3)], "2f5a3c")
    # Plaques and boards.
    board(m, 3.4, 1.65, 14.9, 1.05, 0.56, ["Old Bridge.", "Walk slow."], posts=1, size=0.175)
    board(m, -12.35, 1.1, -3.0, 1.05, 0.58, ["Deep water.", "Stay back."], posts=1, size=0.18, yaw=0.0)
    # The life-ring post by the river (8.2, 14.8).
    m.box((8.2, 0.75, 14.8), (0.14, 1.5, 0.14), CEDAR)
    for k in range(16):
        a0, a1 = k / 16 * math.tau, (k + 1) / 16 * math.tau
        m.beam((8.2 + 0.3 * math.cos(a0), 1.05 + 0.3 * math.sin(a0), 14.9), (8.2 + 0.3 * math.cos(a1), 1.05 + 0.3 * math.sin(a1), 14.9),
               0.11, "e8742f" if (k // 2) % 2 == 0 else CREAM)
    m.words("Help ring", (8.2, 1.58, 14.88), 0.1, "3a2a1a", 0.01)
    m.box((8.2, 1.58, 14.86), (0.6, 0.15, 0.02), "f4ead0")
    # The shop's chalkboard (11.5, -3.3), an A-frame facing the cross path.
    cx, cz = 11.5, -3.3
    m.slab([(cx - 0.35, 0.0, cz + 0.25), (cx + 0.35, 0.0, cz + 0.25), (cx + 0.35, 1.0, cz), (cx - 0.35, 1.0, cz)], 0.04, "7a5636")
    m.slab([(cx - 0.3, 0.12, cz + 0.27), (cx + 0.3, 0.12, cz + 0.27), (cx + 0.3, 0.92, cz + 0.06), (cx - 0.3, 0.92, cz + 0.06)], 0.02, "2a3a32")
    m.slab([(cx - 0.35, 0.0, cz - 0.25), (cx + 0.35, 0.0, cz - 0.25), (cx + 0.35, 1.0, cz), (cx - 0.35, 1.0, cz)], 0.04, "7a5636")
    for text, y in (("Come in!", 0.68), ("New stuff!", 0.42)):
        m.words(text, (cx, y, cz + 0.12 + (0.92 - y) * 0.2), 0.1, "f4f4ec", 0.01)
    # The gym's banner pole (-6.2, -4.9): teal cloth with a foam wave.
    bx, bz = -6.2, -4.9
    m.cylinder((bx, 0.0, bz), 0.06, 3.3, "8a6a46", sides=6)
    m.box((bx + 0.35, 3.2, bz), (0.8, 0.05, 0.05), "8a6a46")
    m.box((bx + 0.35, 2.35, bz + 0.02), (0.65, 1.6, 0.03), "3d8fa0")
    for k in range(5):
        m.ball((bx + 0.1 + k * 0.13, 1.75 + 0.05 * (k % 2), bz + 0.05), 0.07, FOAM, squash=(1.0, 0.6, 0.3), segments=6)
    m.words("Water", (bx + 0.35, 2.85, bz + 0.045), 0.13, "f4f4ec", 0.01)
    m.words("Gym", (bx + 0.35, 2.65, bz + 0.045), 0.13, "f4f4ec", 0.01)
    m.words("Leader:", (bx + 0.35, 2.35, bz + 0.045), 0.1, "f4f4ec", 0.01)
    m.words("Marlo", (bx + 0.35, 2.18, bz + 0.045), 0.12, "ffd640", 0.01)
    return [m.finish()]


# ===================================================================== the gorge's dressing
## The gorge river's middle line as place.gd's terrain has it, with its half width; the falls' pool.
RIVER_LINE = [(-8.0, -50.0, 2.5), (-9.0, -46.0, 2.5), (-8.5, -42.0, 2.5), (-8.39, -41.1, 2.5), (-7.7, -34.6, 2.0), (-8.6, -33.0, 2.0),
              (-11.0, -30.0, 2.0), (-12.5, -22.0, 2.0), (-13.5, -18.0, 1.6)]
POOL = (-8.0, -52.85, 2.6)


def _river_banks(m: Model, white: Model) -> None:
    rng = random.Random(77)
    line = []
    for a, b in zip(RIVER_LINE, RIVER_LINE[1:]):
        n = max(int(math.dist(a[:2], b[:2]) / 0.8), 1)
        line += [tuple(a[c] + (b[c] - a[c]) * k / n for c in range(3)) for k in range(n)]
    line.append(RIVER_LINE[-1])
    for side in (-1, 1):
        edge = []
        for i, (x, z, half) in enumerate(line):
            a, b = line[max(i - 1, 0)], line[min(i + 1, len(line) - 1)]
            n = math.dist(a[:2], b[:2])
            edge.append((x - (b[1] - a[1]) / n * half * side, z + (b[0] - a[0]) / n * half * side))
        # Two runs, above and below the shoals.
        for low, high in ((-51.0, -40.4), (-34.8, -17.0)):
            run = [p for p in edge if low <= p[1] <= high]
            wide = [0.75 + 0.35 * math.sin(k * 0.9 + side) for k in range(len(run))]
            if side > 0:
                run.reverse()
            m.shore(run, wide, "bdb08d", "7f7a62", seed=70 + side)
            inner = [(x + (0.42 if side < 0 else -0.42) + rng.uniform(-0.1, 0.1), z) for x, z in run]
            white.foam(inner, 0.6, 0.034, 0.55)
            for x, z in run:
                for _ in range(2):
                    if rng.random() < 0.42 or math.dist((x, z), (-9.8, -27.4)) < 1.4 or math.dist((x, z), (-6.4, -46.4)) < 1.8:
                        continue
                    r = rng.choice((0.14, 0.18, 0.24, 0.34, 0.46))
                    at = (x + rng.uniform(-0.3, 0.3), z + rng.uniform(-0.3, 0.3))
                    if r > 0.3:
                        m.boulder((at[0], r * 0.1, at[1]), r * 1.1, RIVER_STONE[rng.randrange(6)], MOSS[rng.randrange(3)] if r > 0.4 else "", detail=1)
                    else:
                        m.blob((at[0], r * 0.1, at[1]), r, RIVER_STONE[rng.randrange(6)], squash=(1.3, 0.7, 1.0), wobble=0.1, detail=0, fade="565d55")
    # A riffle of stones and white water over each end of the river at the shoals.
    for x, z, half in ((-8.36, -41.25, 2.4), (-7.75, -34.4, 2.1)):
        for k in range(8):
            r = rng.choice((0.16, 0.22, 0.3, 0.38))
            at = (x - half + k * half / 3.5 + rng.uniform(-0.15, 0.15), z + rng.uniform(-0.3, 0.3))
            m.boulder((at[0], r * 0.05, at[1]), r, RIVER_STONE[rng.randrange(6)], squash=(1.35, 0.6, 1.0), detail=1)
        for off, wide, strength in ((0.0, 1.5, 0.9), (0.75, 1.1, 0.6)):
            white.foam([(x - half - 0.2 + k * (half + 0.2) / 4, z + off + 0.18 * math.sin(k * 2.1 + off)) for k in range(9)], wide, 0.06 + 0.01 * off, strength)
    # Stones where the river sets out from the pool's step, over its square end.
    for x, z, r in ((-5.55, -50.1, 0.45), (-5.9, -49.5, 0.3), (-5.2, -49.3, 0.34), (-10.75, -50.2, 0.42), (-10.9, -49.4, 0.3)):
        m.boulder((x, r * 0.1, z), r, RIVER_STONE[rng.randrange(6)], MOSS[rng.randrange(3)] if r > 0.4 else "", detail=2 if r > 0.4 else 1)
    px, pz, pr = POOL
    for k in range(26):
        a = -0.42 + k / 25 * (math.pi + 0.84)
        if 0.36 * math.pi < a < 0.68 * math.pi:
            continue  # the river runs out here
        r = rng.choice((0.2, 0.3, 0.42, 0.5))
        x, z = px + (pr + rng.uniform(-0.25, 0.3)) * math.cos(a), pz + (pr + rng.uniform(-0.25, 0.3)) * math.sin(a)
        m.boulder((x, r * 0.12, z), r * 1.1, RIVER_STONE[rng.randrange(6)], MOSS[rng.randrange(3)] if r > 0.25 else "", squash=(1.25, 0.75, 1.0),
                  detail=1 if r > 0.25 else 0)


def gorge_dressing() -> list:
    """The gorge's small fixed things in the place's metres (stands at (0, 0)): the map board, the
    weir at the millrace's head, the fishing spot, the shoals' sign, the trestle's sign, the fort's
    flag pole, campfire ring, cooking tripod and gate sign, and the falls' overlook rails and sign."""
    m = Model("GorgeDressing", 1604)
    # The map board (-3.0, -18.4): "You are here" over a little painted map.
    mx, mz = -3.0, -18.4
    for sx in (-0.6, 0.6):
        m.box((mx + sx, 0.9, mz), (0.12, 1.8, 0.12), CEDAR)
    m.box((mx, 1.35, mz + 0.05), (1.4, 0.9, 0.05), "e8dcc0")
    m.box((mx, 1.35, mz + 0.03), (1.5, 1.0, 0.04), CEDAR)
    m.slab([(mx - 0.75, 1.85, mz + 0.35), (mx + 0.75, 1.85, mz + 0.35), (mx + 0.75, 1.95, mz - 0.2), (mx - 0.75, 1.95, mz - 0.2)], 0.04, "7a5636")
    m.box((mx - 0.25, 1.3, mz + 0.085), (0.12, 0.7, 0.01), "6fbfbf")
    m.box((mx + 0.15, 1.3, mz + 0.085), (0.06, 0.7, 0.01), "b9ad94")
    m.box((mx + 0.4, 1.35, mz + 0.085), (0.25, 0.2, 0.01), "8a6a46")
    m.box((mx - 0.25, 1.62, mz + 0.085), (0.4, 0.06, 0.01), "f2ede2")
    m.ball((mx + 0.15, 1.05, mz + 0.09), 0.04, "e2524f", segments=6)
    m.words("You are here", (mx, 1.7, mz + 0.085), 0.09, "3a2a1a", 0.008, max_width=0.6)
    # The gorge river's and the pool's banks: gravel shores and stones, thick here and thin there; the shoals'
    # crossing stays clear.
    white = Model("GorgeFoam")
    _river_banks(m, white)
    # The weir at the race's head (-14.0, -17.6): a stone step with foam.
    for k in range(7):
        m.box((-15.8 + k * 0.6, 0.12, -17.6), (0.56, 0.3, 0.6), STONE[k % 6])
    white.foam([(-15.9 + k * 0.6, -17.1) for k in range(8)], 0.8, 0.06, 0.9)
    # The fishing spot (-4.6, -44.4): stool, bucket, rod on a stick, tackle box, plaque.
    m.cylinder((-4.6, 0.0, -44.4), 0.18, 0.4, "8a6a46", sides=8)
    m.cylinder((-4.0, 0.0, -44.6), 0.15, 0.3, "8d98a1", top=0.17, sides=10)
    m.cylinder((-4.0, 0.29, -44.6), 0.15, 0.02, SHALLOW, sides=10)
    m.beam((-5.0, 0.0, -44.2), (-5.1, 0.7, -44.3), 0.05, CEDAR)
    m.beam((-5.1, 0.6, -44.3), (-6.8, 1.6, -45.8), 0.025, "3a2a1a")
    m.beam((-6.8, 1.6, -45.8), (-7.0, 0.05, -46.0), 0.006, "f4f4ec")
    m.box((-4.2, 0.1, -44.0), (0.42, 0.2, 0.26), "9a3f2e")
    m.box((-4.2, 0.22, -44.0), (0.45, 0.05, 0.29), "c9583f")
    m.box((-4.2, 0.18, -43.86), (0.08, 0.08, 0.02), "e8c13a")
    for x0, y0, x1, y1 in ((-4.32, 0.24, -4.3, 0.33), (-4.3, 0.33, -4.1, 0.33), (-4.1, 0.33, -4.08, 0.24)):
        m.beam((x0, y0, -44.0), (x1, y1, -44.0), 0.03, IRON)
    board(m, -2.9, 0.85, -45.4, 0.75, 0.38, ["Fish here.", "Let them go."], posts=1, size=0.1, yaw=-20.0)
    # The shoals' sign by the first stone.
    board(m, -12.6, 0.8, -36.4, 0.7, 0.32, ["Step on", "the stones."], posts=1, size=0.09, yaw=10.0)
    # The trestle's sign (4.8, -40.4).
    board(m, 4.8, 1.0, -40.4, 0.95, 0.36, ["Old Rail Line"], posts=2, size=0.15)
    # The fort: flag pole, campfire ring, cooking tripod, gate sign.
    fx, fz = 10.0, -27.5
    m.cylinder((fx, 0.0, fz), 0.07, 5.2, "8a6a46", sides=6)
    # The flag blows out over the yard: a blue cloth in soft folds with a cream band and star, swallow-tailed.
    folds = 7
    def fly(k: int, up: float) -> tuple:
        t = k / folds
        return (fx + 0.07 + 1.35 * t, 4.95 - up * (0.85 - 0.12 * t) - 0.16 * t * t, fz + 0.2 * t + 0.13 * math.sin(t * 7.5) * t ** 0.5)
    for k in range(folds):
        for u0, u1, hue in ((0.0, 0.36, "3d6fa0"), (0.36, 0.64, "f2ede2"), (0.64, 1.0, "3d6fa0")):
            if k == folds - 1 and hue == "f2ede2":
                continue
            m.quad([fly(k, u1), fly(k + 1, u1), fly(k + 1, u0), fly(k, u0)], hue)
    m.ball((fx, 5.25, fz), 0.07, "d9b45a", segments=6)
    cx, cz = 7.0, -31.5
    for k in range(9):
        a = k / 9 * math.tau
        m.blob((cx + 0.55 * math.cos(a), 0.1, cz + 0.55 * math.sin(a)), 0.16, STONE[k % 6], squash=(1.0, 0.7, 1.0), wobble=0.2)
    for k in range(4):
        a = k / 4 * math.pi + 0.3
        m.beam((cx - 0.35 * math.cos(a), 0.08, cz - 0.35 * math.sin(a)), (cx + 0.35 * math.cos(a), 0.08, cz + 0.35 * math.sin(a)), 0.1, "5a4630")
    m.blob((cx, 0.15, cz), 0.22, "ff9a3a", squash=(1.1, 0.7, 1.1), wobble=0.3, slot=GLOW)
    m.blob((cx, 0.32, cz), 0.1, "ffd640", squash=(1.0, 1.5, 1.0), wobble=0.3, slot=GLOW)
    for k in range(3):
        a = k / 3 * math.tau
        m.beam((cx + 0.7 * math.cos(a), 0.0, cz + 0.7 * math.sin(a)), (cx, 1.4, cz), 0.06, CEDAR)
    m.beam((cx, 1.4, cz), (cx, 0.75, cz), 0.015, IRON)
    m.ball((cx, 0.6, cz), 0.18, IRON, squash=(1.0, 0.8, 1.0), segments=8)
    board(m, 8.6, 1.2, -29.0, 1.2, 0.5, ["Old Fort.", "Long ago,", "folks met here."], posts=2, size=0.1, yaw=-90.0)
    # The falls' overlook: rails from x -4.1 to -0.9 at z -54.9, and its sign.
    for k in range(5):
        x = -4.1 + k * 0.8
        m.box((x, 0.5, -54.9), (0.1, 1.0, 0.1), CEDAR)
    m.box((-2.5, 0.98, -54.9), (3.3, 0.08, 0.08), CEDAR)
    m.box((-2.5, 0.6, -54.9), (3.3, 0.06, 0.06), DARK)
    board(m, -0.4, 1.05, -55.0, 0.95, 0.42, ["The Falls"], posts=1, size=0.17)
    return [m.finish(), white.finish()]


# ===================================================================== the gorge's named scenes
## Where the gorge's named scenes stand (the place's metres); place.gd's blocking posts and props use
## the same spots (keep them together).
RUIN = (13.6, -48.6)
DOCK = (-6.4, -46.4)
SWING = (-12.9, -31.4)
LODGE = (-14.2, -25.0)
ROPE_Z = -51.2
ROPE_X = (-13.8, 0.8)


def old_mill_ruins() -> list:
    """The old mill's ruins in the place's metres (stands at (0, 0)): an L of broken mossy stone walls with
    an empty window, its fallen wheel, a millstone on its side, rotten beams and a sapling growing inside.
    A landmark of its own (as the swimming hole), so a view that does not see it does not draw it."""
    m = Model("OldMillRuins", 2207)
    rng = random.Random(207)
    rx, rz = RUIN
    # --- the old mill's ruins: the north wall (2.2 m, an empty window), the east wall stepping down,
    # and a low west stub; stones on both faces, moss on top, ivy down the north wall.
    def wall(a: tuple, b: tuple, h0: float, h1: float, seed: int) -> None:
        length = math.dist(a, b)
        n = max(int(length / 0.5), 1)
        for k in range(n):
            t = (k + 0.5) / n
            x, z = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            h = h0 + (h1 - h0) * t + rng.uniform(-0.25, 0.15)
            rows = max(int(h / 0.32), 1)
            for row in range(rows):
                y = 0.16 + row * 0.32
                if y > h:
                    break
                m.box((x + rng.uniform(-0.04, 0.04), y, z + rng.uniform(-0.04, 0.04)), (0.48, 0.3, 0.55),
                      STONE[(k * 3 + row * 5 + seed) % 6], yaw=math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) * -1.0,
                      bevel=0.03)
            m.blob((x, h + 0.08, z), 0.3, MOSS[(k + seed) % 3], squash=(1.2, 0.35, 1.1), wobble=0.3, detail=0)
    wall((rx - 2.6, rz - 2.9), (rx - 0.6, rz - 2.9), 2.0, 2.3, 0)
    wall((rx + 0.6, rz - 2.9), (rx + 2.9, rz - 2.9), 2.3, 1.9, 1)
    m.box((rx, 0.7, rz - 2.9), (1.25, 1.4, 0.55), STONE[2], bevel=0.03)
    m.box((rx, 2.15, rz - 2.9), (1.3, 0.2, 0.6), "7a6f60")
    wall((rx + 2.9, rz - 2.6), (rx + 2.9, rz + 0.4), 1.8, 0.9, 2)
    wall((rx + 2.9, rz + 0.9), (rx + 2.9, rz + 2.6), 0.6, 0.3, 3)
    wall((rx - 2.6, rz - 2.6), (rx - 2.6, rz - 0.8), 0.9, 0.4, 4)
    for k in range(9):
        x = rx - 2.3 + k * 0.42
        drop = rng.uniform(0.6, 1.5)
        m.beam((x, 2.25, rz - 2.6), (x + rng.uniform(-0.1, 0.1), 2.25 - drop, rz - 2.6), 0.05, MOSS[k % 3])
        m.blob((x, 2.25 - drop, rz - 2.58), 0.12, LEAF[k % 3], squash=(1.0, 1.3, 0.6), wobble=0.3, detail=0)
    # The fallen wheel against the east wall: a broken rim, spokes and mossy paddles.
    wx, wy, wz = rx + 2.35, 1.0, rz - 0.6
    for k in range(10):
        a0, a1 = k / 12 * math.tau, (k + 1) / 12 * math.tau
        p0 = (wx - 0.1 * math.cos(a0), wy + 1.0 * math.sin(a0), wz + 1.0 * math.cos(a0))
        p1 = (wx - 0.1 * math.cos(a1), wy + 1.0 * math.sin(a1), wz + 1.0 * math.cos(a1))
        m.beam(p0, p1, 0.12, CEDAR)
        if k % 2 == 0:
            m.box(p0, (0.08, 0.3, 0.45), DARK, pitch=math.degrees(-a0))
    for k in range(4):
        a = k / 4 * math.pi + 0.3
        m.beam((wx, wy, wz), (wx - 0.1 * math.cos(a), wy + 0.95 * math.sin(a), wz + 0.95 * math.cos(a)), 0.07, DARK)
    m.cylinder((wx - 0.15, wy, wz), 0.14, 0.4, IRON, sides=8, axis="x")
    # A millstone on its side, half sunk, and fallen beams.
    m.cylinder((rx - 0.6, 0.0, rz + 0.4), 0.62, 0.28, "9b9184", sides=14, axis="south")
    m.cylinder((rx - 0.6, 0.0, rz + 0.45), 0.12, 0.3, "6d675e", sides=8, axis="south")
    m.beam((rx - 2.0, 0.1, rz - 1.4), (rx + 0.6, 0.18, rz - 2.2), 0.22, "7a5636")
    m.beam((rx + 1.0, 0.1, rz + 1.6), (rx - 0.6, 0.85, rz - 1.9), 0.2, "5a4a38")
    m.blob((rx + 0.3, 0.06, rz - 1.2), 0.5, MOSS[1], squash=(1.4, 0.2, 1.0), wobble=0.3, detail=0)
    # A sapling growing inside the walls.
    m.beam((rx + 0.9, 0.0, rz - 1.7), (rx + 1.0, 1.8, rz - 1.6), 0.07, "7a5636")
    for k in range(5):
        a = k / 5 * math.tau
        m.blob((rx + 1.0 + 0.35 * math.cos(a), 1.75 + (k % 2) * 0.25, rz - 1.6 + 0.35 * math.sin(a)), 0.32, ["6e9a48", "5f8a3a"][k % 2],
               squash=(1.0, 0.7, 1.0), wobble=0.25, detail=0)
    board(m, rx - 2.9, 0.75, rz + 1.6, 0.9, 0.36, ["Old Mill"], posts=1, size=0.14, yaw=-30.0)
    return [m.finish()]


def gorge_scenes() -> list:
    """The gorge's north scenes in the place's metres (stands at (0, 0)): the fishing dock with a rowboat
    tied to it, and the step where the falls' pool spills into the river."""
    m = Model("GorgeScenes", 2208)
    rng = random.Random(208)
    # --- the fishing dock: plank deck on posts out over the water, a rowboat tied to its end.
    dx, dz = DOCK
    for k in range(9):
        x = dx + 0.2 - k * 0.3
        m.box((x, 0.42, dz), (0.27, 0.06, 1.3), ["9a7650", "8a6644", "a8825a"][k % 3], yaw=rng.uniform(-2, 2))
    for x in (dx + 0.1, dx - 2.3):
        for sz in (-0.6, 0.6):
            m.cylinder((x, -0.4, dz + sz), 0.08, 1.15, "5a4a38", sides=6)
    m.box((dx - 1.05, 0.33, dz - 0.6), (2.6, 0.1, 0.08), DARK)
    m.box((dx - 1.05, 0.33, dz + 0.6), (2.6, 0.1, 0.08), DARK)
    bx, bz = dx - 2.6, dz + 1.3
    hull = [(-1.3, 0.0), (-0.9, 0.42), (0.0, 0.55), (0.9, 0.42), (1.3, 0.0)]
    for (ax, aw), (cx, cw) in zip(hull, hull[1:]):
        for side in (-1, 1):
            m.slab([(bx + ax, 0.05, bz + side * aw), (bx + cx, 0.05, bz + side * cw), (bx + cx, 0.38, bz + side * cw * 1.08),
                    (bx + ax, 0.38, bz + side * aw * 1.08)], 0.05, "3d7f8f")
    m.box((bx, 0.08, bz), (2.0, 0.06, 0.8), "7a5636")
    m.box((bx, 0.3, bz), (0.12, 0.05, 0.95), "9a7650")
    m.box((bx + 0.6, 0.3, bz), (0.12, 0.05, 0.75), "9a7650")
    m.box((bx, 0.4, bz), (2.4, 0.04, 0.04), CREAM)
    m.beam((bx - 0.3, 0.35, bz + 0.1), (bx + 0.9, 0.7, bz + 0.6), 0.04, "c49a5a")
    m.beam((bx + 1.2, 0.36, bz), (dx - 2.3, 0.45, dz + 0.6), 0.02, "e8dcc0")
    # --- the step where the falls' pool spills into the river: stones with foam between, over the seam of
    # the two waters.
    for k in range(10):
        x = -10.7 + k * 0.58
        z = -50.35 + 0.35 * math.cos((k - 4.5) * 0.5) + rng.uniform(-0.1, 0.1)
        m.boulder((x, 0.03, z), rng.uniform(0.26, 0.42), RIVER_STONE[rng.randrange(6)], squash=(1.15, 0.65, 0.95), detail=1)
    white = Model("StepFoam")
    for off, wide, strength in ((0.35, 1.0, 1.0), (0.9, 1.1, 0.6)):
        white.foam([(-10.5 + k * 0.55, -50.35 + off + 0.35 * math.cos((k - 4.5) * 0.5)) for k in range(10)], wide, 0.06 + 0.01 * off, strength)
    return [m.finish(), white.finish()]


def rope_bridge() -> list:
    """The rope bridge high over the gorge below the falls, in the place's metres (stands at (0, 0)): posts on rocks at
    both rims, two hand ropes, a sagging plank deck on two foot ropes. It fades over the tamer, as the trestle's deck."""
    m = Model("RopeBridge", 2209)
    rng = random.Random(209)
    xa, xb, h, sag = ROPE_X[0], ROPE_X[1], 3.6, 0.7
    for x in (xa, xb):
        m.boulder((x, 0.35, ROPE_Z), 0.95, ROCK[1], CLIFF_MOSS[1], squash=(1.1, 0.8, 1.1), detail=3)
        m.boulder((x + 0.75, 0.1, ROPE_Z + 0.55), 0.42, ROCK[3], detail=1)
        for sz in (-0.55, 0.55):
            m.beam((x, 0.6, ROPE_Z + sz), (x, h + 1.2, ROPE_Z + sz), 0.16, CEDAR)
        m.beam((x, h + 1.05, ROPE_Z - 0.6), (x, h + 1.05, ROPE_Z + 0.6), 0.12, CEDAR)
    steps = 18
    def rope_y(t: float, top: float) -> float:
        return top - sag * 4.0 * t * (1.0 - t)
    for sz, top in ((-0.5, h), (0.5, h), (-0.55, h + 1.0), (0.55, h + 1.0)):
        for k in range(steps):
            t0, t1 = k / steps, (k + 1) / steps
            m.beam((xa + (xb - xa) * t0, rope_y(t0, top), ROPE_Z + sz), (xa + (xb - xa) * t1, rope_y(t1, top), ROPE_Z + sz), 0.04,
                   "c4a676")
    for k in range(1, steps * 2):
        t = k / (steps * 2)
        x = xa + (xb - xa) * t
        y = rope_y(t, h) + 0.02
        m.box((x, y, ROPE_Z), (0.22, 0.04, 1.05), ["9a7650", "8a6644", "a8825a", "7a5636"][k % 4], yaw=rng.uniform(-3, 3))
        if k % 3 == 0:
            for sz in (-0.52, 0.52):
                m.beam((x, y, ROPE_Z + sz), (x, rope_y(t, h + 1.0), ROPE_Z + sz * 1.05), 0.02, "c4a676")
    return [m.finish()]


def swimming_hole() -> list:
    """The swimming hole in the place's metres (stands at (0, 0)): a rope swing hanging from the leaning
    sycamore over the water, and a beaver lodge of sticks against the west bank."""
    m = Model("SwimmingHole", 2209)
    rng = random.Random(209)
    # --- the rope swing from the leaning sycamore over the swimming hole.
    sx, sz = SWING
    m.beam((sx - 0.4, 5.4, sz), (sx, 1.3, sz), 0.035, "c4a676")
    m.box((sx, 1.27, sz), (0.55, 0.06, 0.16), "8a6a46")
    m.ball((sx - 0.02, 1.4, sz), 0.07, "c4a676", segments=6)
    m.beam((sx - 0.45, 5.4, sz - 0.1), (sx + 0.4, 5.5, sz + 0.1), 0.1, "ddd6c4")
    # --- the beaver lodge: a dome of sticks and mud half in the water against the west bank.
    lx, lz = LODGE
    m.blob((lx, 0.0, lz), 1.1, "5a4630", squash=(1.25, 0.75, 1.0), wobble=0.25, floor=0.0, fade="3a2c1e")
    for k in range(34):
        a = rng.uniform(0.0, math.tau)
        up = rng.uniform(0.05, 0.75)
        r = math.sqrt(max(1.0 - (up / 0.8) ** 2, 0.05))
        c = (lx + 1.3 * r * math.cos(a), up, lz + 1.05 * r * math.sin(a))
        b = rng.uniform(0, math.tau)
        m.beam((c[0] - 0.4 * math.cos(b), c[1] + rng.uniform(-0.1, 0.1), c[2] - 0.4 * math.sin(b)),
               (c[0] + 0.4 * math.cos(b), c[1] + rng.uniform(-0.1, 0.1), c[2] + 0.4 * math.sin(b)), 0.05,
               ["7a5636", "8a6a46", "5a4a38", "a08a6a"][k % 4])
    return [m.finish()]


# ===================================================================== the spring brook by the trail
## The brook's line (x, z) and its width at each point, from its spring by the old fort to the gorge
## river; the footbridge carries the trail over it at BRIDGE_AT (along the trail there).
BROOK = [(7.7, -25.5, 0.5), (6.9, -26.0, 0.8), (5.9, -26.6, 0.95), (4.7, -27.25, 1.0), (3.3, -27.55, 1.05),
         (1.5, -27.4, 1.05), (-0.3, -27.0, 1.0), (-1.8, -26.75, 1.1), (-3.3, -26.8, 1.2), (-4.9, -27.1, 1.15),
         (-6.6, -27.45, 1.2), (-8.2, -27.4, 1.5), (-9.6, -27.4, 2.0), (-10.4, -27.5, 2.6)]
BRIDGE_AT = (1.47, -27.4)
TRAIL_WAY = (0.2747, -0.9615)


def spring_brook() -> list:
    """The spring brook in the place's metres (stands at (0, 0)): water welling from mossy boulders by the
    old fort, running over the meadow to the gorge river between bank stones and moss; a cedar footbridge
    with two lanterns where the trail crosses it, and a toy waterwheel some child built in it."""
    m = Model("SpringBrook", 2501)
    rng = random.Random(501)
    # Points every half metre or so along the line, on a smooth curve.
    line, widths = [], []
    for i in range(len(BROOK) - 1):
        p0, p1, p2, p3 = (BROOK[max(i - 1, 0)], BROOK[i], BROOK[i + 1], BROOK[min(i + 2, len(BROOK) - 1)])
        for k in range(3):
            t = k / 3
            at3 = [0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                          + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(3)]
            line.append((at3[0], at3[1]))
            widths.append(at3[2])
    line.append(BROOK[-1][:2])
    widths.append(BROOK[-1][2])
    water = Model("BrookWater")
    water.brook(line, widths, 0.05, melt=0.7)
    # Bank stones either side, closer and bigger where it bends, with moss between; none under the bridge.
    for i in range(1, len(line) - 3):
        x, z = line[i]
        if math.dist((x, z), BRIDGE_AT) < 2.1:
            continue
        dx, dz = line[i + 1][0] - x, line[i + 1][1] - z
        n = math.hypot(dx, dz)
        for side in (-1, 1):
            if rng.random() < 0.18:
                continue
            off = side * (widths[i] / 2 + rng.uniform(0.0, 0.12))
            sx, sz = x - dz / n * off, z + dx / n * off
            mossy = rng.random() < 0.3
            m.blob((sx, 0.03, sz), rng.uniform(0.15, 0.27), MOSS[i % 3] if mossy else RIVER_STONE[rng.randrange(6)],
                   squash=(1.15, 0.45 if mossy else 0.7, 1.0), wobble=0.25, detail=0, floor=0.0)
    # Stones over the seam where the brook runs into the river, the water between them.
    for k, (x, z, r) in enumerate(((-9.75, -28.5, 0.3), (-10.0, -28.0, 0.2), (-9.7, -27.5, 0.26), (-10.05, -27.05, 0.18), (-9.8, -26.6, 0.27))):
        m.boulder((x, 0.03, z), r, RIVER_STONE[k], squash=(1.1, 0.6, 1.0), detail=1)
    # The spring: mossy boulders with the water spilling from a lip between them.
    for x, z, r in ((7.95, -24.95, 0.58), (7.45, -25.1, 0.32), (8.2, -25.5, 0.4)):
        m.blob((x, 0.2, z), r, STONE[int(x * 10) % 6], squash=(1.1, 0.95, 1.0), wobble=0.2, floor=0.0, fade="4a5046")
        m.blob((x, 0.2 + r * 0.72, z), r * 0.6, MOSS[1], squash=(1.2, 0.35, 1.1), wobble=0.3, detail=0)
    m.slab([(7.5, 0.34, -25.2), (7.9, 0.34, -25.5), (7.6, 0.06, -25.85), (7.15, 0.06, -25.5)], 0.03, SHALLOW)
    for k in range(4):
        m.blob((7.3 + k * 0.13, 0.07, -25.65 - 0.06 * k), 0.09, FOAM, squash=(1.2, 0.6, 1.0), wobble=0.3, detail=0)
    # The footbridge along the trail: cross planks on two stringers, a post at each corner, two rails.
    ex, ez = -TRAIL_WAY[1], TRAIL_WAY[0]
    def spot(across: float, along: float, y: float) -> tuple:
        return (BRIDGE_AT[0] + ex * across + TRAIL_WAY[0] * along, y, BRIDGE_AT[1] + ez * across + TRAIL_WAY[1] * along)
    yaw = -math.degrees(math.asin(TRAIL_WAY[0]))
    for k in range(9):
        m.box(spot(rng.uniform(-0.04, 0.04), -1.0 + k * 0.25, 0.075), (3.9, 0.05, 0.215), ["9a7048", "8c6440", "a87a50", "7e5a3a"][k * 3 % 4],
              yaw=yaw + rng.uniform(-1.0, 1.0))
    for side in (-1, 1):
        m.beam(spot(side * 1.75, -1.15, 0.03), spot(side * 1.75, 1.15, 0.03), 0.12, "4a3626")
        for end in (-1, 1):
            tall = 1.75 if side == end else 1.0
            m.box(spot(side * 2.0, end * 1.0, tall / 2), (0.15, tall, 0.15), CEDAR, yaw=yaw)
            m.box(spot(side * 2.0, end * 1.0, 0.08), (0.3, 0.16, 0.3), STONE[1], yaw=yaw)
        m.beam(spot(side * 2.0, -1.0, 0.86), spot(side * 2.0, 1.0, 0.86), 0.09, "8a6a46")
        m.beam(spot(side * 2.0, -1.0, 0.48), spot(side * 2.0, 1.0, 0.48), 0.06, "8a6a46")
        # A lantern on the tall post, each its own glow surface so it lights its own pool.
        m.box(spot(side * 2.0, side * 1.0, 1.98), (0.22, 0.34, 0.22), "ffb54a", yaw=yaw, slot=kit.LAMPS[0 if side < 0 else 1])
        m.box(spot(side * 2.0, side * 1.0, 1.79), (0.28, 0.05, 0.28), IRON, yaw=yaw)
        m.cylinder(spot(side * 2.0, side * 1.0, 2.15), 0.17, 0.16, IRON, top=0.03, sides=6)
    # The toy waterwheel: bright paddles on an axle between two forked sticks.
    wx, wz = -3.2, -26.8
    for sz in (-0.5, 0.5):
        m.beam((wx, 0.0, wz + sz), (wx, 0.5, wz + sz), 0.06, "8a6a46")
    m.beam((wx, 0.46, wz - 0.55), (wx, 0.46, wz + 0.55), 0.05, "5a4630")
    for k in range(6):
        a = k / 6 * math.tau
        m.box((wx + 0.2 * math.cos(a), 0.46 + 0.2 * math.sin(a), wz), (0.36, 0.03, 0.5), ["e2524f", "f2ede2", "3d8fa0"][k % 3],
              roll=-math.degrees(a))
    # The gorge river's paper lanterns (gorge-mist has their light): in this mesh, so they cost no draw call.
    for k, (x, z) in enumerate(GORGE_LANTERNS):
        _paper_lantern(m, x, z, 10.0 + 30.0 * k, 1.1)
    return [m.finish(), water.finish()]


# ===================================================================== the rivers' night light
## Where the paper lanterns float: on the Tide River by the bridge, on the millrace, on the gorge river and the
## falls' pool. Their light is in river-night and gorge-mist, the lanterns in a mesh of their own in river-night
## and in spring-brook's (one mesh of both would lose the light's alpha in the glTF; as props they cost 20
## more draw calls).
TIDE_LANTERNS = [(-5.6, 18.9), (5.2, 19.0), (-10.2, 20.0), (8.6, 18.8), (13.2, 20.8), (-14.6, 19.4), (-6.4, 25.4), (6.8, 26.0)]
RACE_LANTERNS = [(-14.25, -9.0), (-14.25, -3.4), (-14.25, 4.6), (-14.25, 11.8)]
GORGE_LANTERNS = [(-10.0, -30.9), (-8.5, -33.3), (-9.9, -43.6), (-8.2, -49.2), (-9.8, -52.6), (-7.7, -52.9), (-12.4, -23.6)]
## The strings of lanterns over Main Street (their z; place.gd gives each two blocking posts, x +-2.2).
STRINGS = [8.3, -9.25]
WARM = "ff9a3c"
TEAL_LIGHT = "23b8ae"
MOON = "a8d4ff"


def _paper_lantern(m: Model, x: float, z: float, yaw: float, size: float) -> None:
    """A paper lantern afloat: a lit amber box in a cedar frame on a small round raft."""
    c, n = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))

    def spot(a: float, y: float, b: float) -> tuple:
        return (x + size * (c * a + n * b), y * size, z + size * (c * b - n * a))
    m.cylinder((x, 0.0, z), 0.34 * size, 0.09 * size, "8a6a46", sides=8)
    m.box(spot(0.0, 0.31, 0.0), (0.36 * size, 0.42 * size, 0.36 * size), "ffa83a", yaw=yaw, slot=GLOW)
    thin = 0.04 * size
    for sx in (-0.19, 0.19):
        for sz in (-0.19, 0.19):
            m.box(spot(sx, 0.32, sz), (thin, 0.48 * size, thin), "5a4630", yaw=yaw)
        m.box(spot(0.0, 0.55, sx), (0.42 * size, thin, thin), "5a4630", yaw=yaw)
        m.box(spot(sx, 0.55, 0.0), (thin, thin, 0.42 * size), "5a4630", yaw=yaw)


def _lantern_string(m: Model, z: float) -> None:
    """A string of paper lanterns over Main Street at `z` between two cedar posts, amber and teal by
    turns, high enough to walk under."""
    for x in (-2.2, 2.2):
        m.box((x, 1.75, z), (0.13, 3.5, 0.13), CEDAR)
        m.box((x, 0.1, z), (0.3, 0.2, 0.3), STONE[0])
        m.box((x, 3.52, z), (0.2, 0.06, 0.2), "6b4a30")

    def sag(x: float) -> float:
        return 3.4 - 0.45 * (1.0 - (x / 2.2) ** 2)
    for k in range(8):
        a, b = -2.2 + k * 0.55, -1.65 + k * 0.55
        m.beam((a, sag(a), z), (b, sag(b), z), 0.025, "3a2c1e")
    for k in range(7):
        x = -1.65 + k * 0.55
        y = sag(x) - 0.2
        teal = k % 2 == 1
        m.cylinder((x, y - 0.13, z), 0.13, 0.26, "3fe8c8" if teal else "ffa83a", sides=7, slot=kit.FOX if teal else GLOW)
        m.cylinder((x, y + 0.13, z), 0.09, 0.05, "3a2c1e", sides=6)


def _lantern_light(m: Model, x: float, z: float, reach: float = 1.9) -> None:
    """A floating lantern's light on the water (BEAM): a warm ring and its streak towards the camera."""
    m.disc((x, 0.07, z), 0.95, 0.7, WARM, 0.8)
    m.mist([(x, z - 0.1), (x + 0.04, z + reach * 0.25), (x - 0.04, z + reach * 0.6), (x, z + reach)], 0.42, 0.075, WARM, rows=1,
           slot=kit.BEAM, strength=0.9, wave=0.0)


def _glints(m: Model, rng: random.Random, spots: list) -> None:
    """Moon glints on the water: small flat sparks of BEAM at `spots` (x, z, spread x, spread z, how many)."""
    for x, z, sx, sz, count in spots:
        for _ in range(count):
            m.disc((x + rng.uniform(-sx, sx), 0.08, z + rng.uniform(-sz, sz)), rng.uniform(0.18, 0.42), 0.06, MOON, 0.85, sides=4)


def river_night() -> list:
    """The Tide River's and Main Street's lanterns, in the place's metres (stands at (0, 0)): paper lanterns afloat
    on the Tide River and the millrace, lantern strings over the street; and the light at night (BEAM, not there by
    day): a teal glow along the water, moon glints, the lanterns' warm rings and streaks, and a
    low blue mist along the town's bank."""
    m = Model("DoeNight", 2601)
    rng = random.Random(601)
    m.mist([(-40.0, 21.6), (-22.0, 22.6), (-8.0, 23.0), (8.0, 22.9), (20.0, 22.2), (40.0, 23.8)], 10.5, 0.06, TEAL_LIGHT, rows=2,
           slot=kit.BEAM, strength=0.75, wave=0.0)
    m.mist([(-14.25, -16.4), (-14.25, -8.0), (-14.25, 4.0), (-14.25, 17.4)], 1.3, 0.06, TEAL_LIGHT, rows=1, slot=kit.BEAM, strength=0.9, wave=0.0)
    m.mist([(-30.0, 18.4), (-15.0, 18.9), (-5.0, 18.6), (5.0, 18.7), (15.0, 18.9), (30.0, 18.4)], 3.4, 0.5, "5f8fa8", rows=2,
           slot=kit.BEAM, strength=0.4)
    for x, z in TIDE_LANTERNS:
        _lantern_light(m, x, z)
    # The lantern strings' light on Main Street's boards.
    for z in STRINGS:
        for x, hue in ((-1.1, WARM), (0.0, TEAL_LIGHT), (1.1, WARM)):
            m.disc((x, 0.1, z), 1.5, 1.6, hue, 0.5)
    for x, z in RACE_LANTERNS:
        m.disc((x, 0.07, z), 0.5, 0.9, WARM, 0.85)
    _glints(m, rng, [(-9.0, 20.5, 6.0, 2.0, 14), (9.0, 20.5, 6.0, 2.0, 14), (-14.25, 0.0, 0.25, 14.0, 12)])
    lamps = Model("DoeLanterns")
    for k, (x, z) in enumerate(TIDE_LANTERNS):
        _paper_lantern(lamps, x, z, 10.0 + 25.0 * k, 1.25)
    for k, (x, z) in enumerate(RACE_LANTERNS):
        _paper_lantern(lamps, x, z, 15.0 + 35.0 * k, 1.0)
    for z in STRINGS:
        _lantern_string(lamps, z)
    return [lamps.finish(), m.finish()]  # the lanterns first: they cast the shadow, light casts none


def _rainbow(m: Model, middle: tuple, radius: float, wide: float, strength: float) -> None:
    """An arch of soft rainbow (the see-through Glass) round Godot `middle`, facing south."""
    bands = ["f08a86", "f6bf7a", "f7ec9a", "9ede9e", "8fc4ee", "bba4e6"]
    bm = bmesh.new()
    grid, tints = [], []
    for i in range(17):
        a = math.pi * (0.04 + 0.92 * i / 16)
        end = min(1.0, math.sin(a) * 1.5)
        line = []
        for j in range(8):
            r = radius - wide * j / 7
            line.append(bm.verts.new(kit.at(middle[0] + r * math.cos(a), middle[1] + r * math.sin(a), middle[2])))
            tints.append((*kit.colour(bands[min(max(j - 1, 0), 5)]), 0.0 if j in (0, 7) else strength * end))
        grid.append(line)
    for i in range(16):
        for j in range(7):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
    bm.verts.index_update()
    m.add(bm, "ffffff", kit.GLASS, tints=tints)


def gorge_mist() -> list:
    """Mist in the place's metres (stands at (0, 0); see-through, the Glass material): soft bands low
    over the gorge river, a thicker cloud of spray rising at the falls' pool, and a thin veil lying on
    the Tide River past the covered bridge. Each band fades out at its sides and ends."""
    m = Model("GorgeMist", 2311)
    m.mist([(-14.6, -15.5), (-13.6, -19.0), (-12.4, -23.5), (-11.2, -28.5), (-9.0, -32.0), (-8.0, -36.0), (-8.6, -41.0),
            (-9.0, -45.5), (-8.2, -49.5)], 4.2, 0.55, "e6f2f2", rows=3, strength=0.4)
    m.mist([(-11.5, -52.6), (-9.5, -53.4), (-8.0, -53.7), (-6.5, -53.4), (-4.5, -52.6)], 4.5, 1.3, "f2fafa", rows=3, strength=0.7)
    m.mist([(-11.6, -54.3), (-9.6, -54.8), (-8.0, -54.9), (-6.4, -54.8), (-4.4, -54.3)], 1.5, 0.9, "f6fbfb", rows=3)
    m.mist([(-44.0, 25.5), (-30.0, 26.4), (-16.0, 26.8), (16.0, 26.2), (30.0, 25.6), (44.0, 26.8)], 5.0, 0.45, "e6f2f2", rows=3)
    # A soft rainbow standing in the spray: bands of see-through light that melt into each other and fade at its feet.
    _rainbow(m, (-8.0, 0.7, -54.6), 2.1, 0.7, 0.5)
    # Fireflies over the gorge's grass and banks and the Tide River's town bank: tiny green-gold specks of Beam
    # light, there only at night (a Glow would hang as pale dots all day).
    rng = random.Random(311)
    spots = [(-6.0, -24.0), (6.0, -22.0), (-3.0, -36.0), (6.0, -40.0), (7.0, -50.0), (-15.0, -38.0), (-10.0, 15.5),
             (10.0, 15.5), (12.0, -46.0), (-4.0, -44.0)]
    for k in range(72):
        cx, cz = spots[k % len(spots)]
        x, z = cx + rng.uniform(-2.5, 2.5), cz + rng.uniform(-2.0, 2.0)
        m.box((x, rng.uniform(0.5, 1.8), z), (0.06, 0.06, 0.06), "a8e83a", yaw=rng.uniform(0, 90), slot=kit.BEAM)
    # The water's own light at night (all BEAM): a teal glow along the gorge river and the pool, a low blue
    # mist over it, moon glints, the floating lanterns' rings and streaks, the brook's faint glow.
    flow = [(-13.5, -17.6), (-12.5, -22.0), (-11.0, -29.6), (-8.6, -33.0), (-7.9, -37.5), (-8.5, -42.0), (-9.0, -46.0), (-8.0, -50.4)]
    m.mist(flow, 4.6, 0.06, TEAL_LIGHT, rows=2, slot=kit.BEAM, strength=0.8, wave=0.0)
    m.mist(flow, 5.6, 0.5, "5f8fa8", rows=2, slot=kit.BEAM, strength=0.35)
    m.disc((-8.0, 0.07, -52.8), 2.7, 2.5, TEAL_LIGHT, 0.9, sides=10)
    m.mist([(x, z) for x, z, _ in BROOK[1:]], 1.3, 0.075, TEAL_LIGHT, rows=1, slot=kit.BEAM, strength=0.8, wave=0.0)
    for x, z in GORGE_LANTERNS:
        _lantern_light(m, x, z, 1.5)
    _glints(m, rng, [(-8.2, -37.5, 2.6, 2.4, 12), (-10.6, -29.5, 1.0, 2.5, 8), (-8.6, -45.0, 1.4, 3.0, 8), (-8.0, -52.8, 1.6, 1.2, 8)])
    # A soft moonbeam slanting down through the falls' spray onto the pool, fading out all round.
    m.shaft((-6.4, 7.4, -54.6), (-8.0, 0.1, -52.9), 1.2, 3.0, "6fa8c8", 0.55)
    return [m.finish()]


# ===================================================================== Main Street's boardwalk
def boardwalk() -> list:
    """Main Street's boardwalk in the place's metres (stands at (0, 0)): warm cedar planks across the
    street from the bridge landing to the trailhead arch, laid flush on the ground (3 cm), with the
    ground showing in thin gaps, dark stringer edges, a few new pale planks and darker wet ones."""
    m = Model("Boardwalk", 2401)
    rng = random.Random(401)
    tones = ["9a7048", "8c6440", "a87a50", "7e5a3a", "946a44"]
    z, end, half = 15.9, -15.9, 1.3
    while z > end:
        w = rng.uniform(0.2, 0.26)
        tone = tones[rng.randrange(len(tones))]
        r = rng.random()
        if r < 0.05:
            tone = "c49a6a"
        elif r < 0.1:
            tone = "5e4430"
        m.box((rng.uniform(-0.03, 0.03), 0.012, z - w / 2), (half * 2 - rng.uniform(0.0, 0.08), 0.024, w - 0.03), tone,
              yaw=rng.uniform(-0.8, 0.8))
        z -= w
    for sx in (-1, 1):
        m.box((sx * (half + 0.06), 0.015, 0.0), (0.12, 0.03, 31.8), "4a3626")
    return [m.finish()]


kit.run({
    "covered-bridge": covered_bridge,
    "covered-bridge-roof": covered_bridge_roof,
    "mill-wheel": mill_wheel,
    "millrace": millrace,
    "bandstand": bandstand,
    "blockhouse": blockhouse,
    "trestle": trestle,
    "trestle-deck": trestle_deck,
    "town-edges": town_edges,
    "trail-arch": trail_arch,
    "gorge-cliffs": gorge_cliffs,
    "valley": valley,
    "market": market,
    "river-shores": river_shores,
    "town-dressing": town_dressing,
    "gorge-dressing": gorge_dressing,
    "gorge-scenes": gorge_scenes,
    "rope-bridge": rope_bridge,
    "old-mill-ruins": old_mill_ruins,
    "swimming-hole": swimming_hole,
    "spring-brook": spring_brook,
    "river-night": river_night,
    "boardwalk": boardwalk,
    "gorge-mist": gorge_mist,
}, "landmarks", casters=0.22, parts={"town-edges": [0.0], "gorge-dressing": [-41.0, -30.0], "gorge-cliffs": [-38.0]},
   stretches={"boardwalk": [0.0], "millrace": [-1.0], "town-dressing": [5.5], "river-night": [13.0]})
