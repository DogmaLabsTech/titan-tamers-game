"""Paints the battle effects' two pictures, all by code (our own; nothing traced or downloaded):
  python3 scripts/battle/fx_art/paint_fx.py assets/battle/fx
- fx_sheet.png, 1024 x 1024: 4 x 4 painted shapes for the effects' cards (FxKit.CELLS). Its channels are not
  colours: red = heat (1 in the core, 0 at the edge: the shader's three-colour ramp), green = painted light
  (brush strokes, lit from the upper left), blue = the order the shape breaks up in (low goes first),
  alpha = the shape.
- fx_noise.png, 256 x 256, tiles both ways: red = soft clouds, green = cells (caustics, cracks),
  blue = long strands (for flows, along v).
Needs only numpy.
"""

import struct
import sys
import zlib

import numpy as np

CELL = 256
rng = np.random.default_rng(1222)


def save(path, rgba):
    data = (np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = data.shape[:2]
    raw = b"".join(b"\0" + data[y].tobytes() for y in range(h))

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def clouds(n, low, falloff=1.8, stretch=(1.0, 1.0)):
    """Tiling noise, 0..1 evenly spread: random waves, weaker the finer they are."""
    fy = np.fft.fftfreq(n)[:, None] * n * stretch[1]
    fx = np.fft.fftfreq(n)[None, :] * n * stretch[0]
    f = np.sqrt(fx * fx + fy * fy)
    amp = np.where(f < low, 0, 1 / np.maximum(f, 1) ** falloff)
    out = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * amp).real
    rank = np.argsort(np.argsort(out.ravel())).reshape(n, n) / (n * n - 1)
    return rank


def grid():
    a = (np.arange(CELL) + 0.5) / CELL * 2 - 1
    x, y = np.meshgrid(a, -a)
    return x, y


X, Y = grid()
R = np.hypot(X, Y)
TH = np.arctan2(Y, X)


def finish(alpha, heat, light, soft=0.55):
    """One cell: the break-up order mixes the heat (edges go first) with clouds."""
    edge = smooth(1.0, 0.9, np.maximum(abs(X), abs(Y)))  # never touches its neighbour
    order = np.clip(soft * heat + (1 - soft) * clouds(CELL, 3), 0, 1)
    return np.dstack([np.clip(heat, 0, 1), np.clip(light, 0, 1), order, np.clip(alpha, 0, 1) * edge])


def strokes(amount=0.16):
    """Soft upright brush marks."""
    return (clouds(CELL, 3, 2.3, (0.35, 0.9)) - 0.5) * amount


def along(points, radii, warp=0.05):
    """How deep each pixel is (1 in the middle, 0 at the edge) in a shape drawn as a thick curve."""
    wx, wy = (clouds(CELL, 2, 2.8) - 0.5) * warp, (clouds(CELL, 2, 2.8) - 0.5) * warp
    d = np.full_like(X, -1.0)
    for (px, py), r in zip(points, radii):
        d = np.maximum(d, 1 - np.hypot(X + wx - px, Y + wy - py) / r)
    return d


def flame(sway, curl, sides):
    """A fat-footed lick that sways up to a thin curled tip, with smaller licks peeling off it."""
    def lick(x0, y0, tall, wide, bend, tip, lean=0.0):
        pts, rad = [], []
        for t in np.linspace(0, 1, 90):
            pts.append((x0 + lean * t + bend * np.sin(t * np.pi * 1.5) * (0.3 + 0.7 * t) + tip * t ** 3.5, y0 + tall * t))
            rad.append(wide * (np.sqrt(max(1 - (1 - t / 0.20) ** 2, 0)) if t < 0.20 else ((1 - t) / 0.80) ** 1.25) + 0.004)
        return along(pts, rad)

    d = lick(0.0, -0.74, 1.62, 0.44, sway, curl)
    for side, foot, tall in sides:
        d = np.maximum(d, lick(side * 0.20, foot, tall, 0.24, side * 0.05, -side * 0.16, side * 0.34) * 0.85)
    a = smooth(0.0, 0.12, d) * smooth(-0.90, -0.42, Y)  # its foot melts into the ground
    heat = np.clip(d, 0, 1) ** 0.7 * (1.25 - 0.70 * smooth(-0.55, 0.75, Y)) + strokes(0.25)
    return finish(a, heat, 0.75 + strokes(0.4))


def puff(seed, count=8, spread=0.36):
    """A soft painted puff: lobes melted into each other, two quiet tones lit from the upper left, its
    edge worn to wisps."""
    r = np.random.default_rng(seed)
    wx, wy = (clouds(CELL, 2, 3.4) - 0.5) * 0.30, (clouds(CELL, 2, 3.4) - 0.5) * 0.30
    body = np.zeros_like(X)
    for k in range(count + 1):
        a = 2 * np.pi * k / count + r.uniform(-0.4, 0.4)
        far = 0 if k == count else spread * r.uniform(0.7, 1.15)
        rad = 0.46 if k == count else r.uniform(0.24, 0.40)
        dx, dy = X + wx - np.cos(a) * far, Y + wy - np.sin(a) * far
        body += np.exp(-(dx * dx + dy * dy) / (rad * rad) * 1.6)
    body = np.clip(body / np.percentile(body, 97), 0, 1)
    gy, gx = np.gradient(body)
    lit = (gx - gy) * -CELL * 0.055
    wisps = clouds(CELL, 3, 2.7)
    a = smooth(0.12, 0.80, body + (wisps - 0.5) * 0.36) * smooth(0.03, 0.22, body)
    tone = 0.66 + 0.20 * np.tanh(-lit * 1.1) + 0.14 * smooth(0.38, 0.62, wisps * 0.4 + 0.6 * (0.5 + 0.5 * np.tanh(-lit)))
    heat = np.clip(body * 0.75 + 0.15, 0, 1) + strokes(0.18)
    return finish(a * 0.92, heat, tone + strokes(0.10), 0.35)


def splash(seed, fan):
    """Water thrown up in a fan (fan) or out all round: curved tapering sheets, beads flying ahead."""
    r = np.random.default_rng(seed)
    foot = (0.0, -0.62) if fan else (0.0, 0.0)
    d = along([foot], [0.26 if fan else 0.30], 0.20)
    arms = 7 if fan else 8
    for k in range(arms):
        a = np.pi * (0.16 + 0.68 * k / (arms - 1)) + r.uniform(-0.08, 0.08) if fan else 2 * np.pi * k / arms + r.uniform(-0.25, 0.25)
        far = (0.55 + 0.80 * np.sin(a) * r.uniform(0.45, 1.0)) if fan else r.uniform(0.48, 0.86)
        bend = (0.55 if np.cos(a) < 0 else -0.55) * -abs(np.cos(a)) if fan else r.uniform(-0.45, 0.45)
        fat = r.uniform(0.15, 0.22)
        ts = np.linspace(0, 1, 60)
        pts = [(foot[0] + np.cos(a - bend * t) * far * t, foot[1] + np.sin(a - bend * t) * far * t) for t in ts]
        # Thrown up it draws out to round fingers; all round it ends in fat drops.
        thick = [fat * (1.0 - 0.72 * t) * (np.sqrt(max(1 - ((t - 0.9) / 0.1) ** 2, 0)) if t > 0.9 else 1.0) + 0.004 for t in ts] if fan else [fat * (1.0 - 0.55 * np.sin(np.pi * min(t / 0.85, 1.0))) * (np.sqrt(max(1 - ((t - 0.8) / 0.2) ** 2, 0)) if t > 0.8 else 1.0) + 0.004 for t in ts]
        d = np.maximum(d, along(pts, thick, 0.06))
        for j in range(2):
            t = r.uniform(1.03, 1.16) + 0.07 * j
            p = (foot[0] + np.cos(a - bend * t) * far * t, foot[1] + np.sin(a - bend * t) * far * t)
            d = np.maximum(d, along([p], [r.uniform(0.018, 0.045)], 0.0) * 0.6)
    a = smooth(0.0, 0.14, d)
    rim = smooth(0.55, 0.0, d)
    heat = 0.28 + 0.42 * rim + 0.34 * smooth(0.45, 0.95, clouds(CELL, 2, 3.0, (0.5, 0.8))) + strokes(0.15)
    light = 0.62 + 0.3 * (-X * 0.6 + Y * 0.8) + strokes(0.2)
    return finish(a * (0.80 + 0.20 * rim), heat, light, 0.3)


def droplet():
    v = (Y + 0.72) / 1.5
    w = 0.40 * np.where(v < 0.34, np.sqrt(np.clip(1 - ((0.34 - v) / 0.34) ** 2, 0, 1)), np.clip(1 - (v - 0.34) / 0.66, 0, 1) ** 1.25)
    d = np.where((v > 0) & (v < 1), 1 - np.abs(X) / np.maximum(w, 1e-3), -1)
    gleam = np.exp(-(((X + 0.13) / 0.08) ** 2 + ((Y + 0.12) / 0.16) ** 2))
    return finish(smooth(0, 0.12, d), 0.35 + 0.5 * smooth(0.4, 0.0, d) + gleam, 0.7 + 0.3 * gleam - 0.2 * X, 0.5)


def glint():
    """A four-pointed twinkle with a round heart."""
    def ray(u, v, long, wide):
        return np.clip(1 - np.abs(v) / long, 0, 1) ** 1.6 * np.exp(-(u / (wide * (np.clip(1 - np.abs(v) / long, 0, 1) + 0.04))) ** 2)

    c = np.sqrt(0.5)
    a = np.maximum(ray(X, Y, 0.94, 0.075), ray(Y, X, 0.62, 0.075))
    a = np.maximum(a, 0.55 * np.maximum(ray(c * (X + Y), c * (X - Y), 0.34, 0.07), ray(c * (X - Y), c * (X + Y), 0.34, 0.07)))
    a = np.clip(a + np.exp(-(R / 0.13) ** 2) + 0.28 * np.exp(-(R / 0.30) ** 2), 0, 1)
    return finish(a, a ** 0.6, np.ones_like(X), 0.9)


def disc():
    a = np.clip(1 - R / 0.95, 0, 1)
    a = a * a * (3 - 2 * a)
    return finish(a, a, np.ones_like(X), 0.9)


def streak():
    """A long lens of light, brighter to its head (up)."""
    v = (Y + 0.92) / 1.84
    w = 0.13 * np.sin(np.clip(v, 0, 1) ** 1.7 * np.pi) ** 0.8
    d = np.where((v > 0) & (v < 1), 1 - np.abs(X) / np.maximum(w, 1e-3), -1)
    a = smooth(0.0, 0.5, d) * smooth(0.0, 0.5, v)
    return finish(a, np.clip(d, 0, 1) * smooth(0.1, 0.8, v) * 1.2, np.ones_like(X), 0.8)


def flash():
    """The instant of a hit: a bright heart with long uneven brushed spikes."""
    r = np.random.default_rng(9)
    d = np.full_like(X, 0.0)
    for k in range(15):
        a = 2 * np.pi * k / 15 + r.uniform(-0.13, 0.13)
        far = r.uniform(0.50, 0.95) if k % 2 else r.uniform(0.38, 0.60)
        along = X * np.cos(a) + Y * np.sin(a)
        across = -X * np.sin(a) + Y * np.cos(a)
        w = 0.085 * np.clip(1 - along / far, 0, 1) ** 0.85 * np.clip(along / 0.12, 0, 1)
        d = np.maximum(d, np.where((along > 0) & (along < far), np.clip(1 - np.abs(across) / np.maximum(w, 1e-3), 0, 1), 0))
    core = np.clip(1 - R / 0.36, 0, 1)
    a = np.maximum(smooth(0.0, 0.25, d), smooth(0.0, 0.35, core))
    heat = np.clip(1.15 - R * 1.05, 0, 1) * (0.55 + 0.45 * np.maximum(d, core)) + 0.4 * core + strokes(0.12)
    return finish(a, heat, np.ones_like(X), 0.6)


def slash():
    """A claw's crescent: thin at both ends, a hard outer edge, brushed inside."""
    cx, cy, rad = -0.78, 0.0, 1.10
    r = np.hypot(X - cx, Y - cy)
    ang = np.arctan2(Y - cy, X - cx)
    t = np.clip(1 - np.abs(ang) / 0.92, 0, 1)
    w = 0.52 * np.sin(np.clip(t, 0, 1) * np.pi / 2) ** 1.3
    inner = (rad + 0.18 - r) / np.maximum(w, 1e-3)
    d = np.where((inner > 0) & (inner < 1), inner, -1)
    hair = clouds(CELL, 3, 2.2, (1.0, 0.25))
    a = smooth(0.0, 0.08, d) * smooth(1.0, 0.35, d + (hair - 0.5) * 0.7)
    return finish(a, 1.05 - np.clip(d, 0, 1) * 1.1, np.ones_like(X), 0.6)


def bubble():
    d = 1 - R / 0.82
    rim = np.exp(-((R - 0.74) / 0.055) ** 2)
    gleam = np.exp(-(((X + 0.34) / 0.13) ** 2 + ((Y - 0.38) / 0.10) ** 2)) + 0.5 * np.exp(-(((X - 0.36) / 0.08) ** 2 + ((Y + 0.40) / 0.07) ** 2))
    a = np.clip(rim + gleam + 0.16 * smooth(0, 0.1, d), 0, 1) * smooth(-0.04, 0.04, d)
    return finish(a, np.clip(0.3 + rim * 0.5 + gleam, 0, 1), np.ones_like(X), 0.6)


def mote():
    """A round spark: a small hot heart in a soft halo that is gone well before the card's edge."""
    halo = np.clip(1 - R / 0.92, 0, 1) ** 2.2
    heart = smooth(0.26, 0.08, R)
    a = np.clip(0.62 * halo + heart, 0, 1)
    heat = np.clip(0.18 + 0.55 * halo + 0.75 * heart, 0, 1)
    return np.dstack([heat, np.ones_like(X), a, a])


def sheet():
    cells = [flame(0.16, -0.26, [(1, -0.52, 0.72), (-1, -0.55, 0.46)]), flame(-0.20, 0.24, [(-1, -0.50, 0.80)]),
             flame(0.10, 0.22, [(1, -0.55, 0.52), (-1, -0.50, 0.66)]), flame(-0.12, -0.20, [(1, -0.52, 0.44)]),
             puff(3), puff(8, 7, 0.40), puff(21, 9, 0.38), splash(5, True),
             droplet(), glint(), disc(), streak(),
             flash(), slash(), bubble(), splash(14, False)]
    cells[8] = mote()  # in place of droplet(), which is drawn only for its share of the random numbers
    rows = [np.hstack(cells[k * 4:k * 4 + 4]) for k in range(4)]
    return np.vstack(rows)


def cells_noise(n, points=26):
    p = rng.uniform(0, n, size=(points, 2))
    y, x = np.mgrid[0:n, 0:n]
    first = np.full((n, n), 1e9)
    second = np.full((n, n), 1e9)
    for px, py in p:
        dx = np.abs(x - px)
        dy = np.abs(y - py)
        d = np.hypot(np.minimum(dx, n - dx), np.minimum(dy, n - dy))
        second = np.where(d < first, first, np.minimum(second, d))
        first = np.minimum(first, d)
    e = second - first
    return np.clip(1 - e / np.percentile(e, 92), 0, 1)


def noise():
    n = 256
    return np.dstack([clouds(n, 1), cells_noise(n), clouds(n, 2, 1.7, (0.35, 1.6)), np.ones((n, n))])


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "assets/battle/fx"
    save(out + "/fx_sheet.png", sheet())
    save(out + "/fx_noise.png", noise())
    print("painted", out)
