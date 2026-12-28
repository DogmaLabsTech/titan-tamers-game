"""Builds Starfall Summit's meadow in headless Blender, as
assets/story/places/starfall-summit/<name>.glb:
- trail: the wild trail's own surface over the kit's plain strip: packed earth worn pale in the middle and damp at
  its broken edge, sunken slate, spruce roots, grass leaning over it. It follows TRAIL, the place's "wild_path"
  (tests/story/test_summit_meadow.gd checks it covers the strip);
- meadow-town / meadow-wild: the high meadow's small plants, in drifts: heather, oat grass, ferns, blueberry,
  flowers and small stones. Their spots are the place's own (the model's origin is the place's middle); they keep
  off the paths, the buildings, the tall grass (KEEP_TOWN, KEEP_WILD) and everything solid in place.gd (standing());
- cloud-bank: a low bank of cloud for the back of the fight stage.

Every blade and leaf is one triangle leaning out and facing up (the game looks down on them), coloured dark at its
foot and light at its tip. summit_import.gd gives these models no shadow: they are low, and a shadow pass would cost
as much as the plants themselves.

Run from the repo root, in headless Blender:
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/starfall-summit/blender/summit_meadow.py -- \
      --out assets/story/places/starfall-summit --blend-dir <scratch folder> [--only trail]
then assets/story/places/starfall-summit/blender/imports.sh.
"""

import math
import os
import re
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from summit_kit import *  # noqa: E402,F401,F403
from summit_kit import Model, at, run  # noqa: E402
from hearth_kit import MATERIAL_NAMES, colour, material  # noqa: E402

BUDGET = {"trail": (1200, 5200), "meadow-town": (1500, 6000), "meadow-wild": (2500, 7000), "cloud-bank": (400, 1500)}

# The place's "wild_path" (scripts/game/place_maps.gd) and the kit's strip's half width.
TRAIL = [(0.0, -16.0), (0.0, -28.0), (3.0, -42.0), (0.0, -54.0)]
TRAIL_HALF = 1.3
# Heights over the ground: the kit's strip lies at 0.02 and its corner discs reach 0.025.
TRAIL_UP = 0.034

# Where no plant grows: (x0, x1, z0, z1). Town: the paths, buildings, yards. Wild: the trail is kept clear by
# distance; the tall grass, the gardens' loop, the ruins, the shelter, the lookout, the spring.
KEEP_TOWN = [(-2.1, 2.1, -16.5, 17.0), (-13.7, 13.7, -3.1, 1.1), (-13.7, 13.7, 7.8, 12.0),
             (4.8, 12.4, -9.4, -2.6), (-13.2, -4.0, -14.0, -2.6), (-11.8, -4.8, 2.2, 8.4), (5.4, 11.8, 1.0, 8.4)]
KEEP_WILD = [(-14.2, -7.8, -33.2, -26.8), (7.8, 14.2, -23.7, -19.3), (-12.2, -5.8, -51.2, -44.8), (8.3, 13.7, -40.7, -35.3),
             (6.8, 17.4, -35.2, -24.8), (-18.2, -11.8, -54.0, -48.0), (-17.6, -10.6, -41.2, -36.8), (12.2, 15.8, -51.8, -48.2),
             (-18.0, -14.0, -47.0, -43.0)]


def standing() -> list:
    """The ground (x0, x1, z0, z1) under everything solid in place.gd (each "block"), but for bushes and rocks, which
    plants may lean on, and under the picnic's quilt: a prop that moves there moves its clear spot at the next build."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "place.gd"), encoding="utf-8") as f:
        text = f.read()
    number = r"(-?[\d.]+)"
    out = []
    for name, x, z, rest in re.findall(rf'"([\w-]+)(?:\.glb)?", (?:"at": )?Vector2\({number}, {number}\)([^\n]*)', text):
        block = re.search(rf'"block": Vector3\({number}, {number}, {number}\)', rest)
        if name == "star-picnic":
            wide, deep = 2.5, 2.3
        elif block is None or name.startswith(("rhodo", "azalea", "rock")):
            continue
        else:
            wide, deep = float(block[1]), float(block[3])
        turn = re.search(rf'"turn": {number}', rest)
        a = math.radians(float(turn[1])) if turn else 0.0     # the block turns with its prop
        wide, deep = (wide * abs(math.cos(a)) + deep * abs(math.sin(a)), wide * abs(math.sin(a)) + deep * abs(math.cos(a)))
        # the plants' own reach round their foot
        out.append((float(x) - wide / 2 - 0.6, float(x) + wide / 2 + 0.6, float(z) - deep / 2 - 0.6, float(z) + deep / 2 + 0.6))
    if len(out) < 20:
        raise SystemExit(f"SUMMIT: only {len(out)} solid things read from place.gd: has its way of writing changed?")
    return out


KEEP_STANDING = standing()


class Plants:
    """Triangles and quads with a colour at every corner, collected into one part of a Model."""

    def __init__(self, m: Model) -> None:
        self.m = m
        self.rng = m.rng
        self.verts: list = []
        self.faces: list = []
        self.cols: list = []

    def face(self, pts: list, cols: list) -> None:
        """One face through Godot points `pts` (x, up, south), facing up, a hex colour per corner."""
        (ax, _, az), (bx, _, bz), (cx, _, cz) = pts[0], pts[1], pts[2]
        if (bz - az) * (cx - ax) - (bx - ax) * (cz - az) < 0.0:
            pts, cols = pts[::-1], cols[::-1]
        start = len(self.verts)
        self.verts += [at(*p) for p in pts]
        self.faces.append(tuple(range(start, start + len(pts))))
        self.cols += cols

    def blade(self, x: float, z: float, angle: float, length: float, lean: float, width: float, foot: str, tip: str,
              up: float = 0.0) -> None:
        """A leaf from (x, z): `length` long, leaning `lean` (0 upright .. 1 flat) towards `angle`."""
        c, s = math.cos(angle), math.sin(angle)
        out, rise = length * math.sin(lean * math.pi / 2), length * math.cos(lean * math.pi / 2)
        self.face([(x - s * width, up + 0.01, z + c * width), (x + s * width, up + 0.01, z - c * width),
                   (x + c * out, up + rise, z + s * out)], [foot, foot, tip])

    def tuft(self, x: float, z: float, size: float, blades: int, foot: str, tips: list, width: float = 0.045) -> None:
        turn = self.rng.uniform(0.0, math.tau)
        for k in range(blades):
            a = turn + math.tau * k / blades + self.rng.uniform(-0.3, 0.3)
            self.blade(x + math.cos(a) * 0.04, z + math.sin(a) * 0.04, a, size * self.rng.uniform(0.7, 1.1),
                       self.rng.uniform(0.35, 0.72), width * size / 0.4, foot, self.rng.choice(tips))

    def bloom(self, x: float, up: float, z: float, r: float, hex_code: str, petals: int = 4, pointed: bool = False) -> None:
        """A small flower seen from above: a flat many-cornered face, a little cupped by its turn."""
        turn = self.rng.uniform(0.0, math.tau)
        if pointed:
            # Five pointed petals with a fold of violet shade at the throat.
            for k in range(5):
                a = turn + math.tau * k / 5
                self.face([(x, up, z)] + [(x + r * math.cos(a + side), up + 0.019, z + r * math.sin(a + side))
                                         for side in (-0.46, 0.46)],
                          [mix(hex_code, "823473", 0.56), hex_code, mix(hex_code, "fff8d8", 0.43)])
            return
        self.face([(x + math.cos(turn + math.tau * k / petals) * r, up + (0.02 if k % 2 else 0.0),
                    z + math.sin(turn + math.tau * k / petals) * r) for k in range(petals)],
                  [mix(hex_code, "fff2c5", 0.23) if k % 2 and r > 0.032 else hex_code for k in range(petals)])

    def done(self, name: str = "plants") -> None:
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        for slot in range(len(MATERIAL_NAMES)):
            me.materials.append(material(slot))
        uv = me.uv_layers.new(name="UVMap")
        for loop in me.loops:
            co = me.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = (co.x * 0.25, co.y * 0.25)
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        flat: list = []
        for loop in me.loops:
            flat += [*colour(self.cols[loop.vertex_index]), 1.0]
        attr.data.foreach_set("color", flat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.collection.objects.link(ob)
        self.m.parts.append(ob)


def mix(a: str, b: str, t: float) -> str:
    """The hex colour `t` of the way from a to b."""
    t = min(max(t, 0.0), 1.0)
    return "".join("%02x" % round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t) for i in (0, 2, 4))


def slab(p: Plants, x: float, z: float, r: float, up: float, hex_code: str, sides: int = 6, foot: float = 0.0) -> None:
    """A slate slab sunk in the ground: an uneven flat top and a darker bevel down to the earth at height `foot`."""
    turn, squash = p.rng.uniform(0.0, math.tau), p.rng.uniform(0.62, 0.95)
    ring = [r * p.rng.uniform(0.8, 1.12) for _ in range(sides)]
    def spot(k: int, grow: float, y: float) -> tuple:
        a = turn + math.tau * k / sides
        px, pz = math.cos(a) * ring[k % sides] * grow, math.sin(a) * ring[k % sides] * grow * squash
        c, s = math.cos(turn), math.sin(turn)
        return (x + px * c - pz * s, y, z + px * s + pz * c)
    light = mix(hex_code, "ffffff", 0.12)
    p.face([spot(k, 1.0, up) for k in range(sides)], [light if k % 3 else hex_code for k in range(sides)])
    # Carry the shadow on the bevel itself so the stones need no extra faces.
    dark = mix(hex_code, "2a2c34", 0.69)
    for k in range(sides):
        p.face([spot(k, 1.0, up), spot(k + 1, 1.0, up), spot(k + 1, 1.24 if foot else 1.16, foot), spot(k, 1.24 if foot else 1.16, foot)],
               [hex_code, hex_code, dark, dark])


# ================================================================ the trail
EARTH_WORN = "b48656"
EARTH_MID = "88563f"
EARTH_DAMP = "553f2c"
ROOT = "4a3526"
ROOT_LIGHT = "77583c"
SLABS = [SLATE, SLATE_LIGHT, SLATE_DARK, "8c95a1", "8a8378"]
OATS = ["dcb95e", "c9a046", "a89c42", "84923a"]
GREENS = ["6f9a44", "5a8838", "8aa04a"]


def trail_point(s: float) -> tuple:
    """The trail's middle `s` metres along it (a little past either end too): x, z, and its way (unit x, z)."""
    for i, ((ax, az), (bx, bz)) in enumerate(zip(TRAIL, TRAIL[1:])):
        length = math.hypot(bx - ax, bz - az)
        if s <= length or i == len(TRAIL) - 2:
            dx, dz = (bx - ax) / length, (bz - az) / length
            return ax + dx * s, az + dz * s, dx, dz
        s -= length
    raise ValueError("the trail has no stretch")


def trail_length() -> float:
    return sum(math.hypot(bx - ax, bz - az) for (ax, az), (bx, bz) in zip(TRAIL, TRAIL[1:]))


def wave(x: float, z: float, seed: float = 0.0) -> float:
    """A cheap smooth noise, -1..1."""
    return (math.sin(x * 1.9 + z * 1.1 + seed) + math.sin(z * 2.7 - x * 1.3 + seed * 2.1) + math.sin(x * 4.1 + z * 3.7 + seed * 0.7)) / 3.0


def trail() -> list:
    m = Model("Trail", seed=90)
    p = Plants(m)
    end = trail_length() + TRAIL_HALF + 0.1
    rows = int(end / 0.42)
    across = [-1.0, -0.94, -0.55, -0.18, 0.18, 0.55, 0.94, 1.0]     # flat past the strip's rim, then down
    grid: list = []
    for r in range(rows + 1):
        s = end * r / rows
        x, z, dx, dz = trail_point(s)
        # past the last corner the strip ends in a round: narrow towards the tip, over the kit's disc
        past = max(s - trail_length(), 0.0) / (TRAIL_HALF + 0.1)
        row = []
        for j, f in enumerate(across):
            half = TRAIL_HALF + 0.12
            if abs(f) == 1.0:
                half += 0.26 * abs(wave(x * 2.3 + f * 9.0, z * 2.3, 1.0)) + m.rng.uniform(0.0, 0.16)
            half *= math.sqrt(max(1.0 - past * past, 0.0)) if past > 0.0 else 1.0
            off = f * half
            px, pz = x - dz * off, z + dx * off
            worn = 1.0 - min(abs(abs(f) - 0.32) / 0.7, 1.0)     # two worn lines where boots go
            tone = worn * 0.9 + 0.32 * wave(px * 1.4, pz * 1.4, 4.0)
            col = mix(EARTH_DAMP, EARTH_MID, 0.55 + tone) if tone < 0.45 else mix(EARTH_MID, EARTH_WORN, (tone - 0.45) * 1.7)
            if abs(f) == 1.0:
                col = mix(EARTH_DAMP, "5d6a35", m.rng.uniform(0.2, 0.8))
            row.append(((px, TRAIL_UP if abs(f) < 1.0 else 0.012, pz), col))
        grid.append(row)
    for a, b in zip(grid, grid[1:]):
        for j in range(len(across) - 1):
            quad = [a[j], a[j + 1], b[j + 1], b[j]]
            if math.dist(a[j][0], b[j][0]) + math.dist(a[j + 1][0], b[j + 1][0]) < 0.02:
                continue
            p.face([q[0] for q in quad], [q[1] for q in quad])
    # sunken slate: in loose groups (a stretch of rough stone, then bare earth), and along the edges
    s = 1.0
    while s < trail_length():
        for _ in range(m.rng.randint(3, 6)):
            x, z, dx, dz = trail_point(s + m.rng.uniform(-0.9, 0.9))
            o = m.rng.uniform(-1.05, 1.05)
            slab(p, x - dz * o, z + dx * o, m.rng.uniform(0.12, 0.34), m.rng.uniform(0.045, 0.065), m.rng.choice(SLABS), foot=TRAIL_UP - 0.004)
        s += m.rng.uniform(2.1, 4.0)
    for k in range(int(trail_length() / 1.2)):
        x, z, dx, dz = trail_point(k * 1.2 + m.rng.random())
        side = m.rng.choice((-1, 1))
        o = side * (TRAIL_HALF + m.rng.uniform(-0.05, 0.3))
        slab(p, x - dz * o, z + dx * o, m.rng.uniform(0.1, 0.24), m.rng.uniform(0.06, 0.11), m.rng.choice(SLABS), sides=5)
    # grit: pebbles and crumbs of earth, light and dark, thickest along the worn lines
    for _ in range(300):
        x, z, dx, dz = trail_point(m.rng.uniform(0.2, trail_length()))
        o = max(-1.2, min(1.2, m.rng.choice((-0.45, 0.45)) + m.rng.gauss(0.0, 0.42)))
        p.bloom(x - dz * o, TRAIL_UP + 0.006, z + dx * o, m.rng.uniform(0.018, 0.06),
                m.rng.choice([EARTH_DAMP, EARTH_DAMP, "c4ad86", SLATE_LIGHT, SLATE_DARK]), petals=m.rng.choice((3, 4)))
    # spruce roots reaching in from one side, forking, half sunk
    for s, side in ((6.2, 1), (10.8, -1), (14.6, 1), (20.6, -1), (23.4, 1), (29.8, -1), (33.6, 1)):
        for fork in range(3):
            x, z, dx, dz = trail_point(s + fork * 0.28)
            o = side * (TRAIL_HALF + 0.35)
            px, pz = x - dz * o, z + dx * o
            heading = math.atan2(-dx * side, dz * side) + m.rng.uniform(-0.5, 0.5)
            r = m.rng.uniform(0.05, 0.075)
            for part in range(4):
                nx, nz = px + math.cos(heading) * 0.42, pz + math.sin(heading) * 0.42
                wx, wz = -math.sin(heading) * r, math.cos(heading) * r
                tip = r * 0.75 / r
                top = TRAIL_UP + r * 0.9
                for e in (-1, 1):     # a low ridge: two slopes down from its back
                    p.face([(px, top, pz), (nx, top - 0.008, nz), (nx + wx * e * tip, TRAIL_UP - 0.01, nz + wz * e * tip),
                            (px + wx * e, TRAIL_UP - 0.01, pz + wz * e)], [ROOT_LIGHT, ROOT_LIGHT, ROOT, ROOT])
                px, pz, r = nx, nz, r * 0.78
                heading += m.rng.uniform(-0.55, 0.55)
    # grass leaning over the edge, thicker in some stretches
    for k in range(int(trail_length() / 0.34)):
        s = k * 0.34 + m.rng.uniform(0.0, 0.3)
        for side in (-1, 1):
            if m.rng.random() > 0.55 + 0.4 * math.sin(s * 0.9 + side):
                continue
            x, z, dx, dz = trail_point(s)
            o = side * (TRAIL_HALF + m.rng.uniform(0.05, 0.45))
            p.tuft(x - dz * o, z + dx * o, m.rng.uniform(0.2, 0.4), 5, "34521f", GREENS + OATS[:2])
    p.done()
    return [m.finish()]


# ================================================================ the meadow's plants
def heather(p: Plants, x: float, z: float, size: float) -> None:
    """A low cushion of heather: dark sprigs, each with bells of purple or pink at its end."""
    sprigs = 9
    turn = p.rng.uniform(0.0, math.tau)
    for k in range(sprigs):
        a = turn + math.tau * k / sprigs
        reach = size * p.rng.uniform(0.45, 1.0)
        up = size * p.rng.uniform(0.5, 0.85)
        p.blade(x, z, a, reach * 1.15, 0.6, 0.07 * size / 0.3, "213f38", "89a344")
        p.bloom(x + math.cos(a) * reach * 0.8, up * 0.75, z + math.sin(a) * reach * 0.8, size * p.rng.uniform(0.202, 0.29),
                p.rng.choice(["9245c1", "da65c2", "7029a4", "ed81ae"]), petals=4 if k % 3 == 0 else 3)
    p.bloom(x, size * 0.75, z, size * 0.31, "fb91c4", petals=5, pointed=True)


def fern(p: Plants, x: float, z: float, size: float) -> None:
    for k in range(7):
        a = math.tau * k / 7 + p.rng.uniform(-0.25, 0.25)
        c, s = math.cos(a), math.sin(a)
        l, w = size * p.rng.uniform(0.8, 1.1), size * 0.16
        mid = (x + c * l * 0.5, size * 0.42, z + s * l * 0.5)
        p.face([(x, 0.02, z), (mid[0] - s * w, mid[1], mid[2] + c * w), (x + c * l, size * 0.2, z + s * l),
                (mid[0] + s * w, mid[1], mid[2] - c * w)], ["2c4a22", "5a8c38", "8fb050", "47782e"])


def blueberry(p: Plants, x: float, z: float, size: float) -> None:
    for k in range(12):
        a, d = p.rng.uniform(0.0, math.tau), size * math.sqrt(p.rng.random())
        up = size * (0.75 - 0.5 * (d / size) ** 2)
        p.bloom(x + math.cos(a) * d, up, z + math.sin(a) * d, size * 0.3, p.rng.choice(["3f6e34", "557f3c", "94432e", "64823c"]), 4)
    for k in range(4):
        a, d = p.rng.uniform(0.0, math.tau), size * 0.6
        p.bloom(x + math.cos(a) * d, size * 0.68, z + math.sin(a) * d, size * 0.1, "4c62b8", 4)


def flower(p: Plants, x: float, z: float, hex_code: str) -> None:
    up = p.rng.uniform(0.14, 0.26)
    p.blade(x, z, p.rng.uniform(0.0, math.tau), up, 0.7, 0.03, "3d5a22", "6f9a44")
    p.face([(x - 0.014, 0.01, z), (x + 0.014, 0.01, z), (x, up, z + 0.004)],
           ["315031", "465821", "86b338"])
    # Retain the smaller flowers at the edges of the wild meadow.
    radius = p.rng.uniform(0.06, 0.09)
    edge = z < -53 or -19 < z < -16
    p.bloom(x, up, z, radius if edge else radius * 1.24, hex_code, 5, pointed=not edge)
    p.bloom(x, up + 0.022, z, 0.039, "ffb827", 3)


def drift(p: Plants, kind: str, x: float, z: float, reach: float, count: int, free, along: float = 1.0) -> int:
    """A drift of one plant, thick in its middle and thinning out, `along` times longer east to west (the wind)."""
    made = 0
    for _ in range(count * 4):
        if made >= count:
            break
        px, pz = x + p.rng.gauss(0.0, reach * 0.45) * along, z + p.rng.gauss(0.0, reach * 0.45)
        if not free(px, pz):
            continue
        made += 1
        if kind == "heather":
            heather(p, px, pz, p.rng.uniform(0.22, 0.38))
        elif kind == "oat":
            p.tuft(px, pz, p.rng.uniform(0.32, 0.62), 9, "5c5c28", OATS, width=0.035)
        elif kind == "grass":
            p.tuft(px, pz, p.rng.uniform(0.2, 0.36), 7, "2f5622", GREENS)
        elif kind == "fern":
            fern(p, px, pz, p.rng.uniform(0.35, 0.6))
        elif kind == "berry":
            blueberry(p, px, pz, p.rng.uniform(0.25, 0.4))
        elif kind == "stone":
            slab(p, px, pz, p.rng.uniform(0.1, 0.3), p.rng.uniform(0.07, 0.16), p.rng.choice(SLABS), sides=5)
        else:
            flower(p, px, pz, p.rng.choice({"bluet": ["7fa8f2", "b8ccff"], "daisy": ["fbf6ea"], "lily": ["f0803a", "f5a04a"],
                                            "aster": ["7f5ad8", "a27fe8"]}[kind]))
    return made


def inside(rects: list, x: float, z: float) -> bool:
    return any(x0 < x < x1 and z0 < z < z1 for x0, x1, z0, z1 in rects)


def off_trail(x: float, z: float) -> bool:
    for (ax, az), (bx, bz) in zip(TRAIL, TRAIL[1:]):
        t = max(0.0, min(1.0, ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / ((bx - ax) ** 2 + (bz - az) ** 2)))
        if math.hypot(x - ax - (bx - ax) * t, z - az - (bz - az) * t) < TRAIL_HALF + 0.5:
            return False
    return True


def meadow_town() -> list:
    m = Model("MeadowTown", seed=91)
    p = Plants(m)
    def free(x: float, z: float) -> bool:
        return abs(x) < 20.5 and -15.4 < z < 20.0 and not inside(KEEP_TOWN + KEEP_STANDING, x, z)
    for kind, x, z, reach, count in (
            # the arrival lawns: heather by the honey stall, oat grass and asters by the spring
            ("heather", -5.2, 12.9, 0.9, 7), ("oat", -3.4, 15.0, 1.0, 9), ("daisy", -5.6, 14.8, 1.2, 10), ("stone", -4.6, 12.4, 0.7, 3),
            ("oat", 7.0, 14.5, 1.3, 12), ("heather", 8.6, 12.8, 0.9, 8), ("aster", 6.4, 13.2, 1.1, 10), ("stone", 7.6, 13.4, 0.7, 4),
            ("fern", 5.6, 12.6, 0.4, 3), ("lily", 10.0, 14.6, 0.8, 6), ("grass", 3.0, 12.6, 0.8, 6), ("grass", -2.9, 12.5, 0.6, 5),
            # the lawns either side of the main path
            ("oat", -3.2, 5.6, 0.7, 7), ("bluet", -3.0, 2.2, 0.8, 8), ("heather", 3.6, 5.2, 0.6, 5), ("daisy", 3.8, 3.2, 0.9, 10),
            ("grass", 3.2, 7.3, 0.6, 5), ("grass", -3.0, 7.2, 0.6, 5),
            # the star yard, the trailhead, the shop's lawn
            ("aster", -2.9, -5.4, 0.8, 9), ("oat", -3.0, -10.6, 0.8, 8), ("heather", -13.9, -2.8, 0.5, 4), ("berry", 6.0, -12.5, 0.8, 5),
            ("oat", 9.0, -12.6, 1.3, 10), ("heather", 3.6, -8.2, 0.7, 6), ("daisy", 3.4, -6.0, 0.8, 8), ("fern", 13.4, -12.8, 0.9, 5),
            ("fern", -14.4, -10.5, 0.9, 5), ("grass", 3.2, -10.8, 0.6, 5), ("berry", -12.8, 12.9, 0.6, 4), ("berry", 12.3, 12.6, 0.7, 4),
            ("oat", 14.0, 3.6, 0.9, 6), ("oat", -14.2, 4.6, 0.9, 6)):
        drift(p, kind, x, z, reach, count, free)
    # past the fence the meadow runs wild down to the rocks: a ragged belt all along the lip
    for k in range(13):
        x = -18.0 + k * 3.0 + m.rng.uniform(-0.8, 0.8)
        drift(p, m.rng.choice(["oat", "fern", "grass", "heather"]), x, 17.5 + m.rng.uniform(-0.3, 1.2), 0.9, 6, free)
        drift(p, "grass", x + 1.5, 17.2, 1.4, 7, free, along=1.6)
    for side in (-1, 1):
        for k in range(8):
            z = -13.0 + k * 3.9 + m.rng.uniform(-0.8, 0.8)
            drift(p, m.rng.choice(["oat", "fern", "grass", "heather"]), side * (17.6 + m.rng.uniform(-0.2, 0.9)), z, 0.7, 4, free)
    p.done()
    return [m.finish()]


def meadow_wild() -> list:
    m = Model("MeadowWild", seed=92)
    p = Plants(m)
    def free(x: float, z: float) -> bool:
        return abs(x) < 19.6 and -55.6 < z < -16.6 and off_trail(x, z) and not inside(KEEP_WILD + KEEP_STANDING, x, z)
    for kind, x, z, reach, count in (
            # the first bald, both sides of the trail: heather rolling down to it, oat grass in the wind
            ("heather", -4.4, -24.0, 1.4, 10), ("oat", -4.2, -27.6, 1.3, 14), ("bluet", -3.6, -31.0, 1.2, 14), ("stone", -5.6, -25.6, 1.0, 5),
            ("oat", 4.4, -25.6, 1.2, 12), ("daisy", 4.8, -23.4, 1.2, 12), ("fern", 4.6, -28.4, 0.7, 5), ("lily", 3.9, -33.0, 0.7, 6),
            ("heather", -3.4, -33.8, 1.2, 12), ("oat", -6.4, -35.6, 1.6, 14), ("aster", -2.2, -37.6, 0.9, 10), ("berry", -5.0, -39.0, 0.9, 6),
            ("stone", -2.8, -35.4, 0.8, 4), ("grass", -3.6, -29.4, 1.0, 8), ("heather", 5.9, -36.8, 0.9, 8), ("oat", 5.4, -43.2, 1.3, 12),
            ("daisy", 7.2, -44.8, 1.2, 12), ("stone", 7.0, -46.6, 0.9, 5), ("fern", 6.4, -34.6, 0.6, 4),
            # the far balds, the groves' feet
            ("heather", -4.6, -45.6, 1.2, 11), ("oat", -3.6, -50.2, 1.3, 12), ("aster", -4.6, -53.2, 0.9, 8), ("berry", 4.0, -52.0, 1.0, 6),
            ("heather", 8.0, -52.6, 1.3, 12), ("oat", 9.4, -47.8, 1.3, 12), ("bluet", 3.2, -49.8, 0.9, 10), ("fern", 16.8, -53.4, 1.0, 6),
            ("fern", -18.0, -37.0, 0.9, 6), ("fern", -11.6, -43.2, 0.9, 5), ("oat", -16.0, -24.6, 1.6, 8), ("heather", -11.6, -22.6, 1.5, 9),
            ("daisy", -9.0, -19.8, 1.2, 10), ("berry", -13.4, -33.9, 1.0, 5), ("oat", 17.4, -38.6, 1.1, 8), ("heather", 17.6, -20.6, 1.1, 9),
            ("oat", 5.6, -20.8, 0.9, 8), ("heather", -16.6, -33.2, 1.0, 8), ("stone", -12.0, -24.6, 1.0, 5), ("lily", -7.6, -41.6, 0.8, 6)):
        drift(p, kind, x, z, reach, count, free, along=1.25)
    p.done()
    return [m.finish()]


# ================================================================ the fight stage's cloud sea
def cloud_bank() -> list:
    """A low bank of cloud, about 15 m across, for the far side of a fight: billows heaped on one another, lilac in
    their shade and pale on top, so the balds look out over the cloud sea. The fight's look sets a few side by side."""
    m = Model("CloudBank", seed=93)
    shade, mid, top = ["8f97c4", "9a9fca"], ["a6aad2", "b0b2d8"], ["bcbfe0", "c6c6e2", "c9bfdc"]
    for count, z, r0, r1, up, cols in ((7, 1.4, 1.0, 1.5, 0.0, shade), (6, 0.0, 1.4, 2.0, 0.1, mid), (8, -0.6, 0.6, 1.1, 1.0, top)):
        for k in range(count):
            f = (k + 0.5) / count * 2.0 - 1.0
            swell = 1.0 - 0.45 * f * f
            m.ball((f * 6.4 + m.rng.uniform(-0.4, 0.4), up * swell, z + m.rng.uniform(-0.4, 0.4)), m.rng.uniform(r0, r1) * swell,
                   m.rng.choice(cols), squash=(1.3, 0.72, 0.8), detail=9, smooth=True, floor=0.0)
    bank = m.finish()
    # A cool base and a peach-white rim across the whole bank, so adjacent puffs read together.
    mesh = bank.data
    paint = mesh.color_attributes["Color"].data
    for loop in mesh.loops:
        x, y, z = mesh.vertices[loop.vertex_index].co
        t = min(1, max(0, z * 0.58 + 0.11 * math.sin(1.5 * x) - 0.06 * y))
        tint = colour(mix("697bb6", "fff1ea", t))
        c = paint[loop.index].color
        paint[loop.index].color = (*[0.32 * c[i] + 0.68 * tint[i] for i in range(3)], 1)
    return [bank]


BUILDERS = {"trail": trail, "meadow-town": meadow_town, "meadow-wild": meadow_wild, "cloud-bank": cloud_bank}

run(BUILDERS, "SUMMIT", BUDGET)
