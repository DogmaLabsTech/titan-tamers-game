"""Paints the four small tiling pictures the ground, the paths, the hedges and the water are drawn with:

  assets/story/ground/grass_paint.png   a field of grass tufts seen from the game's camera
  assets/story/ground/earth_paint.png   trodden earth with stones pressed into it
  assets/story/ground/leaf_paint.png    a wall of leaves in soft round clusters
  assets/story/ground/water_paint.png   ripples, sparkles and foam for the ponds and rivers

Run from the repo root:
  uv run --with pillow --with numpy python3 scripts/story/paint/make_ground_paint.py [grass] [earth] [leaf] [water]
Self-made: every stroke comes from a fixed seed, nothing is copied or sampled.

Why a picture: the game's camera never turns, so a field can be painted once as that camera sees it: every tuft
stands up the screen (north), dark at the root and light at the tip, the nearer ones over the farther ones. Laid
flat on the ground it reads as deep grass, for no triangles at all, and a few texture reads cost the iPad less
than the noise they replace.

grass_paint.png, GRASS_TILE metres across (grass_paint.gdshaderinc, town_grass()):
  R  how light the blade is: 0 in the gaps at the roots, 1 at a lit tip; its mean is kept at 0.5, so far off
     (where the picture shrinks to its mean) the field keeps its colour
  G  each tuft's own number (which way its green leans)
  B  slow, soft noise, for the field's big light and dark patches
  A  small flowers lying open in the grass: 0 none, about 0.5 a petal, 1 the flower's middle
earth_paint.png, EARTH_TILE metres across (earth_paint.gdshaderinc):
  R  how light the earth is: lit from the top left over its clods, cracks and footworn hollows; mean kept at 0.5
  G  how light a stone is where one shows (only read where B says so)
  B  stones: 0 none, 1 on a stone; the small ones cover less, so a shader can keep only the big ones
  A  slow noise, for damp and dry patches
leaf_paint.png, LEAF_TILE metres across (leaf_paint.gdshaderinc):
  R  how light the leaf is: 0 in the gaps between clusters, 1 on a cluster's sunny side; mean kept at 0.5
  G  each leaf's own number
  B, A  which way the leaves face here (right, up; 0.5 is straight out), so light falls on round clusters
water_paint.png, WATER_TILE metres across (water_paint.gdshaderinc):
  R  the bright web light makes in shallow water
  G  slow, soft noise
  B  foam: bubbles bunched in patches
  A  small sparkles
"""

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "assets", "story", "ground"))
SIZE = 1024
## Drawn this many times bigger, then shrunk: smooth edges.
OVER = 2
## Metres one picture covers (grass_paint.gdshaderinc: GRASS_TILE; earth_paint.gdshaderinc: EARTH_TILE;
## leaf_paint.gdshaderinc: LEAF_TILE; water_paint.gdshaderinc: WATER_TILE).
GRASS_TILE = 8.0
EARTH_TILE = 4.0
LEAF_TILE = 2.4
WATER_TILE = 6.0


def soft_noise(rng, size, lowest, highest, fall=1.0):
    """Tiling noise 0..1 (evenly spread) from whole-number waves between `lowest` and `highest` a picture."""
    fx = np.fft.fftfreq(size) * size
    fy = np.fft.rfftfreq(size) * size
    reach = np.hypot(fx[:, None], fy[None, :])
    keep = (reach >= lowest) & (reach <= highest)
    phase = rng.uniform(0, 2 * np.pi, reach.shape)
    power = np.where(keep, 1.0 / np.maximum(reach, 1.0) ** fall, 0.0) * rng.normal(1.0, 0.3, reach.shape)
    field = np.fft.irfft2(power * np.exp(1j * phase), s=(size, size))
    # Spread evenly: every value is as common as the next, so a threshold gives that share of the ground.
    order = np.argsort(np.argsort(field, axis=None)).reshape(field.shape)
    return order / (field.size - 1.0)


def grass():
    rng = np.random.default_rng(20261222)
    big = SIZE * OVER
    px = big / GRASS_TILE
    # Which parts of the field stand taller and shaggier (the rest is short and soft).
    shaggy = soft_noise(rng, 256, 1, 5, 1.2)
    ground = Image.new("RGB", (big, big), (76, 128, 0))
    draw = ImageDraw.Draw(ground)
    tufts = []
    step = 0.12
    cells = int(round(GRASS_TILE / step))
    for row in range(cells):
        for col in range(cells):
            x = (col + rng.uniform(0, 1)) * GRASS_TILE / cells
            y = (row + rng.uniform(0, 1)) * GRASS_TILE / cells
            tall = shaggy[int(y / GRASS_TILE * 256) % 256, int(x / GRASS_TILE * 256) % 256]
            tufts.append((x, y, tall, rng.uniform(0, 1), rng.integers(1 << 30)))
    # A tuft over the edge is drawn again on the other side; the farther (northern) ones first.
    copies = [(x + dx * GRASS_TILE, y + dy * GRASS_TILE, tall, own, seed) for x, y, tall, own, seed in tufts
              for dx in (-1, 0, 1) for dy in (-1, 0, 1)
              if -0.5 < x + dx * GRASS_TILE < GRASS_TILE + 0.5 and -0.5 < y + dy * GRASS_TILE < GRASS_TILE + 0.5]
    copies.sort(key=lambda t: t[1])
    for x, y, tall, own, seed in copies:
        mine = np.random.default_rng(seed)
        blades = 5 + int(tall * 4)
        length = 0.12 + 0.19 * tall
        light = 0.82 + 0.18 * mine.uniform(-1, 1) + 0.1 * tall
        spread = 0.06 + 0.036 * tall
        order = sorted(range(blades), key=lambda k: -abs(k - (blades - 1) / 2.0))
        for k in order:
            share = (k / (blades - 1.0)) * 2.0 - 1.0
            lean = share * 0.85 + mine.uniform(-0.18, 0.18)
            long = length * (1.0 - 0.35 * abs(share)) * mine.uniform(0.85, 1.12)
            wide = 0.017 * mine.uniform(0.85, 1.25)
            foot = np.array([x + share * spread, y + mine.uniform(-0.012, 0.012)])
            # A blade curves: up first, then over to its own side.
            points = []
            for j in range(6):
                t = j / 5.0
                bend = lean * (0.35 * t + 0.65 * t * t)
                points.append(foot + np.array([bend * long * 0.75, -long * t * (1.0 - 0.18 * abs(lean) * t)]))
            # The sun is up on the left: a blade leaning that way shows its lit side.
            lit = light * (1.0 - 0.16 * lean)
            for j in range(5):
                a, b = points[j], points[j + 1]
                way = b - a
                side = np.array([-way[1], way[0]])
                side = side / max(np.hypot(*side), 1e-6)
                wa = wide * (1.0 - (j / 5.0) ** 1.8)
                wb = wide * (1.0 - ((j + 1) / 5.0) ** 1.8)
                t = (j + 0.6) / 5.0
                shade = (0.16 + 0.78 * t ** 0.8) * lit
                colour = (int(np.clip(shade, 0, 1) * 255), int(np.clip(own, 0, 1) * 255), 0)
                poly = [a + side * wa, b + side * wb, b - side * wb, a - side * wa]
                draw.polygon([(float(p[0] * px), float(p[1] * px)) for p in poly], fill=colour)
    small = ground.resize((SIZE, SIZE), Image.LANCZOS)
    pixels = np.asarray(small).astype(float) / 255.0
    blade = pixels[..., 0]
    # The mean at 0.5 (far off the picture shrinks to it), the spread kept.
    blade = np.clip((blade - blade.mean()) * 1.13 + 0.5, 0, 1)
    slow = soft_noise(rng, SIZE, 1, 9, 1.6)
    flowers = Image.new("L", (big, big), 0)
    pen = ImageDraw.Draw(flowers)
    # Little open flowers, bunched: a bunch is a handful within half a metre.
    for _ in range(34):
        cx, cy = rng.uniform(0, GRASS_TILE, 2)
        for _ in range(rng.integers(5, 12)):
            a, r = rng.uniform(0, 2 * math.pi), 0.5 * math.sqrt(rng.uniform(0, 1))
            fx, fy = cx + r * math.cos(a), cy + r * math.sin(a) * 0.85
            petal = rng.uniform(0.021, 0.035)
            turn = rng.uniform(0, 2 * math.pi)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    ox, oy = (fx + dx * GRASS_TILE) * px, (fy + dy * GRASS_TILE) * px
                    if not (-40 < ox < big + 40 and -40 < oy < big + 40):
                        continue
                    for k in range(5):
                        pa = turn + 2 * math.pi * k / 5
                        ex, ey = ox + math.cos(pa) * petal * px * 1.05, oy + math.sin(pa) * petal * px * 0.9
                        s = petal * px * 0.78
                        pen.ellipse([ex - s, ey - s * 0.88, ex + s, ey + s * 0.88], fill=132)
                    s = petal * px * 0.76
                    pen.ellipse([ox - s, oy - s * 0.88, ox + s, oy + s * 0.88], fill=255)
    petals = np.asarray(flowers.resize((SIZE, SIZE), Image.LANCZOS)).astype(float) / 255.0
    save("grass_paint.png", [blade, pixels[..., 1], slow, petals])


def earth():
    rng = np.random.default_rng(20261225)
    size = SIZE
    # The ground's shape: broad hollows and low, worn mounds; its light is its slope towards the top left.
    mounds = soft_noise(rng, size, 5, 20, 1.3)
    grain = soft_noise(rng, size, 70, 260, 0.3)
    broad = soft_noise(rng, size, 2, 8, 1.2)
    height = broad * 0.8 + np.clip(mounds, 0.25, 0.85) * 0.8
    # Crumbs of earth lying loose: tiny lit dots with a dark foot, bunched.
    crumbs = Image.new("L", (size * OVER, size * OVER), 128)
    pen = ImageDraw.Draw(crumbs)
    for _ in range(2600):
        x, y = rng.uniform(0, size, 2)
        if broad[int(y) % size, int(x) % size] > rng.uniform(0.2, 0.9):
            continue
        r = rng.uniform(1.2, 3.4) * OVER
        x, y = x * OVER, y * OVER
        pen.ellipse([x - r + r * 0.35, y - r * 0.8 + r * 0.5, x + r + r * 0.35, y + r * 0.8 + r * 0.5], fill=78)
        pen.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], fill=int(rng.uniform(140, 185)))
    loose = np.asarray(crumbs.filter(ImageFilter.GaussianBlur(1.6)).resize((size, size), Image.LANCZOS)).astype(float) / 255.0 - 0.5
    # Stones: worn ovals of mixed sizes, most small, bunched; each sits in its own shadow.
    stones = np.zeros((size, size))
    shade = np.zeros((size, size))
    pit = np.ones((size, size))
    where = soft_noise(rng, 128, 2, 7, 1.0)
    sizes = np.sort(np.concatenate([rng.uniform(15, 24, 16), rng.uniform(8, 14, 60), rng.uniform(3.5, 7.0, 330)]))
    for r in sizes:
        for _try in range(12):
            x, y = rng.uniform(0, size, 2)
            if rng.random() < where[int(y / 8) % 128, int(x / 8) % 128] ** 1.6 + (0.25 if r > 14 else 0.0):
                break
        turn, flat = rng.uniform(0, math.pi), rng.uniform(0.62, 0.95)
        reach = int(r * 1.8) + 4
        ys, xs = np.arange(int(y) - reach, int(y) + reach + 1), np.arange(int(x) - reach, int(x) + reach + 1)
        gx, gy = np.meshgrid(xs - x, ys - y)
        u = (gx * math.cos(turn) + gy * math.sin(turn)) / r
        v = (-gx * math.sin(turn) + gy * math.cos(turn)) / (r * flat)
        a = np.arctan2(v, u)
        d = (np.abs(u) ** 2.4 + np.abs(v) ** 2.4) ** (1 / 2.4) * (1.0 + 0.07 * np.sin(3 * a + turn * 5) + 0.04 * np.sin(5 * a + turn * 9))
        at = np.ix_(ys % size, xs % size)
        # Its shadow falls down and right.
        sx, sy = gx - r * 0.22, gy - r * 0.3
        su = (sx * math.cos(turn) + sy * math.sin(turn)) / r
        sv = (-sx * math.sin(turn) + sy * math.cos(turn)) / (r * flat)
        pit[at] *= 1.0 - 0.62 * np.clip((1.34 - np.hypot(su, sv)) / 0.45, 0, 1)
        cover = np.clip((1.0 - d) * r * 0.7 + 0.5, 0, 1)
        dome = np.sqrt(np.clip(1.0 - np.clip(d, 0, 1) ** 2.6, 0, 1))
        light = 0.42 + 0.3 * dome - 0.26 * (gx * 0.6 + gy * 0.8) / r * np.clip(d, 0, 1) + rng.uniform(-0.13, 0.13)
        light += 0.1 * (np.clip(1.0 - np.abs(d - 0.72) / 0.14, 0, 1)) * (gx + gy < 0)
        # A warm lip over the little hollow where a pebble presses into the path.
        light += 0.19 * np.exp(-((d - 0.76) / 0.18) ** 2) * (gy + gx * 0.65 < 0)
        light -= 0.17 * np.clip((d - 0.68) * 3, 0, 1) * (gy > 0)
        shade[at] = shade[at] * (1 - cover) + light * cover
        stones[at] = np.maximum(stones[at] * (1 - cover), cover * (1.0 if r > 14 else 0.8 if r > 7 else 0.6))
    slope = (np.roll(height, -3, 0) - np.roll(height, 3, 0)) * 0.8 + (np.roll(height, -3, 1) - np.roll(height, 3, 1)) * 0.6
    light = 0.5 + slope * 1.6 + (broad - 0.5) * 0.35 + (grain - 0.5) * 0.09 + loose * 0.8
    light = (light - light.mean()) * pit + 0.5 * pit
    light = np.clip(light * 0.5 / light.mean(), 0, 1)
    save("earth_paint.png", [light, shade, stones, soft_noise(rng, size, 1, 6, 1.3)])


def leaves():
    rng = np.random.default_rng(20261224)
    size = 512
    big = size * OVER
    px = big / LEAF_TILE
    # Round clusters, one to a jittered cell; the leaves of each lie over its dome, the outer ones first.
    cells = 6
    clusters = []
    for row in range(cells):
        for col in range(cells):
            clusters.append(((col + rng.uniform(0.15, 0.85)) * LEAF_TILE / cells, (row + rng.uniform(0.15, 0.85)) * LEAF_TILE / cells,
                             rng.uniform(0.24, 0.34), rng.uniform(-1, 1)))
    todo = []
    for cx, cy, reach, own in clusters:
        for _ in range(46):
            a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0, 1))
            todo.append((r, cx + math.cos(a) * r * reach, cy + math.sin(a) * r * reach, a, own, rng.integers(1 << 30)))
    # A few loose leaves deep in the gaps, under everything.
    for _ in range(260):
        todo.append((1.5, rng.uniform(0, LEAF_TILE), rng.uniform(0, LEAF_TILE), rng.uniform(0, 2 * math.pi), 0.0, rng.integers(1 << 30)))
    todo.sort(key=lambda t: -t[0])
    tone = Image.new("RGBA", (big, big), (26, 128, 128, 128))
    draw = ImageDraw.Draw(tone)
    for r, x, y, a, own, seed in todo:
        mine = np.random.default_rng(seed)
        # Tips point out of the cluster and hang a little.
        way = np.array([math.cos(a), math.sin(a) + 0.35]) * (0.4 + r) + mine.uniform(-0.5, 0.5, 2)
        way /= max(np.hypot(*way), 1e-6)
        side = np.array([-way[1], way[0]])
        long, wide = 0.115 * mine.uniform(0.8, 1.2), 0.062 * mine.uniform(0.85, 1.15)
        out = min(r, 1.0)
        nx, ny = math.cos(a) * out * 0.8, -math.sin(a) * out * 0.8
        # Lit from the upper left; deep where a cluster turns under.
        dome = 0.52 + 0.3 * (-nx * 0.55 + ny * 0.85) + 0.1 * own + 0.1 * (1.0 - out)
        if r > 1.2:
            dome, nx, ny = 0.17, 0.0, 0.0
        dome += mine.uniform(-0.09, 0.09)
        number = int(mine.uniform(0, 255))
        foot = np.array([x, y]) - way * long * 0.5
        for half in (-1.0, 1.0):
            # Each half of the leaf catches the light its own way; the rib between them reads as a fold.
            lit = dome + 0.10 * half * (1.0 if side[1] * half < 0 else -1.0) * (1.0 if half > 0 else -1.0)
            for part in range(3):
                t0, t1 = part / 3.0, (part + 1) / 3.0
                pts = []
                for t in np.linspace(t0, t1, 4):
                    pts.append(foot + way * long * t)
                for t in np.linspace(t1, t0, 4):
                    pts.append(foot + way * long * t + side * half * wide * 0.5 * math.sin(math.pi * min(t * 0.93 + 0.05, 1.0)) ** 0.8)
                shade = np.clip(lit + 0.23 * (t1 - 0.6), 0, 1)
                colour = (int(shade * 255), number, int(127.5 + nx * 127), int(127.5 + ny * 127))
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        move = np.array([dx, dy]) * LEAF_TILE
                        if not (-0.2 < x + move[0] < LEAF_TILE + 0.2 and -0.2 < y + move[1] < LEAF_TILE + 0.2):
                            continue
                        draw.polygon([(float((q[0] + move[0]) * px), float((q[1] + move[1]) * px)) for q in pts], fill=colour)
    # Each channel on its own: a resize must not weigh the colours by the last one.
    bands = [np.asarray(b.resize((size, size), Image.LANCZOS)).astype(float) / 255.0 for b in tone.split()]
    bands[0] = np.clip(bands[0] - bands[0].mean() + 0.5, 0, 1)
    save("leaf_paint.png", bands)


def web(rng, cells, soft):
    """The bright web of light in shallow water: how near a point is to the border between two of `cells` x `cells`
    jittered round cells, tiling."""
    grid = SIZE // 2
    y, x = np.mgrid[0:grid, 0:grid] / grid * cells
    jitter = rng.uniform(0.1, 0.9, (cells, cells, 2))
    # The lines wander, so no border is ruled straight.
    wx = (soft_noise(rng, grid, 2, 10, 1.0) - 0.5) * 0.55
    wy = (soft_noise(rng, grid, 2, 10, 1.0) - 0.5) * 0.55
    x, y = x + wx, y + wy
    near = np.full((grid, grid), 9.0)
    second = np.full((grid, grid), 9.0)
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            cx, cy = ix + dx, iy + dy
            spot = jitter[cy % cells, cx % cells]
            d = np.hypot(cx + spot[..., 0] - x, cy + spot[..., 1] - y)
            second = np.where(d < near, near, np.minimum(second, d))
            near = np.minimum(near, d)
    return np.clip(1.0 - (second - near) / soft, 0, 1) ** 2


def bigger(field):
    image = Image.fromarray((np.clip(field, 0, 1) * 255).astype(np.uint8))
    # Wrapped a little past each edge first, so the resize tiles.
    pad = 8
    wide = np.pad(np.asarray(image), pad, mode="wrap")
    scale = SIZE // field.shape[0]
    out = Image.fromarray(wide).resize((wide.shape[1] * scale, wide.shape[0] * scale), Image.BICUBIC)
    return np.asarray(out).astype(float)[pad * scale:-pad * scale, pad * scale:-pad * scale] / 255.0


def water():
    rng = np.random.default_rng(20261223)
    lines = np.clip(web(rng, 8, 0.24) * 0.96 + web(rng, 16, 0.14) * 0.32, 0, 1)
    slow = soft_noise(rng, SIZE, 1, 8, 1.4)
    # Foam: round bubbles of mixed sizes, bunched where a slow noise is high.
    big = Image.new("L", (SIZE * OVER, SIZE * OVER), 0)
    pen = ImageDraw.Draw(big)
    where = soft_noise(rng, 256, 3, 14, 0.8)
    for _ in range(5200):
        x, y = rng.uniform(0, 1, 2)
        if where[int(y * 256) % 256, int(x * 256) % 256] < 0.5:
            continue
        r = SIZE * OVER * 0.0028 * rng.uniform(0.6, 2.6)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                ox, oy = (x + dx) * SIZE * OVER, (y + dy) * SIZE * OVER
                pen.ellipse([ox - r, oy - r * 0.8, ox + r, oy + r * 0.8], fill=255)
    foam = np.asarray(big.filter(ImageFilter.GaussianBlur(3)).resize((SIZE, SIZE), Image.LANCZOS)).astype(float) / 255.0
    glints = Image.new("L", (SIZE * OVER, SIZE * OVER), 0)
    pen = ImageDraw.Draw(glints)
    for _ in range(150):
        x, y = rng.uniform(0.02, 0.98, 2) * SIZE * OVER
        long, thin = rng.uniform(12, 25), rng.uniform(2.1, 3.2)
        # A short companion glint on the next swell.
        if long > 20:
            pen.ellipse([x + 12, y + 8, x + 25, y + 12], fill=192)
        pen.polygon([(x - long, y), (x, y - thin), (x + long, y), (x, y + thin)], fill=255)
        pen.polygon([(x - thin, y), (x, y - long * 0.55), (x + thin, y), (x, y + long * 0.55)], fill=255)
    sparkle = np.asarray(glints.resize((SIZE, SIZE), Image.LANCZOS)).astype(float) / 255.0
    save("water_paint.png", [bigger(lines), slow, foam, sparkle])


def save(name, channels):
    os.makedirs(OUT, exist_ok=True)
    stack = np.stack([np.clip(c, 0, 1) for c in channels], axis=-1)
    path = os.path.join(OUT, name)
    Image.fromarray((stack * 255 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=True)
    print("%s %d KB, means %s" % (name, os.path.getsize(path) // 1024, [round(float(c.mean()), 3) for c in channels]))


if __name__ == "__main__":
    wanted = sys.argv[1:] or ["grass", "earth", "leaf", "water"]
    if "grass" in wanted:
        grass()
    if "earth" in wanted:
        earth()
    if "leaf" in wanted:
        leaves()
    if "water" in wanted:
        water()
