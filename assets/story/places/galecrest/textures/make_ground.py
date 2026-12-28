"""Galecrest's three painted grounds, each one texture laid flat as one
of the kit's marks, so a whole ground costs one draw call:
  ground-town.png    the town inside its wall (32 x 32 m): the west side's blue-grey pavers west of Line Street,
                     the east side's red brick east of it, sidewalks, painted kerbs, turf beds, the gym's pit apron,
                     the theatre's star court, the road's own paint and puddles. Clear where the game's own
                     asphalt or grass shows through.
  ground-ridge.png   Windy Pass (40 x 40 m): the gravel path, side trails, the rill, leaf litter, flower
                     drifts, limestone pavement, lightning scorches. Clear where the plain grass shows.
  ground-south.png   the car park past the south railing (40 x 9.3 m).
Run from the repo root: uv run --with pillow --with numpy python3 assets/story/places/galecrest/textures/make_ground.py [town ridge south]
Self-made; nothing copied. Axes as PlaceMaps: x east, z south (down the image). The layout keeps its
own copy of some spots here (PAINTED: the puddles, the crosswalks and the plaque; TRAILS; RILL): change both. The
test reads the paths and side trails from the pictures; nothing checks PAINTED or RILL against them.
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.dirname(os.path.abspath(__file__))


# ------------------------------------------------------------------ small tools
def hash2(a, b):
    """A steady random number 0..1 per whole-number cell."""
    h = np.sin(a * 127.1 + b * 311.7) * 43758.5453
    return h - np.floor(h)


def noise(x, z, size, seed=0.0):
    """Smooth noise 0..1 with features about `size` m."""
    x, z = x / size + seed * 17.3, z / size - seed * 9.1
    i, j = np.floor(x), np.floor(z)
    u, v = x - i, z - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    a, b = hash2(i, j), hash2(i + 1, j)
    c, d = hash2(i, j + 1), hash2(i + 1, j + 1)
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def smooth(lo, hi, v):
    t = np.clip((v - lo) / (hi - lo), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def rect(x, z, x0, x1, z0, z1, r=0.0):
    """Signed distance (m, negative inside) to a rectangle with corners rounded by `r`."""
    qx = np.abs(x - (x0 + x1) / 2) - (x1 - x0) / 2 + r
    qz = np.abs(z - (z0 + z1) / 2) - (z1 - z0) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0) - r


def line(x, z, pts):
    """Distance (m) to a line through `pts`."""
    best = np.full_like(x, 1e9)
    for (ax, az), (bx, bz) in zip(pts, pts[1:]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1)
        best = np.minimum(best, np.hypot(x - ax - t * dx, z - az - t * dz))
    return best


class Ground:
    """A picture of the ground from (x0, z0), `w` x `d` m, at `ppm` pixels a metre."""

    def __init__(self, x0, z0, w, d, ppm):
        self.x0, self.z0, self.ppm = x0, z0, ppm
        self.size = (round(w * ppm), round(d * ppm))
        xs = x0 + (np.arange(self.size[0]) + 0.5) / ppm
        zs = z0 + (np.arange(self.size[1]) + 0.5) / ppm
        self.x, self.z = np.meshgrid(xs, zs)
        self.rgb = np.zeros((self.size[1], self.size[0], 3))
        self.a = np.zeros((self.size[1], self.size[0]))

    def edge(self, d, soft=None):
        """Cover 1 inside distance `d` < 0, a pixel soft (or `soft` m)."""
        s = soft if soft is not None else 1.0 / self.ppm
        return np.clip(0.5 - d / s, 0.0, 1.0)

    def lay(self, colour, cover):
        """Paints `colour` (one colour, or a picture of them) over what is there, `cover` 0..1."""
        colour = np.asarray(colour, dtype=float)
        if colour.ndim == 1:
            colour = colour[None, None, :]
        c = cover[..., None]
        keep = self.a[..., None] * (1 - c)
        total = c + keep
        self.rgb = np.where(total > 1e-4, (colour * c + self.rgb * keep) / np.maximum(total, 1e-4), self.rgb)
        self.a = total[..., 0]

    def clear(self, cover):
        self.a = self.a * (1 - cover)

    def shade(self, k):
        self.rgb = self.rgb * (k[..., None] if np.ndim(k) == 2 else k)

    def stencil(self, text, cx, cz, high, turn=0.0):
        """Where painted letters `high` m tall, centred on (cx, cz), cover the ground (0..1)."""
        img = Image.new("L", self.size, 0)
        font = ImageFont.load_default(size=int(high * self.ppm * 1.35))
        box = font.getbbox(text)
        word = Image.new("L", (box[2] - box[0] + 4, box[3] - box[1] + 4), 0)
        ImageDraw.Draw(word).text((2 - box[0], 2 - box[1]), text, fill=255, font=font)
        if turn:
            word = word.rotate(turn, expand=True, resample=Image.BICUBIC)
        img.paste(word, (round((cx - self.x0) * self.ppm - word.width / 2), round((cz - self.z0) * self.ppm - word.height / 2)))
        return np.asarray(img, dtype=float) / 255.0

    def tone(self, bright, colourful):
        """The whole picture `bright` times as light and `colourful` times as strong: the game's noon sun and
        its grade lift both (reds would come out orange)."""
        grey = self.rgb.mean(axis=2, keepdims=True)
        self.rgb = (grey + (self.rgb - grey) * colourful) * bright

    def save(self, name):
        data = np.dstack([np.clip(self.rgb, 0, 255), np.clip(self.a, 0, 1) * 255]).round().astype(np.uint8)
        Image.fromarray(data, "RGBA").save(os.path.join(OUT, name + ".png"), optimize=True)
        print("wrote", name, self.size)


def bricks(u, v, long, wide, bond, tones, gap, joint=0.018):
    """Bricks `long` x `wide` m in rows along u, each row moved on by `bond`: their colours, varied."""
    row = np.floor(v / wide)
    q = u + row * bond * long
    col = np.floor(q / long)
    fu, fv = (q / long - col) * long, (v / wide - row) * wide
    near = np.minimum(np.minimum(fu, long - fu), np.minimum(fv, wide - fv))
    return tiles(col, row, near, tones, gap, joint)


def herringbone(u, v, wide, tones, gap, joint=0.018):
    """Bricks twice as long as `wide`, laid herringbone and turned 45 degrees."""
    c = math.sqrt(0.5)
    p, q = (u * c - v * c) / wide, (u * c + v * c) / wide
    i, j = np.floor(p), np.floor(q)
    k = np.mod(i - j, 4)
    flat = k < 2
    ci = np.where(flat, i - k, i)
    cj = np.where(flat, j, np.where(k == 3, j, j - 1))
    fu, fv = p - ci, q - cj
    lu, lv = np.where(flat, 2.0, 1.0), np.where(flat, 1.0, 2.0)
    near = np.minimum(np.minimum(fu, lu - fu), np.minimum(fv, lv - fv)) * wide
    return tiles(ci + flat * 0.37, cj, near, tones, gap, joint)


def flags(x, z, size, tones, gap, joint):
    """Crazy paving: flat stones of every shape about `size` m across (each pixel goes to the nearest of a
    jittered grid of middles; the joint is where two are as near)."""
    i, j = np.floor(x / size), np.floor(z / size)
    best, second = np.full_like(x, 1e9), np.full_like(x, 1e9)
    bi, bj = i, j
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            ci, cj = i + di, j + dj
            d = np.hypot(x - (ci + 0.15 + 0.7 * hash2(ci, cj)) * size, z - (cj + 0.15 + 0.7 * hash2(ci + 31, cj + 7)) * size)
            nearer = d < best
            second = np.where(nearer, best, np.minimum(second, d))
            bi, bj, best = np.where(nearer, ci, bi), np.where(nearer, cj, bj), np.where(nearer, d, best)
    return tiles(bi, bj, (second - best) / 2, tones, gap, joint)


def tiles(i, j, near, tones, gap, joint):
    tones = np.asarray(tones, dtype=float)
    pick = np.minimum((hash2(i, j) * len(tones)).astype(int), len(tones) - 1)
    c = tones[pick] * (0.92 + 0.16 * hash2(i + 5.2, j + 1.9))[..., None]
    top = np.clip((near - joint * 0.5) / joint, 0, 1)[..., None]
    # A narrow light bevel and a cool contact shadow at each joint.
    lip = np.exp(-((near / joint - 1.65) / 0.55) ** 2)
    c *= (1.0 + 0.17 * lip - 0.15 * (1 - top[..., 0]))[..., None]
    return np.asarray(gap, dtype=float) * (1 - top) + c * top


# ------------------------------------------------------------------ colours
WEST_PAVER = [(84, 100, 128), (74, 89, 116), (96, 111, 136), (88, 98, 118)]
WEST_GAP = (46, 54, 72)
EAST_BRICK = [(152, 74, 52), (136, 63, 45), (166, 88, 62), (144, 78, 58)]
EAST_GAP = (84, 42, 33)
WEST_WALK = [(44, 62, 100), (38, 54, 88), (52, 72, 112)]
EAST_WALK = [(116, 42, 33), (102, 36, 29), (130, 50, 38)]
CREAM = (204, 190, 158)
CREAM_GAP = (138, 126, 102)
BRASS = (222, 172, 70)
WEST_BLUE = (42, 86, 156)
EAST_RED = (190, 52, 38)
WHITE = (226, 222, 210)
SOIL = (74, 54, 40)
APRON = (54, 56, 64)
INK = (26, 26, 31)
VIOLET = (84, 68, 128)

# PlaceMaps' town paths, as [middle x, middle z, half across, half along] (PATH_WIDTH 3), and the four
# door paths (PlaceMaps.paths("galecrest"); the test reads the pictures against them).
PATHS = [(0.0, 0.0, 1.5, 16.0), (0.0, -1.0, 13.0, 1.5), (0.0, 10.0, 12.0, 1.5),
         (-7.3, -2.6, 0.6, 1.65), (8.6, -4.0, 0.6, 1.5), (-7.5, 8.6, 0.6, 1.4), (8.6, 8.75, 0.6, 1.25)]
KERB = 0.25
# Turf beds where the place's own grass shows: rectangles (x0, x1, z0, z1, corner) and tree rings (x, z, r).
BEDS = [(-5.1, -3.2, 1.6, 7.2, 0.5), (3.3, 5.2, 1.6, 5.8, 0.5), (-15.4, -13.4, -15.4, -9.0, 0.5), (12.9, 15.4, -15.4, -12.6, 0.5),
        (12.1, 15.4, 1.3, 7.6, 0.6), (-15.3, -4.3, 12.1, 15.5, 0.9)]
RINGS = [(14.5, -1.5, 1.15), (-14.5, -1.5, 1.15), (14.0, 9.5, 1.3), (-14.0, 9.5, 1.3)]
PUDDLES = [(-0.8, 5.6, 0.9, 0.45), (0.7, -6.8, 1.1, 0.5), (5.5, 9.4, 0.8, 0.4), (-9.2, -0.4, 0.9, 0.4), (-0.6, -13.0, 0.7, 0.35)]


def star(x, z, cx, cz, r, points=5, inner=0.42):
    """Distance-like field (negative inside) of a straight-sided star, a point to the north."""
    step = math.pi / points
    a = np.abs(np.mod(np.arctan2(x - cx, -(z - cz)) + step, 2 * step) - step)
    d = np.hypot(x - cx, z - cz)
    # The side runs from the point (r, 0) to the notch (r * inner, step).
    nx, nz = r * inner * math.cos(step), r * inner * math.sin(step)
    ex, ez = nx - r, nz
    size = math.hypot(ex, ez)
    return ((d * np.cos(a) - r) * ez - d * np.sin(a) * ex) / size


def town():
    """Both states' paving, the courts, the beds and the roads' paint."""
    g = Ground(-16.0, -16.0, 32.0, 32.0, 64)
    x, z = g.x, g.z
    west = x < 0
    # 1. The two sides' squares, a limestone band every 4 m tying them together.
    va = herringbone(x, z, 0.21, WEST_PAVER, WEST_GAP)
    tn = herringbone(x, z, 0.21, EAST_BRICK, EAST_GAP)
    g.lay(np.where(west[..., None], va, tn), np.ones_like(x))
    cream = bricks(x + z, x * 0 + 0.1, 0.4, 0.4, 0.0, [CREAM, (194, 178, 146), (212, 200, 170)], CREAM_GAP)
    for k in (-12.0, -8.0, -4.2, 2.0, 6.5, 12.0):
        g.lay(cream, g.edge(np.abs(z - k) - 0.13))
    for k in (4.0, 8.0, 12.0):
        g.lay(cream, g.edge(np.abs(np.abs(x) - k) - 0.13))
    # A border of long stones round the foot of the wall.
    g.lay(bricks(np.where(np.abs(x) > np.abs(z), z, x), np.maximum(np.abs(x), np.abs(z)) - 15.0, 0.6, 0.3, 0.5,
                 [(150, 142, 126), (136, 128, 114), (162, 152, 134)], (88, 82, 74)), g.edge(15.1 - np.maximum(np.abs(x), np.abs(z))))
    # 2. The courts in front of each building.
    theatre_court(g)
    pit_apron(g)
    record_square(g)
    cafe_terrace(g)
    clinic_court(g)
    platform(g)
    # 3. Turf beds: a limestone edge, dark soil, then the place's own grass.
    beds = np.full_like(x, 1e9)
    for b in BEDS:
        beds = np.minimum(beds, rect(x, z, *b))
    for cx, cz, r in RINGS:
        beds = np.minimum(beds, np.hypot(x - cx, z - cz) - r)
    g.lay(cream, g.edge(beds - 0.16))
    g.lay(np.asarray(SOIL) * (0.8 + 0.4 * noise(x, z, 0.12))[..., None], g.edge(beds))
    wander = 0.2 + 0.12 * noise(x, z, 0.35, 3)
    g.clear(g.edge(beds + wander, 0.14))
    petals(g, beds)
    # 4. The sidewalks of Line Street, a brass line along each.
    side = np.abs(np.abs(x) - 2.1) - 0.6
    walk = np.where(west[..., None], bricks(z, x, 0.42, 0.2, 0.5, WEST_WALK, (26, 34, 54)), bricks(z, x, 0.42, 0.2, 0.5, EAST_WALK, (62, 26, 22)))
    g.lay(walk, g.edge(side))
    g.lay(BRASS, g.edge(np.abs(np.abs(x) - 2.74) - 0.045))
    # 5. Wear: broad stains, damp by the walls, leaves blown under the oaks.
    wear = 0.86 + 0.2 * noise(x, z, 2.4, 1) + 0.1 * noise(x, z, 0.5, 2)
    g.shade(wear)
    leaves(g, 1500, lambda px, pz: min(math.hypot(px - cx, pz - cz) for cx, cz, _ in RINGS) < 3.2, 5)
    leaves(g, 260, lambda px, pz: True, 6)
    # 6. The roads: the game's own asphalt shows, with its paint on top.
    road(g)
    g.tone(0.74, 0.84)
    g.save("ground-town")


def theatre_court(g):
    """Violet terrazzo with brass rays from the theatre's doors, and the red carpet to the sidewalk."""
    x, z = g.x, g.z
    court = rect(x, z, -13.2, -5.6, -13.0, -9.2, 0.2)
    chips = hash2(np.floor(x * 24), np.floor(z * 24))
    c = np.asarray(VIOLET) * (0.85 + 0.3 * noise(x, z, 0.6, 4))[..., None]
    c = np.where((chips > 0.93)[..., None], np.asarray((190, 170, 210)), c)
    g.lay(CREAM, g.edge(court - 0.14))
    g.lay(c, g.edge(court))
    ang = np.arctan2(z + 12.9, x + 9.4)
    ray = np.mod(ang / (math.pi / 11), 1.0)
    g.lay(BRASS, g.edge(court + 0.1) * (np.abs(ray - 0.5) < 0.09) * (np.hypot(x + 9.4, z + 12.9) > 1.4))
    for cx, cz in ((-12.2, -10.2), (-6.6, -10.2), (-11.2, -9.75), (-7.6, -9.75)):
        g.lay(CREAM, g.edge(star(x, z, cx, cz, 0.4)))
    carpet = np.minimum(rect(x, z, -10.15, -8.65, -12.9, -10.2), rect(x, z, -10.15, -2.75, -11.2, -10.2))
    g.lay(BRASS, g.edge(carpet))
    weave = 0.9 + 0.2 * hash2(np.floor(x * 30), np.floor(z * 30))
    g.lay(np.asarray((168, 30, 40)) * weave[..., None], g.edge(carpet + 0.09))


def pit_apron(g):
    """Wren's pit yard: dark apron, a checkered line, grid boxes, burnt rubber."""
    x, z = g.x, g.z
    apron = rect(x, z, 4.0, 13.3, -5.6, -2.5, 0.05)
    g.lay(np.asarray(APRON) * (0.85 + 0.3 * noise(x, z, 0.1, 5))[..., None], g.edge(apron))
    check = np.mod(np.floor(x / 0.25) + np.floor(z / 0.25), 2)
    band = np.minimum(rect(x, z, 4.0, 13.3, -5.6, -5.1), rect(x, z, 4.0, 13.3, -3.5, -3.0))
    g.lay(np.where(check[..., None] > 0.5, np.asarray(WHITE), np.asarray(INK)), g.edge(band))
    for cx in (5.0, 6.6, 10.7, 12.3):
        box = np.abs(rect(x, z, cx - 0.6, cx + 0.6, -4.85, -3.75)) - 0.04
        g.lay((236, 190, 60), g.edge(box) * (z < -3.9))
    for k, (cx, cz, r) in enumerate(((7.4, -1.2, 3.1), (7.4, -1.2, 3.45), (10.6, -7.0, 3.0), (10.6, -7.0, 3.35))):
        burn = np.abs(np.hypot(x - cx, z - cz) - r) - 0.07
        g.lay(INK, g.edge(burn, 0.06) * g.edge(apron) * 0.55 * noise(x, z, 0.4, k))


def record_square(g):
    """A record set in the paving by the record shop: black grooves, a pink label, a brass star."""
    x, z = g.x, g.z
    d = np.hypot(x + 4.15, z + 6.2)
    g.lay(CREAM, g.edge(d - 1.32))
    grooves = 0.8 + 0.5 * (np.mod(d * 9, 1.0) < 0.35) + 0.5 * np.clip(np.cos(2 * np.arctan2(z + 6.2, x + 4.15) - 0.8), 0, 1) ** 6
    g.lay(np.asarray((34, 34, 40)) * grooves[..., None], g.edge(d - 1.2))
    g.lay((226, 62, 132), g.edge(d - 0.46))
    g.lay(BRASS, g.edge(star(x, z, -4.15, -6.2, 0.34)))


def cafe_terrace(g):
    """Blue and cream checks under the inn's cafe tables."""
    x, z = g.x, g.z
    t = rect(x, z, -15.3, -11.9, 1.5, 7.8, 0.1)
    check = np.mod(np.floor(x / 0.45) + np.floor(z / 0.45), 2)
    g.lay(BRASS, g.edge(t - 0.07))
    g.lay(np.where(check[..., None] > 0.5, np.asarray((198, 190, 172)), np.asarray((46, 84, 142))), g.edge(t))


def clinic_court(g):
    """Mint and cream bands by the clinic's door."""
    x, z = g.x, g.z
    t = rect(x, z, 5.5, 11.8, 7.1, 8.5, 0.05)
    band = np.mod(np.floor((x + z) / 0.5), 2)
    g.lay(np.where(band[..., None] > 0.5, np.asarray((206, 200, 184)), np.asarray((104, 168, 150))), g.edge(t))


def platform(g):
    """The depot's plank platform with its yellow line."""
    x, z = g.x, g.z
    t = rect(x, z, 4.4, 15.4, 11.9, 15.5)
    planks = bricks(z, x, 1.8, 0.24, 0.37, [(132, 94, 62), (118, 83, 54), (144, 104, 70)], (58, 40, 28), 0.014)
    planks = planks * (0.88 + 0.24 * noise(x * 8, z, 0.5, 8))[..., None]
    g.lay(planks, g.edge(t))
    g.lay((236, 190, 60), g.edge(rect(x, z, 4.4, 15.4, 11.95, 12.08)))


def petals(g, beds):
    """Little flowers along the turf beds' edges, in each state's colours."""
    import random
    rng = random.Random(8)
    dots(g, rng, 5200, lambda i, j: -0.75 < beds[j, i] < -0.2,
         lambda px: rng.choice([(74, 116, 214), (236, 232, 240), (130, 160, 236)] if px < 0 else [(214, 62, 52), (244, 190, 66), (240, 232, 226)]), 0.03, 0.055)


def dots(g, rng, n, where, colour, r0, r1, alpha=255):
    """`n` tries at small round dots, kept where `where(column, row)` is true."""
    img = Image.new("RGBA", g.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for _ in range(n):
        i, j = rng.randrange(g.size[0]), rng.randrange(g.size[1])
        if not where(i, j):
            continue
        r = rng.uniform(r0, r1) * g.ppm
        d.ellipse((i - r, j - r * 0.85, i + r, j + r * 0.85), fill=tuple(colour(g.x0 + i / g.ppm)) + (alpha,))
    data = np.asarray(img, dtype=float)
    g.lay(data[..., :3], data[..., 3] / 255.0)


def leaves(g, n, where, seed, size=(0.05, 0.1), tones=((214, 130, 42), (190, 84, 34), (222, 172, 60), (150, 92, 44))):
    """Fallen leaves: small turned ovals."""
    import random
    rng = random.Random(seed)
    img = Image.new("RGBA", g.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    made = 0
    for _ in range(n * 40):
        if made >= n:
            break
        px, pz = g.x0 + rng.random() * g.size[0] / g.ppm, g.z0 + rng.random() * g.size[1] / g.ppm
        if not where(px, pz):
            continue
        made += 1
        a, r = rng.uniform(0, math.pi), rng.uniform(*size) * g.ppm
        i, j = (px - g.x0) * g.ppm, (pz - g.z0) * g.ppm
        ca, sa = math.cos(a) * r, math.sin(a) * r
        d.polygon([(i + ca, j + sa), (i - sa * 0.5, j + ca * 0.5), (i - ca, j - sa), (i + sa * 0.5, j - ca * 0.5)],
                  fill=rng.choice(tones) + (235,))
    data = np.asarray(img, dtype=float)
    g.lay(data[..., :3], data[..., 3] / 255.0)


def road(g):
    """Clears the roads for the game's own asphalt and paints on it: kerbs, wear, lines, the plaque, puddles."""
    x, z = g.x, g.z
    inside = np.full_like(x, 1e9)
    for cx, cz, hx, hz in PATHS:
        inside = np.minimum(inside, rect(x, z, cx - hx, cx + hx, cz - hz, cz + hz))
    g.clear(g.edge(inside))
    # Kerbs: blue and cream blocks in West, red and cream in East (the race bowl's own kerbs).
    block = np.mod(np.floor((x + z) / 0.8), 2) > 0.5
    state = np.where((x < 0)[..., None], np.asarray(WEST_BLUE), np.asarray(EAST_RED))
    kerb = np.where(block[..., None], state, np.asarray((196, 186, 164)))
    kerb = kerb * (1.0 + 0.18 * g.edge(inside + 0.19) - 0.24 * g.edge(-inside - 0.055))[..., None]
    g.lay(kerb * (0.88 + 0.16 * noise(x, z, 0.3, 7))[..., None], g.edge(inside) * (1 - g.edge(inside + KERB)))
    tar = g.edge(inside + KERB)
    # Patches, cracks and seams in the asphalt.
    g.lay((22, 24, 31), tar * 0.5 * smooth(0.62, 0.8, noise(x, z, 1.7, 9)))
    g.lay((118, 122, 134), tar * 0.35 * smooth(0.66, 0.85, noise(x, z, 1.1, 11)))
    crack = np.abs(noise(x, z, 1.3, 12) - 0.5)
    g.lay((16, 17, 22), tar * 0.75 * (crack < 0.005) * (noise(x, z, 3.0, 13) > 0.45))
    # The road's paint, worn.
    worn = 0.62 + 0.38 * smooth(0.25, 0.6, noise(x, z, 0.35, 14))
    paint = g.edge(np.abs(np.abs(x) - 1.08) - 0.045) * (np.abs(z) < 16) * (np.abs(z + 1) > 1.9) * (np.abs(z - 10) > 1.9)
    bars = (np.mod(x + 1.375, 0.55) < 0.32) * (np.abs(x) < 1.22)
    for cz in (-2.95, 8.05):
        paint = np.maximum(paint, bars * g.edge(np.abs(z - cz) - 0.4))
    for text, cx, cz in (("W", -0.6, 6.6), ("E", 0.6, 6.6), ("W", -0.6, -9.4), ("E", 0.6, -9.4)):
        paint = np.maximum(paint, g.stencil(text, cx, cz, 0.62))
    for sx, cz in ((-1, -1.0), (1, -1.0), (-1, 10.0), (1, 10.0)):  # dashes on the cross streets
        dash = (np.mod(np.abs(x), 1.5) < 0.75) * (np.abs(x) > 2.2) * (np.abs(x) < 11.4) * (np.sign(x) == sx)
        paint = np.maximum(paint, dash * g.edge(np.abs(z - cz) - 0.05))
    g.lay(WHITE, paint * worn * tar)
    for cx, cz in ((0.75, 1.0), (-0.75, -11.4), (5.2, -1.6), (-5.4, 10.7)):  # manholes
        d = np.hypot(x - cx, z - cz)
        g.lay((88, 84, 80), g.edge(d - 0.3))
        g.lay((48, 47, 48), g.edge(d - 0.25) * (np.mod(np.floor(x * 14) + np.floor(z * 14), 2) > 0.5))
    # One foot in each state: a granite disc, a blue half and a red half, two footprints.
    d = np.hypot(x, z - 3.2)
    g.lay((176, 170, 158), g.edge(d - 0.95))
    g.lay(np.where((x < 0)[..., None], np.asarray(WEST_BLUE), np.asarray(EAST_RED)), g.edge(np.abs(d - 0.82) - 0.07))
    g.lay(INK, g.edge(np.abs(d - 0.96) - 0.026))
    g.lay(BRASS, g.edge(np.abs(d - 0.69) - 0.028))
    for sx, col in ((-1, WEST_BLUE), (1, EAST_RED)):
        g.lay(col, g.edge(star(x, z, sx * 0.36, 2.79, 0.113)))
        sole = np.minimum(np.hypot((x - sx * 0.36) / 0.13, (z - 3.1) / 0.2) - 1, np.hypot((x - sx * 0.36) / 0.1, (z - 3.42) / 0.11) - 1)
        g.lay(col, np.clip(0.5 - sole * 6, 0, 1))
    # Puddles: it has just rained. A dark wet rim, the sky inside, neon caught in them.
    for k, (cx, cz, rx, rz) in enumerate(PUDDLES):
        r = np.hypot((x - cx) / rx, (z - cz) / rz) + 0.35 * (noise(x, z, 0.45, 20 + k) - 0.5)
        g.lay((24, 27, 36), 0.6 * np.clip((1.12 - r) * 6, 0, 1))
        sky = np.asarray((96, 140, 190)) + (np.asarray((176, 206, 230)) - np.asarray((96, 140, 190))) * noise(x, z, 0.5, 30 + k)[..., None]
        g.lay(sky, 0.8 * np.clip((1.0 - r) * 8, 0, 1))
        glimmer(g, r, cz)


# ------------------------------------------------------------------ Windy Pass
WILD_PATH = [(0.0, -16.0), (0.0, -30.0), (-2.0, -40.0), (2.0, -54.0)]
TRAILS = [[(-0.2, -31.2), (-4.0, -32.2), (-9.0, -31.6), (-14.2, -29.7)],  # to the storm hut
          [(-0.6, -44.8), (4.0, -42.2), (9.0, -41.6), (14.6, -43.6)],  # to the lightning tree
          [(0.2, -48.0), (-4.0, -47.4), (-8.2, -48.6), (-12.4, -49.6)],  # past the picnic table to the cave
          [(0.1, -22.5), (4.0, -23.4), (8.6, -23.2)]]  # to the walnut grove
POND = (-10.0, -45.0, 2.6)  # the spring (PlaceMaps galecrest "water"): middle and radius
RILL = [(-8.0, -43.4), (-5.6, -41.0), (-2.0, -38.7), (2.2, -36.6), (6.0, -34.9), (9.6, -35.9), (13.4, -34.6)]
WALNUTS = [(10.5, -22.5), (17.0, -19.5), (-11.5, -37.5)]
# Where lightning struck: the storm glass stands here (GaleLayout.WILD "storm-glass").
SCORCHES = [(4.9, -30.4, 1.2), (-7.6, -34.8, 1.0), (14.6, -38.6, 1.6), (6.4, -44.2, 0.9), (-4.4, -20.4, 0.8)]


def ridge():
    """Windy Pass's meadow, trails, rill and gravel path."""
    g = Ground(-20.0, -56.0, 40.0, 40.0, 51.2)
    x, z = g.x, g.z
    fringe = smooth(0.0, 1.2, np.minimum(np.minimum(x + 20, 20 - x), np.minimum(z + 56, -16 - z)))
    path = line(x, z, WILD_PATH)
    # 1. The meadow's own colours: deep moss, russet broom, gold grass, in drifts.
    blades = 0.8 + 0.4 * noise(x * 3, z, 0.16, 1)
    for colour, size, seed, lo, hi, most in (((44, 84, 40), 5.5, 1, 0.48, 0.72, 0.75), ((146, 112, 48), 4.2, 2, 0.58, 0.8, 0.6),
                                             ((116, 70, 44), 3.0, 3, 0.66, 0.86, 0.55), ((98, 128, 46), 2.2, 4, 0.55, 0.8, 0.6)):
        drift = smooth(lo, hi, noise(x, z, size, seed) * 0.8 + noise(x, z, size / 5, seed + 9) * 0.2)
        g.lay(np.asarray(colour) * blades[..., None], drift * most * fringe)
    # 2. Limestone pavement: flat grey-cream slabs with grass in the cracks, where the ridge shows through.
    stone_at = np.maximum.reduce([smooth(2.6, 1.2, np.hypot((x - cx) / sx, (z - cz))) for cx, cz, sx in
                                  ((-5.0, -32.6, 1.2), (12.6, -20.4, 1.2), (-15.0, -41.0, 1.5), (9.4, -51.4, 1.4), (16.0, -31.4, 1.3), (4.6, -26.6, 0.8))])
    slabs = flags(x + 0.2 * noise(x, z, 0.5, 6), z + 0.2 * noise(x, z, 0.5, 7), 0.85,
                  [(148, 138, 114), (132, 124, 104), (160, 149, 122), (124, 122, 96)], (58, 78, 40), 0.05)
    g.lay(slabs * (0.85 + 0.25 * noise(x, z, 0.25, 8))[..., None], np.clip((stone_at - 0.35 + 0.5 * (noise(x, z, 0.9, 10) - 0.5)) * 8, 0, 1) * fringe)
    # 3. Leaf litter and shade under the walnuts.
    for cx, cz in WALNUTS:
        d = np.hypot(x - cx, z - cz) + 0.9 * (noise(x, z, 0.8, 11) - 0.5)
        g.lay(np.asarray((92, 68, 38)) * blades[..., None], smooth(3.0, 1.2, d) * 0.8 * fringe)
    leaves(g, 1500, lambda px, pz: min(math.hypot(px - cx, pz - cz) for cx, cz in WALNUTS) < 3.4, 12, (0.07, 0.13),
           ((224, 178, 52), (200, 140, 44), (168, 100, 40), (232, 198, 90)))
    # 4. The rill from the spring: mud, then water, then a thread of light.
    water = line(x, z, RILL) + 0.3 * (noise(x, z, 0.7, 13) - 0.5)
    ends = smooth(14.2, 12.6, x)
    g.lay(np.asarray((84, 66, 46)) * blades[..., None], smooth(0.85, 0.5, water) * 0.9 * ends)
    g.lay(np.asarray((50, 112, 146)) * (0.8 + 0.4 * noise(x, z, 0.3, 14))[..., None], smooth(0.44, 0.36, water) * ends)
    g.lay((156, 208, 226), smooth(0.2, 0.05, np.abs(water - 0.12)) * (noise(x * 2.0, z, 0.4, 15) > 0.55) * 0.8 * ends)
    # The spring's pool is the game's own water: a muddy bank round it, nothing painted over it.
    pool = np.hypot(x - POND[0], z - POND[1]) + 0.2 * (noise(x, z, 0.7, 47) - 0.5)
    g.lay(np.asarray((96, 80, 54)) * blades[..., None], smooth(POND[2] + 0.6, POND[2] + 0.2, pool) * 0.85)
    # 5. Side trails, then the path itself: gravel in the ridge's own ochre, two ruts, a grassy crown.
    for trail in TRAILS:
        d = line(x, z, trail) + 0.35 * (noise(x, z, 0.6, 16) - 0.5)
        g.lay(np.asarray((132, 104, 70)) * (0.84 + 0.3 * noise(x, z, 0.12, 17))[..., None], smooth(0.62, 0.36, d) * 0.92)
    gravel(g, path)
    # 6. Lightning scorches: a black star burnt into the ground, its glassy middle faintly blue.
    for k, (cx, cz, r) in enumerate(SCORCHES):
        d = np.hypot(x - cx, z - cz)
        a = np.arctan2(z - cz, x - cx)
        spikes = r * (0.55 + 0.45 * np.abs(np.sin(a * 3.5 + k)) ** 2 + 0.25 * (noise(a * 2 + 9, d, 0.6, 18 + k) - 0.5))
        g.lay((30, 26, 27), smooth(0.1, -0.25, d - spikes) * 0.85)
        g.lay((86, 130, 160), smooth(0.3 * r, 0.1 * r, d) * 0.7)
    # 7. Wild flowers: thousands of dots in drifts of one colour each.
    import random
    rng = random.Random(19)
    for colour, seed, n in (((238, 190, 44), 21, 3000), ((132, 88, 190), 22, 2600), ((236, 232, 220), 23, 1500), ((106, 138, 226), 24, 1700), ((220, 92, 58), 25, 1000)):
        field = noise(x, z, 3.4, seed)
        dots(g, rng, n * 3, lambda i, j: field[j, i] > 0.72 and path[j, i] > 1.7 and water[j, i] > 0.5 and pool[j, i] > POND[2] + 0.5 and fringe[j, i] > 0.9, lambda px: colour, 0.03, 0.06)
    g.clear(smooth(POND[2] + 0.02, POND[2] - 0.1, np.hypot(x - POND[0], z - POND[1])))
    g.tone(0.8, 0.9)
    g.save("ground-ridge")


def gravel(g, path):
    """The wild path: ochre chips, two ruts, a grassy crown, a broken edge (`path`: distance to its middle)."""
    x, z = g.x, g.z
    edge = 1.42 + 0.55 * (noise(x, z, 0.9, 40) - 0.5) + 0.2 * (noise(x, z, 0.2, 41) - 0.5)
    cover = smooth(0.12, -0.1, path - edge)
    chips = hash2(np.floor(x * 17 + 3 * noise(x, z, 0.2, 42)), np.floor(z * 17))
    tones = np.asarray([(134, 110, 77), (124, 101, 70), (145, 121, 86), (114, 93, 66), (154, 133, 99)])
    c = tones[np.minimum((chips * 5).astype(int), 4)] * (0.82 + 0.32 * noise(x, z, 1.3, 43))[..., None]
    bend = 0.16 * (noise(x, z, 1.5, 88) - 0.5)
    ruts = smooth(0.25, 0.04, np.abs(path - 0.62 + bend))
    c *= (1.13 - 0.31 * smooth(0.79, 1.52, path) + 0.07 * bend)[..., None]
    c = c * (1 - 0.24 * ruts[..., None])
    g.lay(c, cover)
    g.lay(np.asarray((84, 112, 50)) * (0.8 + 0.4 * chips)[..., None], smooth(0.26, 0.06, path) * (noise(x, z, 0.8, 44) > 0.5) * 0.75)
    g.lay((62, 92, 42), smooth(0.28, 0.0, np.abs(path - edge)) * (noise(x * 2, z, 0.22, 45) > 0.56) * 0.85)
    slab = np.hypot(np.mod(x * 1.1 + 2.6 * np.floor(z / 0.9), 1.0) - 0.5, np.mod(z, 0.9) - 0.45)
    pick = hash2(np.floor(x * 1.1 + 2.6 * np.floor(z / 0.9)), np.floor(z / 0.9))
    stone = slab + 0.1 * (noise(x, z, 0.14, 46) - 0.5) - 0.23 * pick
    mask = (pick > 0.72) * (path < 1.2)
    g.lay((73, 53, 37), g.edge(np.roll(stone, 2, axis=0) - 0.024) * mask * 0.78)
    lip = g.edge(stone + 0.048) + 0.55 * g.edge(np.roll(stone, 2, axis=0))
    g.lay(np.asarray((188, 174, 148)) * (0.72 + 0.2 * lip)[..., None], g.edge(stone) * mask)


# ------------------------------------------------------------------ the car park
BAYS = 2.0  # a bay's width (m); GaleLayout.CAR_PARK stands in them


def glimmer(g, r, cz):
    """A broken sky reflection, brightest by the far rim."""
    arc = g.edge(np.abs(r - 0.81) - 0.046) * (g.z < cz)
    flashes = smooth(0.51, 0.74, noise(g.x * 0.28, g.z, 0.11, 73))
    g.lay((199, 233, 250), np.maximum(arc * 0.84, flashes * (r < 0.72) * 0.73))


def south():
    """The car park's asphalt, bays and the brick walk in."""
    g = Ground(-20.0, 16.2, 40.0, 9.3, 51.2)
    x, z = g.x, g.z
    g.lay(np.asarray((60, 63, 72)) * (0.84 + 0.3 * noise(x, z, 0.09, 50))[..., None], np.ones_like(x))
    g.lay((34, 36, 43), 0.5 * smooth(0.55, 0.8, noise(x, z, 1.9, 51)))
    g.lay((16, 17, 22), 0.8 * (np.abs(noise(x, z, 1.5, 52) - 0.5) < 0.005))
    for cx in (-13.1, -7.0, 5.0, 11.0):  # oil under the cars
        g.lay((20, 20, 24), 0.6 * smooth(0.5, 0.2, np.hypot(x - cx, z - 18.6)))
    worn = 0.65 + 0.35 * smooth(0.25, 0.6, noise(x, z, 0.35, 53))
    bay = np.abs(np.mod(x + BAYS / 2 + BAYS / 2, BAYS) - BAYS / 2)
    marks = g.edge(BAYS / 2 - 0.05 - bay) * ((z < 19.9) | (z > 23.2)) * (np.abs(x) > 1.9)
    for cx, cz, t in ((-5.0, 21.5, 1), (9.0, 21.5, 1), (-14.0, 21.5, 1)):
        shaft = rect(x, z, cx - 0.8, cx + 0.3, cz - 0.07, cz + 0.07)
        head = np.maximum(np.abs(z - cz) - (cx + 0.9 - x) * 0.55, cx + 0.3 - x)
        marks = np.maximum(marks, np.maximum(g.edge(shaft), g.edge(head)))
    g.lay(WHITE, marks * worn)
    for cx, word, col in ((-3.0, "W", WEST_BLUE), (3.0, "E", EAST_RED)):
        b = rect(x, z, cx - 0.9, cx + 0.9, 16.9, 19.8)
        g.lay(col, g.edge(b) * worn * 0.95)
        g.lay(WHITE, g.stencil(word, cx, 18.5, 0.8) * worn)
    # The brick walk in from the car park, cut by the line, and a walk along the railing's foot.
    walk = np.minimum(rect(x, z, -1.7, 1.7, 16.2, 25.5), rect(x, z, -20, 20, 16.2, 16.95))
    laid = np.where((x < 0)[..., None], bricks(z, x, 0.42, 0.2, 0.5, WEST_WALK, (26, 34, 54)), bricks(z, x, 0.42, 0.2, 0.5, EAST_WALK, (62, 26, 22)))
    g.lay(laid, g.edge(walk))
    g.lay(BRASS, g.edge(rect(x, z, -0.07, 0.07, 16.2, 25.5)))
    for cx, cz, rx, rz in ((-8.8, 20.9, 1.5, 0.5), (6.8, 20.6, 1.2, 0.45), (14.0, 22.0, 1.3, 0.5)):
        r = np.hypot((x - cx) / rx, (z - cz) / rz) + 0.35 * (noise(x, z, 0.45, 54) - 0.5)
        g.lay((98, 138, 184), 0.75 * np.clip((1.0 - r) * 8, 0, 1))
        glimmer(g, r, cz)
    # Painted stops echo the two colours of the town on the way in.
    for side, colour in ((-1, WEST_BLUE), (1, EAST_RED)):
        mid = np.abs(np.mod(x, BAYS) - BAYS / 2)
        stop = g.edge(mid - 0.68) * (x * side > 2) * g.edge(np.abs(z - 17.18) - 0.105)
        g.lay(colour, stop)
        g.lay(WHITE, stop * (mid > 0.45))
    leaves(g, 260, lambda px, pz: True, 55)
    g.tone(0.74, 0.84)
    g.save("ground-south")


MAKERS = {"town": town, "ridge": ridge, "south": south}

if __name__ == "__main__":
    for name in sys.argv[1:] or list(MAKERS):
        MAKERS[name]()
