"""Paint the Titan-dex's pictures: a home for each titan type, and what the book is made of. Brush strokes laid by
script, no picture taken from anywhere.

    python3 scripts/dex/paint_dex_art.py assets/dex [fire water nature storm cosmic cloth leaves grain plate ribbon]

Needs numpy and ImageMagick (to write .webp). It paints with the pause menu's brush (scripts/game/paint_menu_art.py), so
the book and the menu are one family. The homes (home_<type>.webp) are 1024x768 with the ground's edge at HORIZON, as
assets/game/menu/scene.gdshader wants them; nothing in them is dyed (alpha 0.02). cloth, leaves and grain are grey
tiles that repeat, plate and ribbon are nine-patches: the cover's linen, the shade of leaves that falls on it, the pages' fibres.
"""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game"))
sys.dont_write_bytecode = True
from paint_menu_art import (BROAD, H, HORIZON, U, V, W, XX, YY, below, cover, field, lay_clouds, mix, rgb, ridge, step,  # noqa: E402
                            strokes, write_png)

ALL = np.ones((H, W), np.float32)
X = np.arange(W) / W
DEEP = np.clip((V - HORIZON) / (1 - HORIZON), 0, 1)


def flat(text):
    return np.ones((H, W, 1), np.float32) * rgb(text)


def sky(rng, top, middle, low, glow, at, wide=.42, much=.9):
    """Three colours from the top down to the horizon, and a warm place in them."""
    c = mix(mix(rgb(top), rgb(middle), step(0, .42, V)), rgb(low), step(.34, .72, V))
    c = mix(c, rgb(glow), much * np.exp(-(((U - at[0]) / wide) ** 2 + ((V - at[1]) / (wide * .62)) ** 2)))
    canvas = np.zeros((H, W, 3), np.float32)
    cover(rng, canvas, c, ALL, BROAD, lambda x, y: .1 * np.sin(x * 7), loose=.016)
    return canvas


def land(rng, canvas, line, top, low, reach=.16, light=None, sizes=((90, 24, 1.0), (44, 12, 1.0), (22, 6, 1.0)), angle=None):
    """What lies below `line`: `top` colour at its edge, `low` deeper down, with a strip of light along its top."""
    region = below(line)
    depth = np.clip((V - line[None]) / reach, 0, 1)
    target = np.clip(mix(rgb(top), rgb(low), depth ** .7) * (1 + .05 * np.sin(U * 6 + line.mean() * 40))[..., None], 0, 1)
    cover(rng, canvas, target, region, sizes, angle or (lambda x, y: .2 * np.sin(x * 6 + 1)), loose=.028)
    if light:
        crest = region * step(.020, .0, V - line[None] - .002)
        strokes(rng, canvas, flat(light), crest, 32, 6, .05, cover=.55, wet=.6)
    return region


def peaks(rng, base, tops, rough=.006):
    """An edge of mountains: tops are (middle, height, half width)."""
    line = np.full(W, base, np.float32)
    for middle, tall, wide in tops:
        slope = np.clip(1 - np.abs(X - middle) / wide, 0, 1)
        line = np.minimum(line, base - tall * slope ** 1.15)
    jag = np.interp(X, np.linspace(0, 1, 90), rng.normal(0, rough, 90))
    return (line + jag * step(.0, .05, base - line)).astype(np.float32)


def rock(canvas, rng, px, py, r, dark, body, lit, squash=1.35):
    """A flat-sided stone with a lit top and its shade on the ground."""
    dx, dy = (U - px) * W / H / squash, V - py
    a = np.arctan2(dy, dx)
    n = rng.integers(5, 8)
    out = r * (1 + .10 * np.cos(n * a + rng.random() * 6) + .06 * np.cos(3 * a + rng.random() * 6))
    d = np.hypot(dx, dy) / out
    canvas *= (1 - .36 * step(1.25, .8, np.hypot(dx - r * .35, (dy - r * .62) * 1.9) / r))[..., None]
    grain = field(rng, H, W, 30, 90) * .07
    stone = mix(rgb(dark), rgb(body), np.clip(.6 - dx / r * .5, 0, 1))
    stone = mix(stone, mix(rgb(body), rgb(lit), np.clip(.55 - dx / r * .6, 0, 1)), step(.08, -.08, dy / r + .10 + .25 * dx / r))
    canvas += (np.clip(stone * (1 + grain[..., None]), 0, 1) - canvas) * step(1.04, .96, d)[..., None]


def tufts(rng, canvas, region, near, far, long=30, much=.8):
    target = np.clip(mix(rgb(far), rgb(near), DEEP) * (1 + .16 * np.sin(U * 31 + V * 50)[..., None]), 0, 1).astype(np.float32)
    strokes(rng, canvas, target, region, long, 5.5, lambda x, y: -np.pi / 2 + .38 * np.sin(x * 27 + y * 40), cover=much, loose=.07, wet=.8)


def glow(canvas, x, y, r, colour, much):
    d = np.hypot((U - x) * W / H, V - y) / r
    canvas += (rgb(colour) - canvas) * (much * np.exp(-d * d * 2.2))[..., None]


def fire(rng):
    """A warm valley under old, sleepy volcanoes at sunset: a little smoke, a glowing brook, soft red earth."""
    canvas = sky(rng, "543677", "f07865", "ffbf65", "fff0b8", (.36, .60))
    sun = np.hypot((U - .255) * W / H, V - .46)
    canvas = mix(canvas, rgb("ffefa2"), step(.11, .098, sun))
    lay_clouds(rng, canvas, ((.10, .27, .28, .10), (.55, .19, .30, .10), (.93, .33, .26, .10)), rgb("ffe2c4"), rgb("d58f9b"))
    far = peaks(rng, .645, ((.20, .17, .20), (.44, .09, .16), (.92, .13, .20)), .004)
    land(rng, canvas, far, "c98a97", "e6ab94", .2, "ffd3a8")
    big = np.minimum(peaks(rng, .675, ((.735, .335, .27),), .005), .675)
    crater = np.where(np.abs(X - .735) < .046, np.maximum(big, .385 + .010 * np.cos((X - .735) * 60)), big).astype(np.float32)
    land(rng, canvas, crater, "9a5a5c", "b9705a", .30, "ffb072", angle=lambda x, y: (1.05 if x > .735 else -1.05) + np.pi / 2 * 0)
    glow(canvas, .735, .385, .10, "ffcf6a", .75)
    # Its smoke, soft and pink, drifting to the right.
    lay_clouds(rng, canvas, ((.755, .345, .070, .052), (.795, .275, .10, .066), (.86, .19, .15, .080)), rgb("ffe9d2"), rgb("cf98a4"), sizes=((28, 10, 1.5), (14, 6, .9)))
    # Two bright brooks down its side.
    for off, sway, wide in ((-.012, 11, .010), (.022, 16, .0065)):
        path = .735 + off + (V - .39) * (off * 6) + .010 * np.sin(V * sway * 6)
        run = step(wide * (1 + V), wide * .4, np.abs(U - path)) * step(.385, .40, V) * step(.655, .60, V)
        canvas += (mix(rgb("ff7a35"), rgb("ffe07a"), step(wide, 0, np.abs(U - path))) - canvas) * (run * .95)[..., None]
    land(rng, canvas, ridge(rng, .665, (.012, 1.6, .4), (.005, 4.1, 1.0)), "a8594c", "8c4a48", .10, "ffa56a")
    ground = below(ridge(rng, HORIZON, (.007, 1.2, 1.0), (.003, 5.0, 2.0)))
    earth = mix(rgb("d98a5c"), rgb("a45745"), DEEP ** 1.1)
    earth = mix(earth, rgb("ffc583"), .6 * np.exp(-(((U - .48) / .30) ** 2 + ((V - .83) / .07) ** 2)))
    cover(rng, canvas, earth.astype(np.float32), ground, ((120, 14, 1.2), (60, 8, 1.2), (28, 5, .7)), lambda x, y: .06 * np.sin(x * 11 + y * 9), loose=.024, bend=.08)
    for px, py, r in ((.06, .80, .050), (.15, .755, .026), (.95, .79, .046), (.86, .745, .022), (.02, .93, .060), (.985, .955, .060)):
        rock(canvas, rng, px, py, r, "5d3b45", "8a5753", "f0a878")
    side = step(.72, .95, np.abs(U - .5) * 2 + .10 * np.sin(V * 60 + U * 20)) * step(HORIZON + .03, HORIZON + .07, V)
    tufts(rng, canvas, side, "b5762f", "f0b558", 28, .45)
    for k in range(26):
        glow(canvas, rng.random(), rng.uniform(.30, .92), rng.uniform(.004, .009), "ffe08a", .9)
    return canvas


def water(rng):
    """A quiet bay: clear shallow water, a green headland, wet sand with shells and a lip of foam."""
    canvas = sky(rng, "4aa3e2", "a6dcf3", "e6f6ee", "fff6d2", (.30, .52))
    lay_clouds(rng, canvas, ((.18, .30, .30, .14), (.76, .20, .34, .16), (.52, .42, .18, .06), (.95, .43, .18, .07)), rgb("fffdf6"), rgb("bcd9ec"))
    far = ridge(rng, .560, (.016, 1.1, 4.2), (.006, 3.3, .7))
    land(rng, canvas, far, "9fcbd8", "b8dcd6", .08)
    sea = below(np.full(W, .578, np.float32))
    depth = np.clip((V - .578) / (.76 - .578), 0, 1)
    blue = mix(mix(rgb("1662a9"), rgb("10afc9"), step(0, .5, depth)), rgb("80ebd6"), step(.45, 1.0, depth))
    blue = mix(blue, rgb("e9fff4"), .55 * step(.35, .95, np.sin(V ** 3 * 420 + 2.5 * np.sin(U * 17 + V * 30) + U * 5)) * (.25 + .75 * np.exp(-((U - .32) / .22) ** 2)))
    cover(rng, canvas, blue.astype(np.float32), sea, ((110, 9, 1.3), (54, 6, 1.4), (26, 4, 1.0)), 0.0, loose=.022, bend=.05, wander=.03)
    # A little boat on the horizon, like the one that sails round the pause map.
    dx = U - .217
    hull = step(.052, .049, np.abs(dx) + .68 * (V - .586)) * step(.584, .587, V) * step(.606, .603, V)
    canvas = mix(canvas, rgb("963f38"), hull)
    for side, c, tall in ((1, "fffcdd", .148), (-1, "ffac34", .107)):
        sail = step(.001, .005, side * dx) * step(.581, .578, V) * step(.004, 0, .58 - tall + np.abs(dx) * 3 - V)
        canvas = mix(canvas, rgb(c), sail)
    # A headland on the right with round trees on it, and its look in the water.
    head = np.where(X > .60, .585 - .135 * step(.60, .86, X) - .012 * np.sin(X * 34), 9).astype(np.float32)
    for k in range(20):
        at, r = rng.uniform(.70, 1.0), rng.uniform(.018, .034)
        dome = 1 - ((X - at) / (r * H / W * 1.15)) ** 2
        base = .585 - .135 * step(.60, .86, X)
        head = np.minimum(head, np.where(dome > 0, base + .010 - r * 1.3 * np.sqrt(np.maximum(dome, 0)), 9)).astype(np.float32)
    cape = below(head) * step(.600, .594, V)
    tone = mix(rgb("8fd06c"), rgb("3f9560"), np.clip((V - head[None]) / .11, 0, 1))
    tone = mix(tone, rgb("e8d2a0"), step(.578, .588, V))
    cover(rng, canvas, tone.astype(np.float32), cape, ((34, 12, 1.4), (17, 7, 1.4)), lambda x, y: .9 * np.sin(x * 50), loose=.035)
    mirror = step(.62, .74, U) * step(.60, .604, V) * step(.665, .605, V)
    canvas += (rgb("3f9d92") - canvas) * (mirror * .45)[..., None]
    # The beach: a wet edge, two lines of foam, warm sand.
    shore = (.745 + .016 * np.sin(X * 8 + .6) + .005 * np.sin(X * 23)).astype(np.float32)
    wet = below(shore)
    sand = mix(rgb("d9bd8a"), rgb("f7e3b4"), step(.0, .05, V - shore[None]))
    sand = mix(sand, rgb("e0b97c"), step(.10, .30, V - shore[None]))
    sand = mix(sand, rgb("fff3cd"), .55 * np.exp(-(((U - .48) / .30) ** 2 + ((V - .87) / .06) ** 2)))
    cover(rng, canvas, sand.astype(np.float32), wet, ((120, 14, 1.2), (60, 8, 1.2), (28, 5, .7)), lambda x, y: .05 * np.sin(x * 11 + y * 9), loose=.016, bend=.08)
    for off, wide, much in ((-.004, .0075, .95), (-.030, .0040, .6), (-.052, .0030, .35)):
        lace = V - shore[None] - off - .003 * np.sin(U * 90 + off * 900) - .002 * np.sin(U * 210)
        canvas += (rgb("ffffff") - canvas) * (much * step(wide, wide * .3, np.abs(lace)))[..., None]
    for px, py, r in ((.05, .80, .046), (.13, .775, .022), (.965, .83, .040), (.90, .795, .018)):
        rock(canvas, rng, px, py, r, "6f8790", "9db3b4", "f2f6e6")
    for k, c in enumerate(("ff9f8a", "fff3e0", "ffc9a0", "ffffff", "ff9f8a", "ffe0c0")):
        px, py, r = (.21, .33, .70, .82, .77, .12)[k], (.90, .955, .93, .885, .97, .965)[k], .011
        dx, dy = (U - px) * W / H, V - py
        a = np.arctan2(dy, dx)
        star = k % 2 == 0
        d = np.hypot(dx, dy * 1.35) / (r * (1.0 + (.55 * np.cos(5 * a) if star else .06 * np.cos(9 * a))))
        canvas *= (1 - .25 * step(1.5, .8, np.hypot(dx - .003, dy * 1.35 - .005) / r))[..., None]
        canvas += (np.clip(rgb(c) * (1 - .12 * step(-.2, .8, dy / r))[..., None], 0, 1) - canvas) * step(1.05, .93, d)[..., None]
    return canvas


def trunk(rng, canvas, x, wide, foot, lean, bark, lit):
    middle = x + lean * (foot - V) + .004 * np.sin(V * 22 + x * 40)
    half = wide * (1 + 1.6 * np.exp(-(foot - V) / .035) * (V < foot))
    a = (U - middle) / half
    region = step(1.02, .94, np.abs(a)) * step(foot + .004, foot - .004, V + .006 * np.abs(a))
    tone = mix(rgb(bark), rgb(lit), np.clip(.55 - a * .75, 0, 1))
    cover(rng, canvas, tone.astype(np.float32), region.astype(np.float32), ((60, 9, 1.5), (30, 5, 1.4)), np.pi / 2 + lean, loose=.05, bend=.1, wander=.08)


def leaves(rng, canvas, heaps, dark, body, lit):
    """Crowns made of many short dabs, lit from the upper left."""
    for x, y, rx, ry in heaps:
        dx, dy = (U - x) / rx, (V - y) / ry
        d = np.hypot(dx, dy) + .10 * np.sin(np.arctan2(dy, dx) * 9 + x * 30) + .05 * np.sin(np.arctan2(dy, dx) * 17)
        region = step(1.02, .94, d).astype(np.float32)
        lump = .5 + .5 * np.sin(U * 60 + 3 * np.sin(V * 40)) * np.sin(V * 70 + 2 * np.sin(U * 50))
        high = np.clip(.60 - dx * .28 - dy * .55 + .28 * (lump - .5), 0, 1)
        tone = mix(mix(rgb(dark), rgb(body), step(.1, .55, high)), rgb(lit), step(.55, .98, high))
        cover(rng, canvas, tone.astype(np.float32), region, ((26, 13, 1.4), (15, 8, 1.8)), lambda px, py: 1.3 * np.sin(px * 70 + py * 50), loose=.05, bend=.4)


def nature(rng):
    """A glade in a bright wood: big soft trees at the sides, sunlight through the leaves, ferns and flowers."""
    canvas = sky(rng, "48acb0", "98deac", "f6ffd6", "fffbd8", (.50, .42), .34, 1.0)
    for base, waves, top, low, tall in ((.60, ((.014, 1.4, .5),), "b2dfb8", "cdeec0", .16), (.645, ((.012, 1.8, 2.6),), "8bcb8c", "a8da96", .20)):
        line = ridge(rng, base, *waves)
        for k in range(30):
            at, r = rng.random(), rng.uniform(.035, .070)
            if abs(at - .5) < .13:
                continue
            dome = 1 - ((X - at) / (r * H / W * 1.1)) ** 2
            lift = tall * (.35 + 1.1 * abs(at - .5))
            line = np.minimum(line, np.where(dome > 0, base + .01 - lift * rng.uniform(.6, 1) * np.sqrt(np.maximum(dome, 0)), 9)).astype(np.float32)
        land(rng, canvas, line, top, low, .14, "e9ffc4", ((40, 16, 1.2), (20, 9, 1.4)), lambda x, y: 1.1 * np.sin(x * 50))
    for x, wide, foot, lean in ((.235, .013, .705, .02), (.80, .015, .71, -.03), (.33, .008, .69, 0), (.69, .009, .692, .03)):
        trunk(rng, canvas, x, wide, foot, lean, "6f7f5e", "b9c08a")
    leaves(rng, canvas, ((.22, .33, .115, .15), (.83, .30, .125, .16), (.335, .44, .06, .085), (.685, .43, .065, .085)), "4f9f62", "86c96c", "d6f08c")
    # Beams of light from the upper middle.
    for a, wide, much in ((-.42, .030, .30), (-.16, .044, .34), (.12, .034, .30), (.38, .046, .26)):
        across = (U - .52) * W / H - a * (V + .10)
        canvas += (rgb("fffbd0") - canvas) * (much * np.exp(-(across / (wide * (1 + V))) ** 2) * step(.74, .15, V))[..., None]
    ground = below(ridge(rng, HORIZON, (.009, 1.1, 4.2), (.004, 3.0, 2.0)))
    grass = mix(rgb("a9da5e"), rgb("4f9f3e"), DEEP ** .8)
    grass = mix(grass, rgb("efff9e"), .6 * np.exp(-(((U - .50) / .26) ** 2 + ((V - .80) / .07) ** 2)))
    cover(rng, canvas, grass.astype(np.float32), ground, ((90, 18, 1.0), (44, 10, 1.0)), .04, loose=.03)
    for row in range(3):
        tufts(rng, canvas, step(0, .03, V - .735 - row * .07 - .012 * np.sin(U * 9 + row)), "3f8f35", "93cf4c", 24 + 9 * row, .42)
    trunk(rng, canvas, .055, .040, .80, .06, "6b4a34", "b58a5c")
    trunk(rng, canvas, .958, .044, .81, -.05, "6b4a34", "a87c52")
    leaves(rng, canvas, ((.03, .13, .15, .20), (.16, .05, .13, .11), (.97, .12, .16, .21), (.83, .03, .13, .10), (.50, -.05, .30, .09)), "2f7d4a", "62b24e", "c6ea6e")
    leaves(rng, canvas, ((.10, .80, .040, .045), (.02, .84, .055, .055), (.915, .81, .040, .045), (.99, .85, .055, .055)), "2f7d43", "5fb04a", "bce766")
    for k in range(34):
        px, py = rng.random(), rng.uniform(.77, .985)
        if abs(px - .5) < .20:
            continue
        r = .010 + .042 * (py - .76)
        c = ("fff6e8", "ffb3cf", "ffe27a", "c9b5ff")[k % 4]
        dx, dy = (U - px) * W / H, (V - py) * 1.2
        d = np.hypot(dx, dy) / (r * (1 + .30 * np.cos(5 * np.arctan2(dy, dx) + k)))
        canvas += (rgb(c) - canvas) * step(1.05, .9, d)[..., None]
        canvas += (rgb("f3a52e") - canvas) * step(.42, .30, np.hypot(dx, dy) / r)[..., None]
    return canvas


def storm(rng):
    """A high green moor after the rain: tall clouds lit gold from behind, a rainbow, a far flash, wet stones."""
    canvas = sky(rng, "2b397c", "6477b5", "ffcb77", "fff4c6", (.42, .58), .36)
    # The rainbow, faint, behind the clouds.
    ring = np.hypot((U - .74) * W / H, V - .78) / .56
    for k, c in enumerate(("e58a8a", "f2b777", "f6e58c", "9fdc9c", "8dc4ec", "a99be0")):
        canvas += (rgb(c) - canvas) * (.42 * np.exp(-((ring - 1.05 + k * .022) / .012) ** 2) * step(.70, .45, V))[..., None]
    lay_clouds(rng, canvas, ((.14, .36, .40, .22), (.60, .20, .46, .17), (.95, .40, .34, .20)), rgb("ffeccb"), rgb("6d78ae"))
    lay_clouds(rng, canvas, ((.33, .47, .20, .070), (.80, .50, .20, .065)), rgb("fff3d6"), rgb("93a0ca"))
    # One small far flash, more pretty than loud.
    x, y = .188, .345
    pts = [(x, y)]
    for _ in range(7):
        x, y = x + rng.uniform(-.022, .022), y + .034
        pts.append((x, y))
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        px, py, qx, qy = (U - ax) * W / H, V - ay, (bx - ax) * W / H, by - ay
        t = np.clip((px * qx + py * qy) / (qx * qx + qy * qy), 0, 1)
        d = np.hypot(px - qx * t, py - qy * t)
        canvas += (rgb("ffeea0") - canvas) * (.35 * np.exp(-(d / .018) ** 2))[..., None]
        canvas += (rgb("fffdf0") - canvas) * step(.008, .004, d)[..., None]
    land(rng, canvas, peaks(rng, .640, ((.10, .10, .18), (.36, .07, .16), (.66, .085, .20), (.92, .12, .18)), .004), "8495bd", "a9b6c8", .14, "f4dfb4")
    land(rng, canvas, ridge(rng, .665, (.016, 1.2, 2.2), (.006, 3.0, .7)), "78a884", "6f9f72", .10, "f0e9a4")
    ground = below(ridge(rng, HORIZON, (.010, 1.0, 1.0), (.004, 2.6, 2.0)))
    grass = mix(rgb("a7c866"), rgb("4c8a55"), DEEP ** .8)
    grass = mix(grass, rgb("f4ee9c"), .6 * np.exp(-(((U - .48) / .28) ** 2 + ((V - .81) / .07) ** 2)))
    cover(rng, canvas, grass.astype(np.float32), ground, ((90, 18, 1.0), (44, 10, 1.0)), .04, loose=.03)
    for row in range(3):
        area = step(0, .03, V - .735 - row * .07 - .012 * np.sin(U * 9 + row))
        target = np.clip(mix(rgb("a3c65a"), rgb("3d7c4c"), row / 2) * (1 + .16 * np.sin(U * 31 + V * 50)[..., None]), 0, 1).astype(np.float32)
        # Blown over to the right.
        strokes(rng, canvas, target, area, 28 + 9 * row, 5.5, lambda x, y: -np.pi / 2 + .60 + .22 * np.sin(x * 21 + y * 40), cover=.45, loose=.07, wet=.8)
    for px, py, r in ((.07, .775, .060), (.17, .745, .028), (.94, .78, .056), (.845, .745, .026), (.995, .92, .060)):
        rock(canvas, rng, px, py, r, "59627c", "8890a4", "f2ecd0")
    return canvas


def crystal(rng, canvas, x, foot, tall, wide, lean, dark, body, lit):
    """A six-sided crystal: a lit side, a front and a shaded side, a pointed top."""
    up = (foot - V) / tall
    a = ((U - x) * W / H - lean * (foot - V)) / wide
    half = np.where(up < .74, 1.0 - .10 * up, .93 * (1 - up) / .26)
    region = step(-.004, .004, up) * step(1.0, .985, up) * step(1.03, .97, np.abs(a) / np.maximum(half, .001))
    side = np.where(a < -.30 * half, 0, np.where(a < .42 * half, 1, 2))
    face = np.stack([rgb(lit), rgb(body), rgb(dark)])[side]
    face = mix(face, rgb("ffffff"), .35 * step(.55, 1.0, up))
    face = mix(face, rgb(lit), .5 * step(.35, 0, up))
    edge = np.minimum(np.abs(a + .30 * half), np.abs(a - .42 * half))
    face = mix(face, rgb("ffffff"), .55 * step(.09, .02, edge))
    cover(rng, canvas, np.clip(face, 0, 1).astype(np.float32), region.astype(np.float32), ((30, 7, 1.0),), np.pi / 2 - lean, loose=.02, bend=.0, wander=.04)


def cosmic(rng):
    """A hill top at dusk among friendly crystals: a wide starry sky, a big soft moon, a ribbon of light."""
    canvas = sky(rng, "33307e", "6a58b8", "f0a9c6", "ffd9c9", (.40, .66), .46)
    for off, c, much in ((0, "66fae0", .68), (.050, "b7a4ff", .50), (.095, "ff9fd0", .44)):
        band = .20 + off + .055 * np.sin(U * 7 + .6) + .020 * np.sin(U * 17)
        fall = np.where(V < band, np.exp(-((V - band) / .10) ** 2), np.exp(-((V - band) / .018) ** 2))
        canvas += (rgb(c) - canvas) * (much * fall * (.75 + .25 * np.sin(U * 60 + 3 * np.sin(U * 13))))[..., None]
    glow(canvas, .735, .235, .19, "fff0d8", .55)
    moon = np.hypot((U - .735) * W / H, V - .235) / .088
    face = mix(rgb("fff7e2"), rgb("f3cfc6"), np.clip(.2 + ((U - .735) * 5 + (V - .235) * 5), 0, 1))
    for cx, cy, r in ((.715, .215, .017), (.75, .265, .022), (.763, .205, .010)):
        face = mix(face, rgb("ecc3bb"), .55 * step(1.05, .85, np.hypot((U - cx) * W / H, V - cy) / r))
    canvas += (face - canvas) * step(1.01, .985, moon)[..., None]
    for k in range(120):
        px, py = rng.random(), rng.random() ** 1.3 * .52
        if np.hypot((px - .735) * W / H, py - .235) < .12:
            continue
        r = rng.uniform(.0012, .0030)
        dx, dy = np.abs(U - px) * W / H, np.abs(V - py)
        big = k % 9 == 0
        shape = np.sqrt(dx) + np.sqrt(dy) if big else np.hypot(dx, dy)
        reach = np.sqrt(r * 13) if big else r
        canvas += (rgb("fffbe8") - canvas) * (rng.uniform(.6, 1) * step(reach, reach * .55, shape))[..., None]
    lay_clouds(rng, canvas, ((.12, .47, .34, .13), (.90, .45, .34, .14)), rgb("ffd3da"), rgb("8a72c4"))
    # A sea of cloud right along the hills: long banks brushed sideways, lit from above, none of them round.
    for base, waves, top, low in ((.575, ((.020, 1.3, .4), (.010, 3.7, 1.9), (.005, 8.0, .3)), "ffdfe0", "c79fd6"),
                                  (.612, ((.016, 1.7, 2.8), (.008, 4.6, .2), (.004, 9.0, 2.0)), "ffeae2", "d3add9")):
        land(rng, canvas, ridge(rng, base, *waves), top, low, .075, "fff6ea", ((110, 16, 1.2), (52, 9, 1.3), (26, 6, .8)), lambda x, y: .16 * np.sin(x * 23 + y * 30))
    land(rng, canvas, ridge(rng, .640, (.020, 1.1, .5), (.007, 3.2, 1.0)), "8f7cc4", "b59ad0", .10, "ffd2dc")
    for x, tall, wide, lean in ((.045, .24, .026, .10), (.105, .155, .020, -.12), (.175, .225, .026, .09), (.225, .130, .018, -.13), (.268, .070, .011, .15),
                                    (.955, .26, .028, -.10), (.895, .17, .020, .13), (.835, .205, .025, -.10), (.785, .115, .016, .12), (.748, .062, .010, -.12)):
        crystal(rng, canvas, x, .735, tall, wide, lean, "6a58c0", "9f8ff0", "c9f2f4")
    ground = below(ridge(rng, HORIZON, (.009, 1.2, 1.0), (.004, 3.6, 2.0)))
    moss = mix(rgb("a596dc"), rgb("5d56a4"), DEEP ** .9)
    moss = mix(moss, rgb("ffe1e6"), .6 * np.exp(-(((U - .49) / .28) ** 2 + ((V - .82) / .065) ** 2)))
    cover(rng, canvas, moss.astype(np.float32), ground, ((110, 16, 1.1), (54, 9, 1.1), (26, 5, .7)), .05, loose=.026, bend=.1)
    for row in range(3):
        area = step(0, .03, V - .725 - row * .035 - .012 * np.sin(U * 9 + row)) * step(.10, .34, np.abs(U - .5) * 2 + .05 * np.sin(U * 40))
        tufts(rng, canvas, area * step(.80, .77, V), "6f6cc0", "b9b4ee", 20 + 5 * row, .34)
    side = step(.34, .62, np.abs(U - .5) * 2 + .10 * np.sin(V * 60 + U * 20)) * step(HORIZON + .02, HORIZON + .06, V)
    tufts(rng, canvas, side, "4f63a8", "a9c4ea", 30, .8)
    # The near edge: tall grass out of the light, with small star flowers.
    near = step(.955, .985, V + .030 * np.abs(U - .5) * 2 + .012 * np.sin(U * 33))
    tufts(rng, canvas, near, "39357f", "6a63b4", 46, 1.1)
    for k in range(30):
        px, py = rng.random(), rng.uniform(.76, .97)
        if abs(px - .5) < .17 and py < .93:
            continue
        r = .0050 + .010 * (py - .74)
        dx, dy = (U - px) * W / H, (V - py) * 1.15
        a = np.arctan2(dy, dx)
        glow(canvas, px, py, r * 3.0, "d8f6ff", .30)
        canvas += (rgb(("fff4d8", "ffc4e2", "c8f4ff")[k % 3]) - canvas) * step(1.05, .85, np.hypot(dx, dy) / (r * (1 + .42 * np.cos(5 * a + k))))[..., None]
        canvas += (rgb("ffd678") - canvas) * step(.36, .24, np.hypot(dx, dy) / r)[..., None]
    for x, y, tall, wide, lean in ((.02, .93, .13, .020, .14), (.075, .955, .085, .015, -.10), (.165, .90, .105, .018, .12), (.205, .915, .060, .012, -.12),
                                   (.985, .94, .14, .021, -.12), (.925, .965, .080, .014, .12), (.845, .895, .075, .014, -.12)):
        glow(canvas, x, y - tall * .4, .09, "c9f2f4", .35)
        crystal(rng, canvas, x, y, tall, wide, lean, "5a78c8", "86c4ee", "e2fffa")
    for k in range(18):
        glow(canvas, rng.random(), rng.uniform(.62, .95), rng.uniform(.004, .008), "e6fffb", .85)
    return canvas


HOMES = {"fire": (fire, 21), "water": (water, 22), "nature": (nature, 23), "storm": (storm, 24), "cosmic": (cosmic, 25)}


# ---- what the book is made of (grey tiles) --------------------------------------------------------
def cloth(rng):
    """Bookbinder's linen: threads over and under, some thicker than others."""
    n, turns = 512, 64
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    thick_x = np.repeat(rng.uniform(.75, 1.0, turns), n // turns)[None]
    thick_y = np.repeat(rng.uniform(.75, 1.0, turns), n // turns)[:, None]
    a, b = xx * turns / n, yy * turns / n
    over = (np.floor(a) + np.floor(b)) % 2
    warp = np.sin(np.pi * (a % 1)) ** .6 * thick_x * (.72 + .28 * np.sin(np.pi * (b % 1)))
    weft = np.sin(np.pi * (b % 1)) ** .6 * thick_y * (.72 + .28 * np.sin(np.pi * (a % 1)))
    made = np.where(over > 0, warp, weft)
    made = .5 + (made - made.mean()) * .75 + .16 * field(rng, n, n, 2, 7) + .10 * field(rng, n, n, 20, 60)
    return made


def leaf_shade(rng):
    """The soft shade of leafy twigs, white where the sun comes through; it repeats."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    dark = np.zeros((n, n), np.float32)
    for _ in range(15):
        x, y, way = rng.random(), rng.random(), rng.uniform(-.5, 1.0)
        for k in range(9):
            way += rng.normal(0, .10)
            x, y = x + .034 * np.cos(way), y + .034 * np.sin(way)
            for side in (-1, 1):
                turn = way + side * rng.uniform(.6, 1.1)
                long, wide = rng.uniform(.032, .052), rng.uniform(.012, .018)
                cx, cy = x + long * .9 * np.cos(turn), y + long * .9 * np.sin(turn)
                dx, dy = (xx - cx + .5) % 1 - .5, (yy - cy + .5) % 1 - .5
                a, b = dx * np.cos(turn) + dy * np.sin(turn), -dx * np.sin(turn) + dy * np.cos(turn)
                t = np.clip(np.abs(a) / long, 0, 1)
                dark = np.maximum(dark, step(1.35, .55, np.abs(b) / np.maximum(wide * (1 - t ** 2), 1e-4)) * (t < 1))
    # Out of focus, as a shade from high up is.
    f = np.fft.fftfreq(n) * n
    blur = np.exp(-(np.hypot(f[:, None], f[None]) / 26) ** 2)
    return 1 - np.clip(np.fft.ifft2(np.fft.fft2(dark) * blur).real, 0, 1)


def grain(rng):
    """Page paper: soft clouds, long fibres and a few specks."""
    n = 512
    made = .5 + .20 * field(rng, n, n, 1, 5) + .16 * field(rng, n, n, 8, 26) + .14 * field(rng, n, n, 60, 160)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    for _ in range(260):
        cx, cy, turn, long = rng.random() * n, rng.random() * n, rng.random() * np.pi, rng.uniform(5, 16)
        dx, dy = (xx - cx + n / 2) % n - n / 2, (yy - cy + n / 2) % n - n / 2
        a, b = dx * np.cos(turn) + dy * np.sin(turn), -dx * np.sin(turn) + dy * np.cos(turn) + dx * dx * .01
        made += rng.choice((-.16, .12)) * np.exp(-(b / .9) ** 2 - (a / long) ** 2)
    return made


def noise(rng, h, w, low, high):
    """field(), for any size."""
    n = max(h, w)
    return field(rng, n, n, low, high)[:h, :w]


def boxed(h, w, inset, r):
    """How far inside a round-cornered box each pixel is (less than 0: outside)."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + .5
    qx, qy = np.abs(x - w / 2) - w / 2 + inset + r, np.abs(y - h / 2) - h / 2 + inset + r
    return -(np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r)


def plate(rng):
    """A leather label sewn on the cover: a gold rim, dark blue leather, a row of stitches. A nine-patch: its stitches
    are PLATE_STITCH pixels long and its middle repeats."""
    h, w = 128, 192
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + .5
    inside = boxed(h, w, 10, 22)
    made = np.zeros((h, w, 4), np.float32)
    shade = boxed(h, w, 10, 22)
    under = np.roll(shade, 4, 0)
    made[..., 3] = .42 * step(-10, 3, under)
    grain_ = noise(rng, h, w, 14, 40)
    leather = rgb("1c2c57")[None, None] * (1 + .16 * grain_ + .12 * noise(rng, h, w, 2, 6))[..., None]
    leather = leather * (1.10 - .30 * (y / h))[..., None]
    leather = leather * (1 - .35 * step(12, 4, inside))[..., None]
    lit = np.clip((-(np.roll(inside, 1, 0) - np.roll(inside, -1, 0)) - (np.roll(inside, 1, 1) - np.roll(inside, -1, 1))) * .25 + .5, 0, 1)
    gold = mix(rgb("8a5a14"), rgb("ffe08a"), np.clip(lit + .10 * grain_, 0, 1))
    colour = np.where((inside < 5)[..., None], gold, leather)
    colour = colour * (1 - .45 * step(2.2, 0, np.abs(inside - 6)))[..., None]
    # The stitches: slanting gold threads, each in a dent.
    along = np.where(np.abs(x - w / 2) * h > np.abs(y - h / 2) * w, y, x)
    one = (along % PLATE_STITCH) / PLATE_STITCH
    line = np.abs(inside - 12.5)
    thread = step(2.4, 1.2, line) * step(.10, .20, one) * step(.78, .68, one)
    dent = step(4.5, 1.5, line) * step(.0, .16, one) * step(.90, .72, one)
    colour = colour * (1 - .45 * dent)[..., None]
    colour = mix(colour, mix(rgb("b98a34"), rgb("ffe6a2"), np.clip(.9 - line / 3 + .2 * grain_, 0, 1)), thread)
    cut = step(-.8, .8, inside)
    made[..., :3] = colour * cut[..., None]
    made[..., 3] = np.maximum(made[..., 3], cut)
    return np.clip(made, 0, 1)


PLATE_STITCH = 16


def ribbon(rng):
    """A silk bookmark, its end cut to a swallow's tail: the scroll bar's grip. A nine-patch, 24 pixels wide."""
    h, w = 128, 24
    y, x = np.mgrid[0:h, 0:w].astype(np.float32) + .5
    tail = h - 4 - 11 * (1 - np.abs(x - w / 2) / (w / 2 - 3))
    cut = step(2.4, 3.6, np.minimum(x, w - x)) * step(1.4, 2.6, y) * step(.8, -.8, y - tail)
    round_ = np.sin(np.pi * np.clip((x - 3) / (w - 6), 0, 1))
    silk = mix(rgb("0f6f74"), rgb("35b3ad"), np.clip(.25 + .75 * round_ * (1 - .35 * (x > w * .62)), 0, 1))
    silk = silk * (1 + .10 * np.sin(y * np.pi) + .07 * noise(rng, h, w, 20, 60))[..., None]
    seam = step(1.3, .5, np.abs(np.minimum(x, w - x) - 5.4)) * step(.15, .3, (y % 8) / 8) * step(.85, .7, (y % 8) / 8)
    silk = mix(silk, rgb("ffe9ae"), seam * .85)
    # Gold braid follows the swallowtail, clear of the repeating centre.
    braid = step(1.55, .6, np.abs(y - tail + 6))
    silk = mix(silk, rgb("ffdb80"), braid)
    made = np.zeros((h, w, 4), np.float32)
    shade = np.roll(cut, (2, 1), (0, 1))
    made[..., 3] = np.maximum(cut, .30 * shade)
    made[..., :3] = silk * cut[..., None]
    return np.clip(made, 0, 1)


THINGS = {"plate": (plate, 41), "ribbon": (ribbon, 42)}
TILES = {"cloth": (cloth, 31), "leaves": (leaf_shade, 32), "grain": (grain, 33)}


def main():
    out, wanted = sys.argv[1], sys.argv[2:] or [*HOMES, *TILES, *THINGS]
    os.makedirs(out, exist_ok=True)
    for name in wanted:
        if name in HOMES:
            build, seed = HOMES[name]
            path = os.path.join(out, "home_" + name)
            write_png(path + ".png", np.dstack([build(np.random.default_rng(seed)), np.full((H, W), .02, np.float32)]))
            subprocess.run(["magick", path + ".png", "-define", "webp:exact=true", "-quality", "90", path + ".webp"], check=True)
            os.remove(path + ".png")
        elif name in THINGS:
            build, seed = THINGS[name]
            write_png(os.path.join(out, name + ".png"), build(np.random.default_rng(seed)))
        else:
            build, seed = TILES[name]
            write_png(os.path.join(out, name + ".png"), np.repeat(np.clip(build(np.random.default_rng(seed)), 0, 1)[..., None], 3, 2))
        print("painted", name)


if __name__ == "__main__":
    main()
