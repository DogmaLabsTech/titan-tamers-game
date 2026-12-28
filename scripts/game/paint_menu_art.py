"""Paint the menu's scenes and paper: brush strokes laid one over another by script, no picture taken from anywhere.

    python3 scripts/game/paint_menu_art.py <out folder, assets/game/menu/painted> [scene|paper ...]

Needs numpy and ImageMagick (to write .webp). The scenes (SCENES) are 1024x768 with the
ground's edge at HORIZON; their alpha says how much the card's own colour dyes them (scene.gdshader). The
papers are nine-patches (MenuLook.paper): a hand-cut sheet with a darker lower edge and a soft shadow, whose
sides and middle repeat without a seam. The swash is one dry stroke for a section's heading.
"""
import os
import subprocess
import sys
import zlib
from struct import pack

import numpy as np

W, H = 1024, 768
HORIZON = .70
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = XX / W, YY / H


def rgb(text):
    return np.array([int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    return a + (b - a) * (t[..., None] if t.ndim == 2 else t)


def field(rng, h, w, low, high):
    """Soft noise that repeats at its edges, -1 to 1: waves between `low` and `high` turns across it."""
    fy, fx = np.fft.fftfreq(h)[:, None] * h, np.fft.fftfreq(w)[None] * w
    turn = np.hypot(fx * min(h, w) / w, fy * min(h, w) / h)
    keep = np.exp(-((turn - (low + high) / 2) / max(.5, (high - low) / 2)) ** 2)
    made = np.fft.ifft2(np.fft.fft2(rng.standard_normal((h, w))) * keep).real
    return (made / np.abs(made).max()).astype(np.float32)


def strokes(rng, canvas, target, region, long, wide, angle, cover=1.6, loose=.05, wet=.92, bend=.25, wander=.16):
    """Lays brush strokes over `canvas` wherever their middle is in `region`, in the colour `target` has there."""
    ys, xs = np.nonzero(region > .5)
    if not len(ys):
        return
    count = int(len(ys) / (long * wide) * cover * 2.2)
    for k in rng.integers(0, len(ys), count):
        cy, cx = int(ys[k]), int(xs[k])
        turn = (angle(cx / W, cy / H) if callable(angle) else angle) + rng.normal(0, wander)
        l, w = long * rng.uniform(.6, 1.2) / 2, wide * rng.uniform(.6, 1.15) / 2
        r = int(l + w) + 2
        y0, y1, x0, x1 = max(0, cy - r), min(H, cy + r), max(0, cx - r), min(W, cx + r)
        dx, dy = XX[y0:y1, x0:x1] - cx, YY[y0:y1, x0:x1] - cy
        a = dx * np.cos(turn) + dy * np.sin(turn)
        b = -dx * np.sin(turn) + dy * np.cos(turn) + bend * a * a / (2 * l) * rng.choice((-1, 1))
        # Bristles: streaks across the stroke, running dry towards its end.
        hairs = rng.random(9)
        streak = np.interp((b / w + 1) * 4, range(9), hairs)
        end = 1 - np.abs(a) / l
        dry = step(0, .35, end + (streak - .5) * .35)
        mask = step(1.02, .72, np.abs(b) / w) * dry * wet * (.72 + .28 * streak)
        mask *= region[y0:y1, x0:x1]
        colour = target[cy, cx] * (1 + rng.normal(0, loose)) + rng.normal(0, loose * .35, 3)
        canvas[y0:y1, x0:x1] += (np.clip(colour, 0, 1) * (1 + (streak[..., None] - .5) * .07) - canvas[y0:y1, x0:x1]) * mask[..., None]


def cover(rng, canvas, target, region, sizes, angle, **how):
    """Broad strokes first, finer ones over them."""
    canvas += (target - canvas) * region[..., None]
    for long, wide, much in sizes:
        strokes(rng, canvas, target, region, long, wide, angle, cover=much, **how)


BROAD = ((150, 40, 1.0), (84, 22, 1.0), (44, 11, .8))


def ridge(rng, base, *waves):
    """A hill's edge: height (share of the picture) for every x, a little uneven as a brush leaves it."""
    x = np.arange(W) / W
    line = base + sum(tall * np.sin(x * turns * 2 * np.pi + off) for tall, turns, off in waves)
    return (line + np.interp(np.arange(W), np.arange(0, W + 8, 8), rng.normal(0, .0016, W // 8 + 1))).astype(np.float32)


def below(line):
    return step(-.0016, .0016, V - line[None])


def cloud(rng, cx, cy, wide, tall):
    """A heap of round tops on a nearly flat foot: how much of it is at each point, and how high in it (0 foot, 1 top)."""
    shape = np.zeros((H, W), np.float32)
    high = np.zeros((H, W), np.float32)
    count = 9
    for k in range(count):
        t = (k + .5) / count * 2 - 1
        r = tall * (.62 - .34 * abs(t) ** 1.5) * rng.uniform(.8, 1.2)
        px, py = cx + t * wide * .5, cy - r * rng.uniform(.5, .95) * (1 - .5 * abs(t))
        d = np.hypot((U - px) * W / H, V - py) / r
        ball = step(1.02, .93, d)
        # Each top is lit from the upper left, by itself.
        light = np.clip(.62 - (V - py) / r * .5 - (U - px) * W / H / r * .32, 0, 1)
        high = np.where(ball > shape * .5, light, high)
        shape = np.maximum(shape, ball)
    foot = cy + .012 * np.sin(U * 40 + cx * 9)
    return shape * step(.012, -.006, V - foot), high


def lay_clouds(rng, canvas, heaps, lit, shade, sizes=((52, 17, 1.5), (28, 10, 1.5), (14, 6, .8))):
    for cx, cy, wide, tall in heaps:
        shape, high = cloud(rng, cx, cy, wide, tall)
        target = mix(shade, lit, step(.18, .78, high))
        cover(rng, canvas, target, shape, sizes, lambda x, y, m=cx: (x - m) * 2.4, loose=.018, bend=.6)


def meadow(rng):
    warm = np.exp(-(((U - .3) / .5) ** 2 + ((V - .60) / .3) ** 2))
    sky = mix(mix(rgb("5fb2e8"), rgb("bfe3f2"), step(.0, .62, V)), rgb("fff1cc"), np.clip(warm * .85 + step(.45, .74, V) * .45, 0, 1))
    canvas = np.zeros((H, W, 3), np.float32)
    cover(rng, canvas, sky, np.ones((H, W), np.float32), BROAD, lambda x, y: .1 * np.sin(x * 7), loose=.02)
    lay_clouds(rng, canvas, ((.17, .30, .30, .15), (.74, .22, .36, .18), (.50, .47, .20, .075), (.93, .50, .20, .08)),
               rgb("fffaf0"), rgb("c5d8ea"))
    dye = np.zeros((H, W), np.float32)
    # Far blue hills, a wooded one, a sunny one, then the near grass.
    for base, waves, top, low, trees in (
            (.60, ((.022, 1.3, .5), (.010, 3.1, 1.0)), "a9cfd6", "b9dccb", 0),
            (.645, ((.020, 1.1, 2.6), (.008, 2.7, .3)), "8cc487", "6fb06c", 1),
            (.70, ((.018, .9, 4.2), (.006, 2.2, 2.0)), "a4d65c", "5fae3f", 0)):
        line = ridge(rng, base, *waves)
        if trees:
            x = np.arange(W) / W
            for k in range(46):
                at = rng.random()
                r = rng.uniform(.012, .030)
                if np.sin(at * 9 + 1) > -.25:
                    dome = 1 - ((x - at) / (r * H / W * 1.15)) ** 2
                    line = np.minimum(line, np.where(dome > 0, base + .012 - r * 1.35 * np.sqrt(np.maximum(dome, 0)), 9))
        region = below(line)
        depth = np.clip((V - line[None]) / .16, 0, 1)
        target = mix(rgb(top), rgb(low), depth ** .7)
        side = .05 * np.sin(U * 5.2 + base * 30)
        target = np.clip(target * (1 + side[..., None]), 0, 1)
        if trees:
            crowns = step(.03, .0, V - line[None])
            target = mix(rgb("4f9a5c"), rgb("86c46a"), crowns)
        cover(rng, canvas, target, region, ((90, 24, 1.0), (44, 12, 1.0), (22, 6, 1.0)),
              lambda x, y: .22 * np.sin(x * 6 + 1), loose=.03)
        dye = np.maximum(dye, region * .12)
        # A warm light along the top of it.
        crest = region * step(.022, .0, V - line[None] - .002)
        cover_line = mix(rgb(top), rgb("fff0a6"), .55) * np.ones((H, W, 1), np.float32)
        strokes(rng, canvas, cover_line.astype(np.float32), crest, 34, 6, .05, cover=.55, wet=.6)
    # Blades of grass, longer and darker the nearer they are.
    for row in range(4):
        near = row / 3
        edge = .735 + near * .05 + .016 * np.sin(U * 7 + near * 2.4) + .007 * np.sin(U * 23 + near * 5)
        area = step(.0, .03, V - edge)
        shade = mix(rgb("8fcb4a"), rgb("3f8f35"), near)
        target = np.clip(shade * (1 + .16 * np.sin(U * 31 + V * 50)[..., None]), 0, 1).astype(np.float32)
        strokes(rng, canvas, target, area, 24 + 14 * near, 4.5 + 2 * near, lambda x, y: -np.pi / 2 + .35 * np.sin(x * 23 + y * 40), cover=.5, loose=.07, wet=.75)
    # Clumps of buttercups and pink daisies on the near slopes. The middle
    # stays free for the portrait and its contact shadow.
    for cx, cy in ((.125, .854), (.27, .92), (.75, .815), (.9, .905)):
        for k in range(8):
            px, py = cx + rng.normal(0, .043), cy + rng.normal(0, .023)
            dx, dy = (U - px) * W / H, (V - py) * 1.24
            r = rng.uniform(.009, .021)
            petal = .8 + .2 * np.sin(5 * np.arctan2(dy, dx) + k)
            d = np.hypot(dx, dy) / r
            flower = mix(rgb(("fff8da", "ff9c90", "ffdc51")[k % 3]), rgb("ec922a"), step(.38, .23, d))
            canvas = mix(canvas, flower, step(petal + .12, petal - .12, d))
    return canvas, dye


def clearing(rng):
    """A sandy clearing on a hill top, a wide sky behind it: where titans are met and caught."""
    base = mix(rgb("a9b9d0"), rgb("f6f1e4"), np.clip(step(0, .70, V) * .85 + .35 * np.exp(-(((U - .32) / .4) ** 2 + ((V - .5) / .22) ** 2)), 0, 1))
    canvas = np.zeros((H, W, 3), np.float32)
    cover(rng, canvas, base, np.ones((H, W), np.float32), ((170, 60, 1.2), (110, 40, 1.0)), lambda x, y: (-.35 + .3 * np.sin(x * 5 + y * 4)) * np.clip(1 - y / .42, 0, 1), loose=.004, bend=.12)
    dye = np.ones((H, W), np.float32)
    lay_clouds(rng, canvas, ((.16, .30, .30, .14), (.79, .22, .34, .16), (.50, .50, .20, .065), (.95, .53, .18, .06)), rgb("ffffff"), rgb("bccadf"))
    # Far hills in haze, then a row of low bushes at the edge of the clearing.
    far = ridge(rng, .635, (.020, 1.2, .9), (.009, 3.3, 2.0))
    cover(rng, canvas, mix(rgb("b9cbdc"), rgb("cfdde2"), step(.62, .70, V)), below(far), ((80, 20, 1.0), (40, 10, 1.0)), .05, loose=.02)
    dye = np.where(below(far) > .5, .55, dye).astype(np.float32)
    x = np.arange(W) / W
    line = np.full(W, HORIZON + .004, np.float32)
    for k in range(34):
        at, r = (k + rng.random()) / 34, rng.uniform(.016, .040)
        dome = 1 - ((x - at) / (r * H / W * 1.35)) ** 2
        line = np.minimum(line, np.where(dome > 0, HORIZON + .012 - r * 1.25 * np.sqrt(np.maximum(dome, 0)), 9))
    bush = below(line.astype(np.float32))
    crowns = step(.034, .0, V - line[None])
    cover(rng, canvas, mix(rgb("4c9457"), rgb("93cb62"), crowns), bush, ((30, 11, 1.4), (15, 7, 1.4)), lambda x, y: .9 * np.sin(x * 50), loose=.04)
    dye = dye + (.10 - dye) * bush
    # Raked sand, warm where the sun falls, darker towards us; a few pebbles, grass at its sides.
    edge = HORIZON + .010 + .006 * np.sin(U * 13 + 1) + .003 * np.sin(U * 41)
    sand = step(-.004, .004, V - edge)
    deep = np.clip((V - HORIZON) / (1 - HORIZON), 0, 1)
    ground = mix(rgb("f6d590"), rgb("b77c4f"), deep ** 1.3)
    ground = mix(ground, rgb("fff0c4"), .55 * np.exp(-(((U - .48) / .28) ** 2 + ((V - .83) / .06) ** 2)))
    ground = ground * (1 + .035 * np.sin(np.maximum(V - HORIZON, 0) ** .7 * 150 + 1.2 * np.sin(U * 9)))[..., None]
    cover(rng, canvas, np.clip(ground, 0, 1).astype(np.float32), sand, ((120, 14, 1.2), (60, 8, 1.2), (28, 5, .7)), lambda x, y: .05 * np.sin(x * 11 + y * 9), loose=.018, bend=.08)
    dye = dye + (.10 - dye) * sand
    for _ in range(20):
        px, py = rng.random(), HORIZON + .05 + .24 * rng.random() ** .8
        r = (.005 + .013 * (py - HORIZON) / .3) * rng.uniform(.7, 1.4)
        # A flat-sided stone: a many-cornered outline, a lit top, a darker front, its shade to the right.
        dx, dy = (U - px) * W / H / 1.45, V - py
        a = np.arctan2(dy, dx)
        corners = rng.integers(5, 8)
        out = r * (1 + .10 * np.cos(corners * a + rng.random() * 6) + .06 * np.cos(3 * a + rng.random() * 6))
        d = np.hypot(dx, dy) / out
        shade = np.hypot(dx - r * .35, (dy - r * .62) * 1.9) / r
        canvas *= (1 - .38 * step(1.25, .85, shade))[..., None]
        top = step(.06, -.06, dy / r + .10 + .25 * dx / r)
        stone = mix(rgb("8f8378"), rgb("b7aa9b"), np.clip(.6 - dx / r * .5, 0, 1))
        stone = mix(stone, mix(rgb("d9cfc0"), rgb("fff8ea"), np.clip(.4 - dx / r * .6, 0, 1)), top)
        canvas += (stone - canvas) * step(1.04, .96, d)[..., None]
    side = np.abs(U - .5) * 2 + .10 * np.sin(V * 60 + U * 20)
    tufts = step(.63, .94, side + (V - HORIZON) * .55) * step(HORIZON + .02, HORIZON + .05, V)
    blades = mix(rgb("9ad056"), rgb("4a9a3c"), deep) * (1 + .15 * np.sin(U * 90)[..., None])
    strokes(rng, canvas, np.clip(blades, 0, 1).astype(np.float32), tufts, 34, 6, lambda x, y: -np.pi / 2 + .4 * np.sin(x * 31 + y * 40), cover=1.1, loose=.07, wet=.85)
    return canvas, dye


def stage(rng):
    """A gym's stage: a heavy curtain in full folds, a gathered valance with a gold fringe over it, warm boards."""
    canvas = np.zeros((H, W, 3), np.float32)
    whole = np.ones((H, W), np.float32)
    # Each fold: a lit side towards the left, a round front, a deep valley. They widen a little towards the floor.
    along = (U - .5) * (1 - .05 * V) + .004 * np.sin(V * 7 + U * 20)
    turn = along * 15 + .16 * np.sin(along * 31) + .10 * np.sin(along * 13 + 2)
    f = turn - np.floor(turn)
    front = np.sin(np.pi * np.clip(f, 0, 1)) ** .75
    light = .20 + .50 * front * (1.12 - .55 * f) + .10 * np.exp(-((f - .30) / .07) ** 2)
    light *= .82 + .18 * step(.0, .45, V)
    light *= 1 - .16 * step(HORIZON - .16, HORIZON, V)  # Where it meets the floor.
    cloth = np.repeat(np.clip(light, 0, .84)[..., None], 3, 2).astype(np.float32)
    cover(rng, canvas, cloth, whole, ((190, 12, 1.5), (120, 7, 1.8)), np.pi / 2, loose=.012, bend=.01, wander=.008)
    dye = np.ones((H, W), np.float32)
    # The valance: five swags, their folds hanging in curves, a gold fringe along them.
    x = np.arange(W) / W
    part = (x * 5) % 1
    sag = np.sin(np.pi * part) ** .8
    low = .205 + .085 * sag
    rise = np.clip(V / np.maximum(low[None], .01), 0, 1.2)
    drape = np.sin((rise * 4.6 - .35 * np.abs(part[None] - .5)) * 2 * np.pi) * .5 + .5
    swag = step(1.004, .996, rise)
    under = step(1.30, 1.0, rise) * (1 - swag)
    canvas *= (1 - .45 * under)[..., None]
    hung = np.clip((.34 + .34 * drape * (1.1 - .5 * np.abs(part[None] - .42))) * (.8 + .2 * sag[None]) * (1 - .45 * np.exp(-((part[None] - .5) ** 2 - .25) ** 2 / .0012)), 0, .86)
    cover(rng, canvas, np.repeat(hung[..., None], 3, 2).astype(np.float32), swag, ((60, 9, 1.6), (34, 6, 1.4)),
          lambda px, py: np.arctan(.55 * np.cos(np.pi * ((px * 5) % 1))) * np.clip(py / .2, 0, 1), loose=.014, bend=.05)
    fringe = step(.994, 1.0, rise) * step(1.115, 1.10, rise)
    threads = .80 + .20 * np.sin(U * W * .9)
    gold = mix(rgb("a8641c"), rgb("ffdc7c"), np.clip(1.25 - 2.2 * np.abs((rise - 1.0) / .11 - .25), 0, 1)) * threads[..., None]
    canvas += (np.clip(gold, 0, 1) - canvas) * fringe[..., None]
    dye *= 1 - fringe
    # Knotted gold tassels where the swags meet.
    for at in (.2, .4, .6, .8):
        tassel = step(.001, -.001, np.abs(U - at) - .009 - .085 * (V - .25))
        tassel *= step(.24, .25, V) * step(.345, .337, V)
        clasp = disc(at, .238, 16)
        trim = mix(rgb("bc6620"), rgb("ffeba2"), step(.013, .002, np.abs(U - at + .005)))
        mask = np.maximum(clasp, tassel)
        canvas = mix(canvas, trim, mask)
        dye *= 1 - mask
    light = step(.31, .10, np.abs(U - .5) - V * .18) * step(.31, .67, V)
    canvas = mix(canvas, rgb("ffcd80"), .28 * light)
    dye *= 1 - .35 * light
    # The floor: broad boards running away, warm where the light falls.
    floor = below(np.full(W, HORIZON, np.float32))
    away = (U - .5) / (.25 + (V - HORIZON) * 1.6)
    boards = np.floor(away * 7)
    wood = mix(rgb("a8703c"), rgb("d9a25e"), .5 + .5 * np.sin(boards * 2.4)) * (1 - .35 * step(.94, 1.0, np.abs(away * 7 - boards - .5) * 2))[..., None]
    wood = mix(wood, rgb("ffe3a8"), .55 * np.exp(-(((U - .5) / .3) ** 2 + ((V - .84) / .1) ** 2)))
    cover(rng, canvas, wood.astype(np.float32), floor, ((70, 12, 1.2), (36, 6, 1.0)), lambda x, y: np.arctan2(1.0, (x - .5) * 3.2), loose=.03, bend=.03)
    dye *= 1 - floor * .85
    return canvas, dye


def box(x0, y0, x1, y1, corner=6.0, turn=0.0):
    """How much of a round-cornered board (shares of the picture; `turn` in radians) is at each point."""
    cx, cy, w, h = (x0 + x1) / 2 * W, (y0 + y1) / 2 * H, (x1 - x0) * W / 2, (y1 - y0) * H / 2
    dx, dy = XX - cx, YY - cy
    a, b = dx * np.cos(turn) + dy * np.sin(turn), -dx * np.sin(turn) + dy * np.cos(turn)
    qx, qy = np.abs(a) - w + corner, np.abs(b) - h + corner
    return step(1.2, -1.2, np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - corner)


def disc(x, y, r, squash=1.0):
    """The same for a round thing: r in pixels."""
    return step(1.2, -1.2, np.hypot(XX - x * W, (YY - y * H) / squash) - r)


class Room:
    """A wall in the card's own colour over a wooden table, and the things on it."""

    def __init__(self, rng):
        self.rng = rng
        wall = .70 + .22 * np.exp(-(((U - .43) / .41) ** 2 + ((V - .5) / .3) ** 2)) - .16 * step(.60, .70, V)
        # Paper stripes fade in the patch of window light.
        wall += .042 * np.cos(U * np.pi * 24) * step(.06, .4, np.abs(U - .46))
        self.canvas = np.zeros((H, W, 3), np.float32)
        cover(rng, self.canvas, np.repeat(wall[..., None], 3, 2).astype(np.float32), np.ones((H, W), np.float32),
              ((130, 44, 1.2), (70, 24, 1.0)), lambda x, y: .5 * np.sin(x * 9 + y * 6), loose=.008, bend=.3)
        self.dye = np.ones((H, W), np.float32)

    def put(self, region, colour, dye=0.0, top=None, angle=.0, sizes=((42, 13, 1.2), (20, 7, 1.2)), shade=.30):
        """Paints one thing: lit from the upper left, with a soft shade on what is behind it."""
        if shade:
            behind = np.roll(np.roll(region, 9, 0), 8, 1)
            for _ in range(3):
                behind = (np.roll(behind, 3, 0) + np.roll(behind, -3, 0) + np.roll(behind, 3, 1) + np.roll(behind, -3, 1)) / 4
            self.canvas *= (1 - shade * behind)[..., None]
        flat = colour if isinstance(colour, np.ndarray) and colour.ndim == 3 else np.ones((H, W, 3), np.float32) * rgb(colour)
        if top is not None:
            ys = np.nonzero(region.max(1) > .5)[0]
            flat = mix(rgb(top) * np.ones((H, W, 3), np.float32), flat, step(ys[0] / H, ys[-1] / H, V))
        cover(self.rng, self.canvas, flat.astype(np.float32), region, sizes, angle, loose=.018, bend=.05)
        # A light upper left edge, a deeper lower right one.
        lit = np.clip(region - np.roll(np.roll(region, 3, 0), 3, 1), 0, 1) * region
        dim = np.clip(region - np.roll(np.roll(region, -3, 0), -3, 1), 0, 1) * region
        self.canvas += (1 - self.canvas) * (.45 * lit)[..., None]
        self.canvas *= (1 - .32 * dim)[..., None]
        self.dye = self.dye + (dye - self.dye) * region

    def table(self):
        table = below(np.full(W, HORIZON, np.float32))
        grain = np.sin(V * 120 + 2.2 * np.sin(U * 5) + 1.1 * np.sin(U * 13)) * .5 + .5
        wood = mix(rgb("9e5534"), rgb("e1944d"), grain * .76)
        for seam in (.783, .907):
            wood = mix(wood, rgb("663521"), .68 * step(.007, .002, np.abs(V - seam)))
            wood = mix(wood, rgb("ffd595"), .64 * step(.006, .002, np.abs(V - seam - .008)))
        wood = mix(wood, rgb("ffe0a8"), .6 * np.exp(-(((U - .46) / .30) ** 2 + ((V - .79) / .06) ** 2)))
        wood = mix(wood, rgb("8a5228"), step(.90, 1.0, V) * .45)
        self.canvas *= (1 - .30 * step(HORIZON - .05, HORIZON, V) * (1 - table))[..., None]
        cover(self.rng, self.canvas, wood.astype(np.float32), table, ((150, 16, 1.2), (80, 9, 1.0)), .01, loose=.016, bend=.03)
        edge = table * step(.016, .004, V - HORIZON)
        strokes(self.rng, self.canvas, np.ones((H, W, 3), np.float32) * rgb("f6d29a"), edge, 60, 7, .0, cover=1.4, bend=.02, wander=.02)
        self.dye *= 1 - table * .92

    def plant(self, x, y, size=1.0):
        for k in range(9):
            a = -np.pi / 2 + (k - 4) * .30
            far = (30 + 7 * (k % 3)) * size
            tip = (x + np.cos(a) * far / W, y - .050 * size + np.sin(a) * far / H)
            leaf = box(tip[0] - far / W, tip[1] - 8 * size / H, tip[0] + far / W, tip[1] + 8 * size / H, 8 * size, a)
            self.put(leaf, "4f9f45" if k % 2 else "77c053", shade=.12, angle=a, sizes=((18, 6, 1.4),))
        self.put(box(x - 26 * size / W, y - .055 * size, x + 26 * size / W, y, 8), "c9683f", top="ec9360")


def study(rng):
    """Where maps are read: a window on the hills, and a globe."""
    room = Room(rng)
    room.put(box(.035, .33, .275, .632, 10), "ead2a4", top="fff3d6")
    view = mix(rgb("7cc4ef"), rgb("e4f5f3"), step(.35, .56, V))
    for base, tint in ((.545, "9ccfb4"), (.575, "8ecb5c")):
        view = mix(view, rgb(tint), below(ridge(rng, base, (.020, 2.6, base * 40), (.006, 7, 1))))
    room.put(box(.053, .355, .257, .607, 5), view.astype(np.float32), shade=0, sizes=((30, 10, 1.2), (14, 5, .8)))
    for bar in (box(.149, .350, .161, .612, 1), box(.050, .472, .260, .486, 1)):
        room.put(bar, "f3dfb6", shade=.12)
    room.put(box(.022, .622, .288, .652, 6), "d9bb85", top="fff0cd")
    room.table()
    room.put(disc(.845, .742, 46, .26), "8d5a30", top="bb8048", shade=.2)
    room.put(box(.836, .66, .854, .735, 3), "b67c3d", shade=0)
    ring = disc(.845, .545, 84) - disc(.845, .545, 73)
    room.put(np.clip(ring * step(.0, .02, U - .845 + (V - .545) * .5), 0, 1), "e3b04a", shade=.1, sizes=((16, 6, 1.4),))
    light = np.clip(.62 - (U - .845) * W / 70 * .30 - (V - .545) * H / 70 * .38, 0, 1)
    ball = mix(rgb("2c78b5"), rgb("8ad3f3"), light)
    land = step(.02, .10, field(np.random.default_rng(9), H, W, 6, 13))
    ball = mix(ball, mix(rgb("4c9440"), rgb("b6de76"), light), land)
    room.put(disc(.845, .545, 68), ball.astype(np.float32), shade=.25, angle=.5, sizes=((20, 8, 1.4), (12, 5, 1.0)))
    return room.canvas, room.dye


BOOKS = ("c65a4c", "e2a441", "4f9486", "5f7cc0", "9164a8", "e8d7ae", "7cab54", "d47f9d")


def library(rng):
    """Where a titan is looked up: shelves full of books."""
    room = Room(rng)
    room.canvas *= .72
    for foot, low, high in ((.505, .115, .160), (.690, .105, .145)):
        x = .004
        while x < .99:
            wide, tall = rng.uniform(.019, .036), rng.uniform(low, high)
            if rng.random() < .10:
                x += wide * .8
                continue
            lean = rng.choice((0, 0, 0, 0, .10))
            colour = BOOKS[rng.integers(len(BOOKS))]
            book = box(x, foot - tall, x + wide, foot, 4, lean)
            room.put(book, colour, .20, angle=np.pi / 2, sizes=((30, 8, 1.3),), shade=.16)
            for band in (.18, .80):
                stripe = book * box(x, foot - tall * (1 - band), x + wide, foot - tall * (1 - band) + .009, 1)
                room.canvas += (rgb("fbe6ae") - room.canvas) * (stripe * .7)[..., None]
            x += wide + .0015 + (.010 if lean else 0)
        room.put(box(-.02, foot, 1.02, foot + .022, 2), "a86a38", .15, top="dda566", shade=.45)
    room.table()
    return room.canvas, room.dye


def hobby(rng):
    """Where cards are kept: a string of little flags, two pictures on the wall, a pot of pencils."""
    room = Room(rng)
    x = np.arange(W) / W
    line = .405 + .030 * np.abs(np.sin(x * np.pi * 3)) ** 1.4
    string = step(2.4, 1.0, np.abs(YY - line[None] * H))
    room.canvas += (rgb("fff3d8") - room.canvas) * string[..., None]
    for k in range(17):
        at = (k + .5) / 17
        top = line[int(at * W)]
        flag = step(1, -1, np.abs(XX - at * W) - 19 * (1 - (V - top) / .060)) * step(top - .001, top + .001, V)
        room.put(flag.astype(np.float32), ("ffd257", "fff6e2", "7ed0e8", "a6dc6a")[k % 4], shade=.14, sizes=((16, 7, 1.4),))
    for px, py, lean, sky in ((.090, .575, -.09, "8fd1f1"), (.225, .565, .07, "ffd98a")):
        room.put(box(px - .055, py - .072, px + .055, py + .072, 4, lean), "fffaf0", shade=.3)
        scene = mix(rgb(sky) * np.ones((H, W, 3), np.float32), rgb("7dbd55"), step(py + .012, py + .018, V + .012 * np.sin(U * 60)))
        room.put(box(px - .043, py - .055, px + .043, py + .040, 2, lean), scene.astype(np.float32), shade=0, sizes=((16, 6, 1.4),))
        room.put(disc(px, py - .066, 7), "e4574c", shade=.3, sizes=((8, 4, 1.5),))
    room.table()
    for k, (colour, lean) in enumerate((("f2b93b", -.20), ("e4574c", -.07), ("58a6dc", .06), ("73bb50", .20))):
        px = .815 + k * .020
        room.put(box(px - .007 + lean * .10, .485, px + .007 + lean * .10, .68, 3, lean), colour, shade=.14, angle=np.pi / 2, sizes=((26, 6, 1.4),))
        room.put(disc(px + lean * .20, .487 + abs(lean) * .02, 7), "fbe3bd", shade=0, sizes=((7, 4, 1.4),))
    room.put(box(.800, .610, .892, .745, 9), "4f8fb0", top="8fd0e2")
    room.put(box(.800, .650, .892, .668, 1), "fff3d8", shade=0)
    return room.canvas, room.dye


def workshop(rng):
    """Where things are set right: a board of tools, a clock, a plant."""
    room = Room(rng)
    room.put(box(.030, .350, .300, .650, 10), "c08d52", top="e3b679")
    holes = step(4.4, 3.0, np.hypot((XX + 14) % 34 - 17, (YY + 6) % 34 - 17)) * box(.045, .372, .285, .630, 4)
    room.canvas *= (1 - .42 * holes)[..., None]
    # A spanner, a hammer, a brush.
    room.put(box(.078, .455, .098, .612, 6), "9fb0c6", top="dbe6f2", shade=.35)
    jaws = np.clip(disc(.088, .432, 25) - disc(.088, .405, 12) - box(.079, .36, .097, .415, 1), 0, 1)
    room.put(jaws, "a9bace", top="e6eff8", shade=.35, sizes=((14, 6, 1.4),))
    room.put(box(.156, .425, .174, .618, 6), "a4622f", top="d18d4d", shade=.35, angle=np.pi / 2)
    room.put(box(.128, .392, .204, .442, 7), "6c7d99", top="b9c8dc", shade=.35)
    room.put(box(.232, .390, .250, .520, 6), "d2503f", top="f58a70", shade=.35, angle=np.pi / 2)
    room.put(box(.222, .512, .260, .612, 7), "ecd9ae", top="fff4d8", shade=.35, angle=np.pi / 2)
    room.put(disc(.790, .470, 68), "d8a146", top="ffdf8f", shade=.35)
    room.put(disc(.790, .470, 55), "fff8e6", shade=0)
    for k in range(12):
        a = k * np.pi / 6
        room.canvas += (rgb("3d4566") - room.canvas) * disc(.790 + 44 * np.cos(a) / W, .470 + 44 * np.sin(a) / H, 5 if k % 3 == 0 else 3)[..., None]
    for a, long, thick in ((-2.2, 27, 3.4), (-.75, 38, 2.6)):
        hand = box(.790 + (np.cos(a) * long / 2 - long / 2) / W, .470 + np.sin(a) * long / 2 / H - thick / H,
                   .790 + (np.cos(a) * long / 2 + long / 2) / W, .470 + np.sin(a) * long / 2 / H + thick / H, 2, a)
        room.canvas += (rgb("3d4566") - room.canvas) * hand[..., None]
    room.table()
    room.plant(.930, .745, 1.15)
    return room.canvas, room.dye


SCENES = {"meadow": (meadow, 11), "sky": (clearing, 23), "stage": (stage, 5), "study": (study, 31), "library": (library, 32),
          "hobby": (hobby, 33), "workshop": (workshop, 34)}


# ---- paper --------------------------------------------------------------------------------------
# name -> (the sheet, its lower edge, the colour painted round its edge or none)
PAPERS = {
    "paper": ("fdf4dd", "d1b27d", ""), "bright": ("fffbed", "d1b27d", ""), "picked": ("ffd966", "dba32c", ""),
    "sun": ("ffcc38", "cc851a", ""), "sun_bright": ("ffde61", "cc851a", ""), "off": ("c4c6cd", "8a8fa1", ""),
    "chosen": ("fffbed", "e0a526", "ffcc38"),
}
CORNER = 24
MARGIN, SIDE, MID_W, MID_H, OVER = 16, 32, 176, 112, 3


def sheet(rng, fill, lip, painted_edge, pressed):
    """One nine-patch: MARGIN of shadow, SIDE of corner, and a middle that repeats."""
    k, corner = OVER, CORNER
    w, h = (2 * (MARGIN + SIDE) + MID_W) * k, (2 * (MARGIN + SIDE) + MID_H) * k
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) / k
    cut = field(rng, h, w, 6, 26) * .9 + field(rng, h, w, 40, 90) * .5
    # The cut must meet itself where the middle repeats.
    mw, mh, off = MID_W * k, MID_H * k, (MARGIN + SIDE) * k
    tile = field(rng, mh, mw, 5, 16) * .9 + field(rng, mh, mw, 24, 50) * .45
    along = np.tile(tile, (4, 4))[(-off) % mh:, (-off) % mw:][:h, :w]
    blend_x = step(0, 14, np.minimum(xx - MARGIN - SIDE + 14, 14)) * step(0, 14, np.minimum(MARGIN + SIDE + MID_W + 14 - xx, 14))
    blend_y = step(0, 14, np.minimum(yy - MARGIN - SIDE + 14, 14)) * step(0, 14, np.minimum(MARGIN + SIDE + MID_H + 14 - yy, 14))
    rough = cut + (along - cut) * np.maximum(blend_x, blend_y)

    def inside(x0, y0, x1, y1, r):
        qx, qy = np.abs(xx - (x0 + x1) / 2) - (x1 - x0) / 2, np.abs(yy - (y0 + y1) / 2) - (y1 - y0) / 2
        round_part = np.hypot(np.maximum(qx + r, 0), np.maximum(qy + r, 0)) - r
        return np.where((qx > -r) & (qy > -r), round_part, np.maximum(qx, qy))

    x0, y0, x1, y1 = MARGIN, MARGIN, MARGIN + 2 * SIDE + MID_W, MARGIN + 2 * SIDE + MID_H
    deep = 2 if pressed else 8
    down = 5 if pressed else 0
    face = inside(x0, y0 + down, x1, y1 - deep, corner) + rough * 1.15
    under = inside(x0 + .5, y0 + down + 6, x1 - .5, y1, corner) + np.roll(rough, 37, 1) * .9
    long = np.fft.fft2(np.random.default_rng(3).standard_normal((mh, mw)))
    fy, fx = np.fft.fftfreq(mh)[:, None] * mh, np.fft.fftfreq(mw)[None] * mw
    long = np.fft.ifft2(long * np.exp(-((np.abs(fx) - 3) / 3) ** 2 - ((np.abs(fy) - 16) / 12) ** 2)).real
    grain = np.tile((long / np.abs(long).max()).astype(np.float32), (4, 4))[(-off) % mh:, (-off) % mw:][:h, :w]
    fibre = np.tile(field(np.random.default_rng(4), mh, mw, 34, 80), (4, 4))[(-off) % mh:, (-off) % mw:][:h, :w]
    sheet_c = rgb(fill) * (1 + .055 * grain + .030 * fibre)[..., None]
    # The cut edge catches the light above and is a little darker below.
    lit = step(-3.4, -.4, face)
    upper = np.clip(1 - (yy - y0) / 26, 0, 1)
    sheet_c = mix(sheet_c, np.minimum(rgb(fill) * 1.10 + .03, 1), lit * upper * .8)
    sheet_c = mix(sheet_c, rgb(lip), lit * (1 - upper) * .22)
    if painted_edge:
        sheet_c = mix(sheet_c, rgb(painted_edge) * (1 + .05 * grain)[..., None], step(-6.2, -5.0, face + 1.2 * grain))
    lip_c = rgb(lip) * (1 + .09 * fibre + .05 * grain)[..., None]
    # Narrow crease just inside the hand-cut edge of the heavy paper.
    crease = step(1.6, .5, np.abs(face + 8.5 + grain * .7))
    sheet_c = mix(sheet_c, rgb(lip), .40 * crease)
    soft = 2.0 if pressed else 7.5
    shade = 1 / (1 + np.exp(np.clip((inside(x0 + 2, y0 + 6, x1 - 2, y1 + (2 if pressed else 5), corner)) / (soft * .42), -30, 30)))
    alpha = shade * (.26 if pressed else .40)
    colour = np.ones((h, w, 3), np.float32) * rgb("050d21")
    for c, d in ((lip_c, under), (sheet_c, face)):
        a = step(.45, -.45, d)
        total = a + alpha * (1 - a)
        colour = (c * a[..., None] + colour * (alpha * (1 - a))[..., None]) / np.maximum(total, 1e-5)[..., None]
        alpha = total
    out = np.dstack([colour * alpha[..., None], alpha]).reshape(h // k, k, w // k, k, 4).mean((1, 3))
    out[..., :3] /= np.maximum(out[..., 3:], 1e-5)
    return out


def swash(rng):
    """A dry stroke from left to right, white: its alpha is the paint."""
    h, w = 72, 640
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x = xx / w
    middle = h / 2 + 3 * np.sin(x * 4 + .4) - 2
    wide = 27 * step(-.02, .05, x) * (1 - .20 * x)
    hairs = np.interp(((yy - middle) / 27 + 1) * 16, np.arange(33), rng.random(33))
    fine = field(rng, h, w, 6, 24)
    streaks = np.repeat(field(rng, h, 16, 2, 30)[:, :1], w, 1)
    edge = step(1.02, .84, np.abs(yy - middle) / np.maximum(wide, .1) + fine * .10)
    runs = step(0, .22, (1.03 - x) - (.62 * hairs + .22 * (streaks * .5 + .5) + .10 * fine) * step(.30, 1.0, x))
    alpha = edge * runs * (.86 + .14 * hairs) * step(0, .02, x)
    return np.dstack([np.ones((h, w, 3), np.float32) * (.93 + .07 * hairs)[..., None], alpha])


def write_png(path, picture):
    data = (np.clip(picture, 0, 1) * 255 + .5).astype(np.uint8)
    h, w, n = data.shape
    raw = np.hstack([np.zeros((h, 1), np.uint8), data.reshape(h, w * n)]).tobytes()

    def chunk(kind, body):
        return pack(">I", len(body)) + kind + body + pack(">I", zlib.crc32(kind + body))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", pack(">IIBBBBB", w, h, 8, 6 if n == 4 else 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    out, wanted = sys.argv[1], sys.argv[2:] or [*SCENES, "paper"]
    os.makedirs(out, exist_ok=True)
    for name in wanted:
        if name in SCENES:
            build, seed = SCENES[name]
            colour, dye = build(np.random.default_rng(seed))
            path = os.path.join(out, f"scene_{name}")
            # Never quite see-through, so no packer throws the colour under it away.
            write_png(path + ".png", np.dstack([colour, .02 + .98 * dye]))
            subprocess.run(["magick", path + ".png", "-define", "webp:exact=true", "-quality", "92", path + ".webp"], check=True)
            os.remove(path + ".png")
        else:
            for paper, (fill, lip, painted_edge) in PAPERS.items():
                for pressed in (False, True):
                    write_png(os.path.join(out, paper + ("_down" if pressed else "") + ".png"),
                              sheet(np.random.default_rng(7), fill, lip, painted_edge, pressed))
            write_png(os.path.join(out, "swash.png"), swash(np.random.default_rng(12)))
        print("painted", name)


if __name__ == "__main__":
    main()
