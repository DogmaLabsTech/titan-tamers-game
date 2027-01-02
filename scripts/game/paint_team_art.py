"""Paints the Team page's places, one per titan type: brush strokes laid one over another by script, no picture taken
from anywhere.

    python3 scripts/game/paint_team_art.py assets/game/team [fire|water|nature|storm|cosmic ...]

Needs numpy and ImageMagick (to write .webp). Each place is two pictures, both W x H with the ground's edge at
HORIZON: place_<type>.webp, all of it, and front_<type>.webp, see-through, what grows or lies before the titan's
feet (TeamStage slides the two a little, one more than the other). About half a minute each.
"""
import os
import subprocess
import sys

import numpy as np

W, H = 1200, 800
HORIZON = .66
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = XX / W, YY / H
WIDE = W / H


def rgb(text):
    return np.array([int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    return a + (b - a) * (t[..., None] if t.ndim == 2 else t)


def flat(text):
    return np.ones((H, W, 3), np.float32) * rgb(text)


def ramp(*stops):
    """Colours down the picture: (height, colour), ..."""
    at = [s[0] for s in stops]
    cs = np.array([rgb(s[1]) for s in stops])
    return np.dstack([np.interp(V, at, cs[:, i]) for i in range(3)]).astype(np.float32)


class Paint:
    """A canvas and, for the see-through pictures, how much paint is on it."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.rgb = np.zeros((H, W, 3), np.float32)
        self.on = np.zeros((H, W), np.float32)

    def strokes(self, target, region, long, wide, angle, much=1.0, loose=.03, wet=.9, bend=.2, wander=.14, grow=False):
        """Brush strokes in the colour `target` has at each one's middle, wherever `region` is. grow: a stroke starts
        at its point and runs to a tip (a blade of grass)."""
        rng = self.rng
        ys, xs = np.nonzero(region > .5)
        if not len(ys):
            return
        count = max(1, int(len(ys) / (long * wide) * 2.4 * much))
        pick = rng.integers(0, len(ys), count)
        if grow:
            pick = pick[np.argsort(ys[pick])]  # The far ones first.
        for k in pick:
            cy, cx = int(ys[k]), int(xs[k])
            turn = (angle(cx / W, cy / H) if callable(angle) else angle) + rng.normal(0, wander)
            half, w = long * rng.uniform(.6, 1.2) / 2, wide * rng.uniform(.6, 1.15) / 2
            mx, my = (cx + np.cos(turn) * half, cy + np.sin(turn) * half) if grow else (cx, cy)
            r = int(half + w) + 3
            y0, y1, x0, x1 = max(0, int(my) - r), min(H, int(my) + r), max(0, int(mx) - r), min(W, int(mx) + r)
            if y0 >= y1 or x0 >= x1:
                continue
            dx, dy = XX[y0:y1, x0:x1] - mx, YY[y0:y1, x0:x1] - my
            a = dx * np.cos(turn) + dy * np.sin(turn)
            b = -dx * np.sin(turn) + dy * np.cos(turn) + bend * a * a / (2 * half) * rng.choice((-1, 1))
            t = np.clip(a / half * .5 + .5, 0, 1)
            thick = w * ((1 - t ** 1.6) * .95 + .05) if grow else w
            hairs = rng.random(9)
            streak = np.interp((b / w + 1) * 4, range(9), hairs)
            end = 1 - np.abs(a) / half
            dry = step(0, .10 if grow else .35, end + (0 if grow else (streak - .5) * .35))
            mask = step(1.05, .70, np.abs(b) / np.maximum(thick, .5)) * dry * wet * (.78 + .22 * streak)
            if not grow:
                mask = mask * region[y0:y1, x0:x1]
            colour = target[cy, cx] * (1 + rng.normal(0, loose)) + rng.normal(0, loose * .3, 3)
            colour = np.clip(colour, 0, 1) * (1 + (streak[..., None] - .5) * .08)
            if grow:
                colour = colour * (.66 + .50 * t)[..., None]
            self.rgb[y0:y1, x0:x1] += (np.clip(colour, 0, 1) - self.rgb[y0:y1, x0:x1]) * mask[..., None]
            self.on[y0:y1, x0:x1] += (1 - self.on[y0:y1, x0:x1]) * mask

    def cover(self, target, region, sizes=((150, 40, 1.0), (84, 22, 1.0), (40, 11, .8)), angle=0.0, **how):
        """Broad strokes first, finer ones over them."""
        self.rgb += (target - self.rgb) * region[..., None]
        self.on += (1 - self.on) * region
        for long, wide, much in sizes:
            self.strokes(target, region, long, wide, angle, much, **how)

    def glow(self, x, y, r, colour, much, squash=1.0):
        d = np.hypot((U - x) * WIDE, (V - y) / squash) / r
        self.rgb += (rgb(colour) - self.rgb) * (much * np.exp(-d * d * 2.2))[..., None]


def ridge(rng, base, *waves):
    x = np.arange(W) / W
    line = base + sum(tall * np.sin(x * turns * 2 * np.pi + off) for tall, turns, off in waves)
    return (line + np.interp(np.arange(W), np.arange(0, W + 8, 8), rng.normal(0, .0016, W // 8 + 1))).astype(np.float32)


def below(line):
    return step(-.0016, .0016, V - line[None])


def crowns(rng, line, count, low, high, lift=1.3):
    """Round tree tops along a hill's edge."""
    x = np.arange(W) / W
    out = line.copy()
    for _ in range(count):
        at, r = rng.random(), rng.uniform(low, high)
        dome = 1 - ((x - at) / (r / WIDE * 1.15)) ** 2
        out = np.minimum(out, np.where(dome > 0, np.interp(at, x, line) + .01 - r * lift * np.sqrt(np.maximum(dome, 0)), 9))
    return out.astype(np.float32)


def cloud(p, cx, cy, wide, tall, lit, shade, tops=10, sizes=((60, 20, 1.4), (30, 11, 1.4), (15, 6, .7)), lift=0.0):
    """A heap of round tops on a nearly flat foot. lift: how much of its underside lies in shade (a storm's)."""
    rng = p.rng
    shape, high = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for k in range(tops):
        t = (k + .5) / tops * 2 - 1
        r = tall * (.62 - .34 * abs(t) ** 1.5) * rng.uniform(.8, 1.2)
        px, py = cx + t * wide * .5, cy - r * rng.uniform(.5, .95) * (1 - .5 * abs(t))
        d = np.hypot((U - px) * WIDE, V - py) / r
        ball = step(1.02, .93, d)
        light = np.clip(.62 - (V - py) / r * .5 - (U - px) * WIDE / r * .32, 0, 1)
        high = np.where(ball > shape * .5, light, high)
        shape = np.maximum(shape, ball)
    shape = shape * step(.012, -.006, V - cy - .012 * np.sin(U * 40 + cx * 9))
    if lift:
        high = np.clip(high - lift * step(cy - tall * .75, cy, V) - .10 * np.sin(U * 30 + V * 22), 0, 1)
    p.cover(mix(rgb(shade), rgb(lit), step(.15, .78, high)).astype(np.float32), shape, sizes, lambda x, y: (x - cx) * 2.4, loose=.018, bend=.5)


def ground(p, top, low, sizes=((130, 15, 1.2), (64, 9, 1.1), (30, 5, .7)), edge=None, light="fff0c4", loose=.022):
    """The ground from HORIZON down, a pool of light where the titan stands."""
    edge = HORIZON + .006 * np.sin(U * 13 + 1) + .003 * np.sin(U * 41) if edge is None else edge
    deep = np.clip((V - HORIZON) / (1 - HORIZON), 0, 1)
    c = mix(rgb(top), rgb(low), deep ** 1.2)
    c = mix(c, rgb(light), .42 * np.exp(-(((U - .5) / .25) ** 2 + ((V - .84) / .075) ** 2)))
    p.cover(np.clip(c, 0, 1).astype(np.float32), step(-.004, .004, V - edge), sizes, lambda x, y: .06 * np.sin(x * 11 + y * 9), loose=loose, bend=.08)
    return deep


def blades(p, region, near, far, long, wide, much, lean=0.0, wander=.22):
    target = mix(rgb(far), rgb(near), np.clip((V - HORIZON) / (1 - HORIZON), 0, 1) ** .8)
    target = np.clip(target * (1 + .14 * np.sin(U * 37 + V * 50)[..., None]), 0, 1).astype(np.float32)
    p.strokes(target, region, long, wide, lambda x, y: -np.pi / 2 + lean + .22 * np.sin(x * 21 + y * 30), much, loose=.08, wet=.95, bend=.35, wander=wander, grow=True)


def stone(p, x, y, r, dark, mid, lit, tall=.8, moss=None):
    """A rock standing at (x, y): faceted planes, lit from the upper left, painted over."""
    rng = p.rng
    dx, dy = (U - x) * WIDE / r, (V - y) / (r * tall)
    a = np.arctan2(dy, dx)
    turns = np.sort(rng.uniform(-np.pi, np.pi, 8))
    far = np.interp(a, np.r_[turns, turns[0] + 2 * np.pi], np.r_[(v := rng.uniform(.82, 1.05, 8)), v[0]], period=2 * np.pi)
    d = np.hypot(dx, np.where(dy > 0, dy * 1.7, dy)) / far
    body = step(1.02, .97, d)
    facet = np.floor((a + np.pi + .6 * dx) / (2 * np.pi) * 7)
    light = np.clip(.52 - dy * .55 - dx * .35 + .13 * np.sin(facet * 2.7), 0, 1)
    c = mix(mix(rgb(dark), rgb(mid), step(.05, .5, light)), rgb(lit), step(.55, .95, light))
    if moss:
        c = mix(c, rgb(moss), step(.62, .8, light + .12 * np.sin(U * 90)))
    p.rgb *= (1 - .35 * step(1.35, .9, np.hypot(dx - .15, (V - y - r * tall * .5) / (r * .28))) * (p.on > .5))[..., None]
    size = max(10, r * H * .5)
    p.cover(c.astype(np.float32), body, ((size, size * .32, 1.4), (size * .5, size * .2, 1.2)), lambda px, py: -.7 + .5 * np.sin(px * 30), loose=.03, bend=.1)


def bloom(p, x, y, r, petals, heart, count=5):
    dx, dy = (U - x) * WIDE / r, (V - y) / (r * .78)
    a, d = np.arctan2(dy, dx), np.hypot(dx, dy)
    shape = step(1.02, .9, d / (.72 + .28 * np.cos(a * count + x * 40)))
    c = mix(rgb(petals) * .82, np.minimum(rgb(petals) * 1.1, 1), step(.9, -.6, dy)[..., None])
    p.rgb += (c - p.rgb) * shape[..., None]
    p.on += (1 - p.on) * shape
    mid = step(.34, .24, d)
    p.rgb += (rgb(heart) - p.rgb) * mid[..., None]


def bottom(low=.90, sides=.12):
    """Where things may stand in a front picture: low down, higher at both sides, never before the titan's face."""
    aside = np.abs(U - .5) * 2
    return (V > low - sides * step(.45, 1.0, aside) + .012 * np.sin(U * 31)).astype(np.float32)


# ---- the places --------------------------------------------------------------------------------------------------

def nature():
    p = Paint(11)
    p.cover(ramp((0, "4fa9dc"), (.42, "bfe6ee"), (.66, "fff2c8")), np.ones((H, W), np.float32), angle=lambda x, y: .1 * np.sin(x * 7), loose=.015)
    p.glow(.30, .30, .55, "fff6cf", .55)
    cloud(p, .70, .30, .34, .17, "fffaf0", "bcd6ea")
    cloud(p, .20, .40, .26, .10, "fffdf2", "cfe2ea")
    for base, top, low, trees, waves in ((.53, "9fcdc6", "b7dcc0", 60, ((.03, 1.2, .5),)), (.59, "6fb27a", "8fca78", 46, ((.025, 1.4, 2.4),)), (.635, "4c9a56", "77bd58", 30, ((.018, 1.1, 4.1),))):
        line = crowns(p.rng, ridge(p.rng, base, *waves), trees, .022, .052)
        inside = step(.05, .0, V - line[None])
        p.cover(mix(rgb(top), rgb(low), inside).astype(np.float32), below(line), ((50, 18, 1.2), (26, 10, 1.4), (13, 6, .9)), lambda x, y: .9 * np.sin(x * 44), loose=.04)
    # Two old trees frame the clearing.
    for x, w, lean in ((.045, .052, .05), (.955, .060, -.06), (.17, .020, .02)):
        at = x + lean * (V - .7) * .5 + .006 * np.sin(V * 14)
        flare = w * (1 + 1.4 * step(.60, .72, V))
        d = (U - at) / (flare / 2)
        bark = mix(rgb("e0b27c"), rgb("5b3f33"), step(-.7, .75, d + .22 * np.sin(U * 330 + V * 9)))
        p.cover(bark.astype(np.float32), step(1.04, .96, np.abs(d)) * (V < .72 + .02 * (1 - d * d)), ((70, 9, 1.3), (36, 5, 1.2)), np.pi / 2, loose=.05, bend=.04, wander=.05)
    # Their crowns hang in from both upper corners: round tufts of leaves, the dark ones behind.
    tufts = []
    for corner, way in ((0.0, 1), (1.0, -1)):
        for k in range(34):
            out, down = p.rng.random() ** 1.3, p.rng.random()
            tufts.append((corner + way * out * .30, down * (.27 - .20 * out), p.rng.uniform(.040, .075)))
    for layer, (dark, lit) in enumerate((("1f5f3f", "3f8f49"), ("2f7d45", "79c050"), ("4f9f48", "b9e56c"))):
        for x, y, r in tufts[layer::3]:
            r *= 1 - .12 * layer
            dx, dy = (U - x) * WIDE / r, (V - y) / r
            a = np.arctan2(dy, dx)
            shape = step(1.03, .95, np.hypot(dx, dy) / (1 + .07 * np.sin(a * 9 + x * 60) + .04 * np.sin(a * 17)))
            glint = step(.9, -.9, dy + .5 * dx)
            p.cover(mix(rgb(dark), rgb(lit), glint).astype(np.float32), shape, ((22, 11, 1.5), (14, 8, 1.6)), lambda px, py: 2.5 * np.sin(px * 90 + py * 70), loose=.07)
    ground(p, "a2d95d", "4f9f3c", light="e9f59a")
    blades(p, (V > HORIZON - .004).astype(np.float32), "4a9a38", "9bd458", 26, 5, .55)
    for k in range(4):  # The sun falls through the leaves.
        beam = np.exp(-((((U - .20 - k * .13) * WIDE - (V * .55)) / (.028 + .02 * (k % 2))) ** 2)) * step(.05, .3, V) * step(.88, .45, V)
        p.rgb += (rgb("fff7cc") - p.rgb) * (.20 * beam)[..., None]
    # Drifts of daisies just inside the square crop, with a cool pool of shade below.
    for x, y in ((.235, .795), (.65, .84), (.18, .865)):
        d = np.hypot((U - x) * 1.25, (V - y) * 3)
        p.rgb *= (1 - .24 * step(.11, .025, d))[..., None]
        for k, c in enumerate(("fff9ce", "ff9c83", "fff9ce", "ffd04a", "fff9ce")):
            bloom(p, x + .027 * (k - 2), y + .019 * np.sin(5 * k + x), .017 + .005 * (k % 2), c, "ed872b")
    f = Paint(12)
    blades(f, bottom(.94, .10), "2f7f34", "6cba47", 74, 10, .75)
    blades(f, bottom(.965, .08), "4c9f3c", "a6dc5c", 62, 8, .55)
    for x, y, r, c in ((.07, .885, .026, "fff4ea"), (.13, .935, .022, "ffd257"), (.21, .965, .020, "f58fa8"), (.90, .895, .026, "ffd257"), (.84, .945, .022, "fff4ea"), (.955, .945, .022, "f58fa8")):
        bloom(f, x, y, r, c, "f0a02c" if c != "ffd257" else "c8641e")
    return p, f


def fire():
    p = Paint(21)
    p.cover(ramp((0, "7c5a9c"), (.24, "d9788a"), (.45, "ffb27a"), (.66, "ffe7ac")), np.ones((H, W), np.float32), angle=lambda x, y: .12 * np.sin(x * 6), loose=.015)
    p.glow(.68, .52, .5, "ffe9a8", .55)
    for x, y, w, t in ((.15, .26, .34, .09), (.86, .20, .30, .08), (.50, .13, .24, .05)):
        cloud(p, x, y, w, t, "ffd9b4", "b9708f")
    # A sleepy fire mountain far off, a bright stream running down it.
    x = np.arange(W) / W
    line = np.minimum(.64 - .33 * np.exp(-(np.abs(x - .29) / .13) ** 1.25), .70).astype(np.float32)
    line = np.maximum(line, .355 + .012 * np.sin(x * 90)).astype(np.float32)
    side = np.clip(.5 + (U - .29) * 3.2 + .10 * np.sin(U * 60 + V * 40), 0, 1)
    p.cover(mix(rgb("c97a72"), rgb("6d4a74"), side).astype(np.float32), below(line), ((70, 18, 1.3), (36, 10, 1.2)), lambda px, py: np.sign(px - .29) * .95, loose=.04)
    run = .29 + .020 * np.sin(V * 22) + (V - .36) * .10
    river = np.exp(-((U - run) / (.004 + .018 * np.clip(V - .36, 0, 1))) ** 2) * step(.355, .37, V) * step(.63, .55, V)
    p.rgb += (rgb("ffcf5a") - p.rgb) * np.clip(river * 1.3, 0, 1)[..., None]
    p.glow(.29, .355, .10, "ffd46a", .75)
    for k in range(6):
        t = k / 5
        cloud(p, .29 + t * t * .15 + .014 * np.sin(k * 2), .335 - t * .20, .05 + t * .14, .06 + t * .07, "ffe2c4", "a8627e", 6, ((34, 13, 1.4), (18, 7, 1.0)))
    for x, y in ((.23, .27), (.254, .31), (.33, .29), (.346, .255), (.38, .31)):
        p.glow(x, y, .028, "ff823d", .66)
        spark = np.hypot((U - x) * WIDE - .22 * (V - y), (V - y) * .48)
        p.rgb = mix(p.rgb, rgb("fff39a"), step(.005, .0025, spark))
    for base, top, low, waves in ((.60, "c8716a", "e79a72", ((.024, 1.6, 1.0), (.010, 4.2, .4))), (.64, "8f4f56", "c97553", ((.018, 1.2, 3.6), (.009, 5.1, 1.1)))):
        edge = ridge(p.rng, base, *waves)
        edge = (edge - .012 * np.abs(((x * 17 + base * 9) % 1) - .5) * 2).astype(np.float32)
        p.cover(mix(rgb(low), rgb(top), step(.0, .07, V - edge[None])).astype(np.float32), below(edge), ((56, 16, 1.3), (28, 9, 1.2)), lambda px, py: .7 * np.sin(px * 33), loose=.05)
    deep = ground(p, "f0b26c", "a75c3e", light="ffe3a0")
    # Warm cracks in the ground, away from the middle.
    rough = np.sin(U * 34 + 3 * np.sin(V * 30)) + np.sin(V * 95 + 4 * np.sin(U * 12))
    crack = step(.085, .02, np.abs(rough)) * step(.26, .46, np.abs(U - .5)) * step(.70, .74, V)
    p.rgb += (rgb("ff9a3c") - p.rgb) * (.75 * crack)[..., None]
    for _ in range(26):
        a = p.rng.random()
        sx = a * .34 if p.rng.random() < .5 else 1 - a * .34
        sy = p.rng.uniform(.69, .90)
        stone(p, sx, sy, (.010 + .05 * (sy - .66)) * p.rng.uniform(.8, 1.7), "6b3f44", "b06a54", "f6bf86")
    f = Paint(22)
    for x, y, r in ((.02, 1.0, .14), (.12, 1.02, .085), (.99, .99, .15), (.88, 1.02, .09)):
        stone(f, x, y, r, "57343f", "a15f50", "f3b47c")
    blades(f, bottom(.965, .09), "b5622c", "f2b04a", 60, 8, .42)
    blades(f, bottom(.985, .07), "e08f35", "ffd473", 52, 7, .30)
    return p, f


def water():
    p = Paint(31)
    p.cover(ramp((0, "3f9fe0"), (.40, "a6e0f3"), (.56, "f2f8e4")), np.ones((H, W), np.float32), angle=lambda x, y: .08 * np.sin(x * 7), loose=.014)
    p.glow(.72, .30, .45, "fff8dc", .45)
    for x, y, w, t in ((.26, .40, .42, .22), (.80, .36, .34, .16), (.56, .47, .22, .07)):
        cloud(p, x, y, w, t, "ffffff", "b7d3ec")
    x = np.arange(W) / W
    for at, w, t, top, low in ((.88, .11, .10, "8fc4b4", "79a9b8"), (.12, .14, .13, "79bd83", "6f97a8")):
        isle = (.545 - t * np.maximum(0, 1 - ((x - at) / w) ** 2) ** .7 - .008 * np.sin(x * 120) * (np.abs(x - at) < w * .8)).astype(np.float32)
        p.cover(mix(rgb(top), rgb(low), step(.02, .09, V - isle[None])).astype(np.float32), below(isle) * (V < .55), ((40, 14, 1.3), (20, 8, 1.2)), lambda px, py: .9 * np.sin(px * 40), loose=.05)
    sea = step(-.002, .002, V - .545)
    depth = np.clip((V - .545) / .13, 0, 1)
    c = mix(rgb("2f86c9"), rgb("62d3d4"), depth ** 1.2)
    c = c * (1 + .10 * np.sin(np.maximum(V - .52, 0) ** .5 * 190 + 2 * np.sin(U * 9)))[..., None]
    p.cover(np.clip(c, 0, 1).astype(np.float32), sea, ((100, 9, 1.4), (50, 5, 1.3)), .0, loose=.03, bend=.03, wander=.04)
    # The sun's glints: thick under it, thinner and fainter all the way to both sides.
    near = np.exp(-((U - .66) / .42) ** 2)
    glitter = ((np.sin(U * 200 + V * 900) + np.sin(U * 77 - V * 1300)) > 1.72 - .42 * near) * sea * near * (V < HORIZON)
    p.rgb += (rgb("fffdf0") - p.rgb) * (.72 * glitter)[..., None]
    # The sun catches the crests of the waves before they break.
    for k in range(3):
        wave = .577 + .025 * k + .006 * np.sin(U * 17 + k) + .002 * np.sin(U * 67)
        crest = step(.005, .001, np.abs(V - wave)) * step(-.2, .6, np.cos(U * 43 + k * 9))
        p.rgb = mix(p.rgb, rgb("c3fff9"), .86 * crest)
    shore = HORIZON + .016 * np.sin(U * 7 + .5) + .006 * np.sin(U * 23)
    ground(p, "f5dfae", "dcb377", edge=shore, light="fff6d2")
    wet = step(.05, .0, V - shore) * step(-.004, .004, V - shore)
    p.rgb += (rgb("a9b8a4") - p.rgb) * (.55 * wet)[..., None]
    for k, (off, much) in enumerate(((-.006, 1.0), (.016, .55))):
        foam = step(.007, .003, np.abs(V - shore - off - .004 * np.sin(U * 60 + k)))
        p.strokes(flat("ffffff"), foam, 26, 7, .0, 2.0 * much, loose=.01, wander=.2)
    for _ in range(24):
        sx, sy = p.rng.random(), p.rng.uniform(.74, .97)
        if abs(sx - .5) > .2:
            stone(p, sx, sy, (.008 + .03 * (sy - .66)) * p.rng.uniform(.7, 1.5), "8a8f9c", "c3c0bb", "fff6e4")
    for x, y, r in ((.225, .816, .045), (.698, .76, .026)):
        bloom(p, x + .003, y + .006, r, "b78762", "b78762")
        bloom(p, x, y, r, "ff8052", "ffdc82")
    f = Paint(32)
    for x, y, r in ((.0, 1.0, .13), (.10, 1.03, .08), (1.0, 1.01, .12)):
        stone(f, x, y, r, "4c6680", "8fa6b5", "eef6f2", moss="8cc47e")
    blades(f, bottom(.972, .10) * (np.abs(U - .5) > .27), "3f8f6c", "9bd68a", 84, 9, .5)
    # A star of the sea and two shells.
    for x, y, r, c, n in ((.80, .955, .034, "ff8f6b", 5), (.225, .965, .024, "ffd9d0", 9), (.715, .985, .020, "fff0d8", 9)):
        bloom(f, x, y, r, c, "ffd9b0" if n == 5 else c, n)
    return p, f


def storm():
    p = Paint(41)
    p.cover(ramp((0, "39456f"), (.28, "6b77a4"), (.48, "f2c878"), (.66, "ffeeb4")), np.ones((H, W), np.float32), angle=lambda x, y: .1 * np.sin(x * 5), loose=.018)
    p.glow(.40, .56, .55, "fff0b0", .7)
    for x, y, w, t in ((.80, .40, .50, .34), (.16, .30, .46, .26), (.52, .16, .50, .16)):
        cloud(p, x, y, w, t, "d9b9b8", "3d4678", 12, lift=.34)
    # Lightning, far off and thin.
    for x0, seed in ((.838, 3), (.207, 8)):
        r = np.random.default_rng(seed)
        ys = np.linspace(.40 if x0 > .5 else .29, .60, 9)
        xs = x0 + np.cumsum(r.normal(0, .010, 9)) + .018 * np.sin(np.arange(9) * 2.5)
        at = np.interp(V[:, 0], ys, xs)[:, None]
        on = step(ys[0] - .01, ys[0], V) * step(ys[-1], ys[-1] - .01, V)
        d = np.abs(U - at) * WIDE
        fork = np.abs(U - at - (V - ys[3]) * .54) * WIDE
        flash = np.minimum(d, fork + .004 * step(ys[3], ys[6], V) + step(ys[3], ys[2], V))
        p.rgb += (rgb("fff9c7") - p.rgb) * (on * np.clip(.52 * np.exp(-(flash / .026) ** 2) + step(.006, .002, flash), 0, 1))[..., None]
    for base, top, low, waves in ((.57, "77819f", "a59f9a", ((.03, 1.3, .3), (.012, 3.7, 1.5))), (.62, "8a7f62", "cba860", ((.022, 1.0, 2.8), (.008, 4.0, .2)))):
        line = ridge(p.rng, base, *waves)
        p.cover(mix(rgb(low), rgb(top), step(.0, .08, V - line[None])).astype(np.float32), below(line), ((70, 18, 1.2), (36, 10, 1.1)), lambda x, y: .25 * np.sin(x * 9), loose=.04)
    ground(p, "f3cf6c", "b98b35", light="fff2ac")
    blades(p, (V > HORIZON - .004).astype(np.float32), "bd8a30", "f7d877", 30, 5, .6, lean=.55)
    for x, y, r in ((.13, .76, .040), (.18, .775, .022), (.88, .745, .035)):
        stone(p, x, y, r, "4e5470", "8d90a4", "f4e2bd")
    f = Paint(42)
    blades(f, bottom(.945, .10), "8f6424", "d9a53c", 84, 9, .75, lean=.6)
    blades(f, bottom(.965, .09), "c98f2e", "ffe28a", 70, 7, .55, lean=.55)
    for x, y, r in ((.08, .90, .020), (.16, .95, .018), (.93, .905, .020), (.86, .96, .017)):
        bloom(f, x, y, r, "8fa6f0", "fff0b0", 6)
    return p, f


def cosmic():
    p = Paint(51)
    p.cover(ramp((0, "1d1c4e"), (.30, "44388c"), (.52, "a267b8"), (.66, "ffb9b4")), np.ones((H, W), np.float32), angle=lambda x, y: -.35 + .3 * np.sin(x * 4), loose=.03)
    band = np.exp(-((V - .22 - .16 * (U - .5) - .03 * np.sin(U * 8)) / .085) ** 2)
    p.strokes(mix(rgb("6f6ad0"), rgb("f0b4e2"), step(.2, 1, band)).astype(np.float32), (band > .25).astype(np.float32), 170, 34, -.12, 1.5, loose=.03, wet=.16, wander=.05)
    for _ in range(170):
        x, y, r = p.rng.random(), p.rng.random() ** 1.3 * .52, p.rng.choice((.0016, .0022, .0034), p=(.6, .3, .1))
        d = np.hypot((U - x) * WIDE, V - y)
        p.rgb += (rgb("fff7dc") - p.rgb) * np.clip(step(r, r * .4, d) + .30 * np.exp(-(d / (r * 3)) ** 2), 0, 1)[..., None]
    # Twin falling stars, with tapered tails in the band of stardust.
    for x, y, length in ((.36, .225, .19), (.405, .28, .09)):
        t = (U - x) / length
        tail = np.exp(-((V - y + .57 * (U - x)) / .003) ** 2) * step(1, 0, t) * step(-.02, .01, t)
        p.rgb = mix(p.rgb, rgb("94ecff"), tail)
        p.glow(x, y, .045, "85deff", .65)
        bloom(p, x, y, .019, "fff6ca", "ffffff", 4)
    # A big soft moon with its painted seas.
    d = np.hypot((U - .77) * WIDE, V - .24) / .125
    p.glow(.77, .24, .30, "ffe0f0", .45)
    seas = np.clip(.5 + .5 * np.sin(U * 45 + 2) * np.sin(V * 60 + U * 20), 0, 1)
    p.cover(mix(mix(rgb("fff4d8"), rgb("e4bfd6"), step(.45, .85, seas)), rgb("b98fc8"), step(.2, 1.1, d * .6 + (U - .77) * 4)).astype(np.float32), step(1.01, .98, d), ((34, 14, 1.4), (18, 8, 1.2)), lambda x, y: (x - .77) * 12, loose=.02)
    for base, top, low, waves in ((.575, "6d58a8", "a87bbd", ((.034, 1.4, .8), (.012, 4.4, 2.0))), (.625, "4a3f86", "7e62ae", ((.024, 1.1, 3.5), (.010, 5.0, 1.0)))):
        line = ridge(p.rng, base, *waves)
        p.cover(mix(rgb(low), rgb(top), step(.0, .06, V - line[None])).astype(np.float32), below(line), ((60, 17, 1.2), (30, 9, 1.1)), lambda x, y: .5 * np.sin(x * 21), loose=.05)
    crystals(p, ((.10, .70, .17, -.10), (.155, .705, .11, .16), (.055, .71, .10, -.25), (.90, .70, .19, .08), (.85, .71, .12, -.15), (.955, .71, .12, .22)))
    ground(p, "9a83d6", "4c3f8e", light="f3d9ff")
    blades(p, (V > HORIZON - .004).astype(np.float32), "5a4aa2", "a893e2", 20, 5, .5)
    f = Paint(52)
    crystals(f, ((.02, 1.03, .24, -.08), (.085, 1.04, .16, .20), (.985, 1.03, .26, .06), (.915, 1.04, .15, -.20)))
    blades(f, bottom(.955, .08), "3f3384", "7d6ad0", 54, 8, .65)
    for x, y, r in ((.17, .935, .020), (.24, .97, .016), (.83, .935, .020), (.76, .975, .016)):
        bloom(f, x, y, r, "9ff0ee", "ffffff", 5)
    return p, f


def crystals(p, stand):
    """Tall gems out of the ground: (x, foot, tall, lean). Three planes each, the lit one to the left."""
    for x, foot, tall, lean in stand:
        up = (foot - V) / tall
        wide = tall * .17 * np.where(up > .72, np.clip((1 - up) / .28, 0, 1), .82 + .25 * np.clip(up, 0, 1))
        dx = (U - x) * WIDE - lean * (foot - V)
        inside = (np.abs(dx) < wide) * (up > 0) * (up < 1)
        plane = dx / np.maximum(wide, 1e-4)
        c = mix(flat("d9fbff"), rgb("6fc6ec"), step(-.36, -.30, plane))
        c = mix(c, rgb("5a5fc4"), step(.38, .46, plane))
        c = mix(c, rgb("ffd2f4"), .55 * np.clip(up, 0, 1) ** 2)
        size = max(18, tall * H * .30)
        p.cover(np.clip(c, 0, 1).astype(np.float32), inside.astype(np.float32), ((size, size * .2, 1.4), (size * .5, size * .13, 1.0)), np.pi / 2 - lean, loose=.025, bend=.02, wander=.04)
        rim = inside * (np.abs(plane + .33) < .045)
        p.rgb += (1 - p.rgb) * (.6 * rim)[..., None]


PLACES = {"nature": nature, "fire": fire, "water": water, "storm": storm, "cosmic": cosmic}


def save(path, colour, alpha=None):
    data = np.clip(colour, 0, 1)
    if alpha is not None:
        data = np.dstack([data, np.clip(alpha, 0, 1)])
    raw = (data * 255 + .5).astype(np.uint8).tobytes()
    subprocess.run(["magick", "-size", f"{W}x{H}", "-depth", "8", ("rgb" if alpha is None else "rgba") + ":-", "-quality", "90", path], input=raw, check=True)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name in sys.argv[2:] or PLACES:
        back, front = PLACES[name]()
        # Shade at the foot and corners frames the model as the two layers slide.
        shade = .24 * step(.77, 1, V) + .12 * step(.22, .50, np.abs(U - .5))
        back.rgb *= 1 - shade[..., None] * np.array([1, .85, .45], np.float32)
        save(os.path.join(out, f"place_{name}.webp"), back.rgb)
        save(os.path.join(out, f"front_{name}.webp"), front.rgb, front.on)
        print("painted", name)


if __name__ == "__main__":
    main()
