"""Paints the pause menu's map from the pictures render_map.py took: brush strokes over them, ink round every thing,
and a pencil drawing of the same for the places that are not open yet.

    python3 scripts/game/map/paint_map.py <work folder of render_map.py> assets/game/map [island,cards,sea,clouds,papers,badges,titans,bits,gorge]

Needs numpy and ImageMagick (it writes the .webp files). About two minutes.
  island.webp        the painted island, see-through where the sea is
  island-lines.webp  red: the pencil drawing; green: how far out at sea (0 at the coast); blue: soft blots, for the edge of the paint
  sea.webp           a square of painted water that repeats: red its strokes, green how thick the paint lies, blue paper grain
  card-<place>.webp  the postcards; their see-through part is not see-through but the pencil drawing (1 = bare paper)
  cloud-<n>.webp, boat.webp, face.webp, here.webp, star.webp, puff.webp, lock.webp, dot.webp, dot-pale.webp, badges.webp (GameGyms.ORDER, side by side), titans.webp (by name, COLUMNS to a row)
  sheet.webp and friends, tag.webp and friends, frame.webp   paper, cut in nine by MapLook.paper()
  compass.webp
"""
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brush  # noqa: E402
import island as isle  # noqa: E402
from brush import blur, step  # noqa: E402

GYMS = ("first", "tide", "ember", "gale", "star")
COLUMNS = 8
ICON = 128
INK = np.array([.33, .22, .24], np.float32)
WEBP = ("-quality", "90", "-define", "webp:method=6", "-define", "webp:alpha-quality=95")


def rgb(text):
    return isle.rgb(text)


def mix(a, b, t):
    return a + (b - a) * (t[..., None] if np.ndim(t) == 2 else t)


def noise(rng, shape, turns):
    return isle.noise(rng, shape, turns)


def edges(a):
    """How sharply a picture changes from one pixel to the next."""
    out = np.zeros(a.shape[:2], np.float32)
    dx, dy = np.abs(np.diff(a, axis=1)).max(2), np.abs(np.diff(a, axis=0)).max(2)
    out[:, 1:] = np.maximum(out[:, 1:], dx)
    out[1:] = np.maximum(out[1:], dy)
    return out


def ink_lines(work, name, thick=1.0, seed=3, fold=.55):
    """The ink: a line round every thing and along its folds, pressed harder here and there like a hand's."""
    ids, face = brush.load(f"{work}/{name}-id.png"), brush.load(f"{work}/{name}-face.png")
    h, w = ids.shape[:2]
    rng = np.random.default_rng(seed)
    round_all = step(.02, .06, edges(ids))
    folds = step(.22, .55, edges(face)) * fold
    line = np.maximum(round_all, folds)
    fat = np.clip(blur(line, max(1, thick)) * (2.0 if thick <= 1 else 2.6), 0, 1)
    press = .72 + .38 * noise(rng, (h, w), h / 60) + .15 * noise(rng, (h, w), h / 14)
    return np.clip(fat * np.clip(press, .15, 1), 0, 1), round_all


def pencil(light, line, seed=8):
    """The same picture as a pencil drawing: its lines, and strokes one way where it is dark (0 paper, 1 lead)."""
    rng = np.random.default_rng(seed)
    h, w = light.shape
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    wobble = noise(rng, (h, w), h / 45) * 1.6 + noise(rng, (h, w), h / 160) * 4
    dark = np.clip(1 - blur(light, 2) * 1.35, 0, 1)
    stripes = .5 + .5 * np.sin((x * .80 + y * .60 + wobble) * 2 * np.pi / 7.0)
    across = .5 + .5 * np.sin((x * .35 - y * .94 + wobble) * 2 * np.pi / 7.5)
    hatch = step(.95, .40, stripes + (1 - dark) * .9 - .12) * step(.22, .48, dark) * .55
    hatch = np.maximum(hatch, step(.95, .40, across + (1 - dark) * .9 - .05) * step(.52, .74, dark) * .5)
    grain = .72 + .28 * np.clip(noise(rng, (h, w), h / 3.2) + .6, 0, 1)
    return np.clip(np.maximum(line * .92, hatch) * grain, 0, 1)


def far_from(mask):
    """How far every pixel is from the nearest one in `mask` (exact, one way and then the other)."""
    h, w = mask.shape
    big = 1e6
    f = np.where(mask, 0, big).astype(np.float32)
    ys = np.arange(h, dtype=np.float32)
    down = (ys[:, None] - ys[None]) ** 2
    g = np.empty_like(f)
    for j in range(w):
        g[:, j] = (down + f[None, :, j]).min(1)
    xs = np.arange(w, dtype=np.float32)
    side = (xs[:, None] - xs[None]) ** 2
    for i in range(h):
        f[i] = (side + g[i][None]).min(1)
    return np.sqrt(f)


def resize(a, w, h):
    """A picture at another size (even steps between the pixels; blurred first when it gets smaller)."""
    H, W = a.shape[:2]
    if h < H:
        a = blur(a, max(1, round(H / h * .5))) if H / h >= 2 else a
    y, x = (np.arange(h) + .5) * H / h - .5, (np.arange(w) + .5) * W / w - .5
    y, x = np.clip(y, 0, H - 1.001), np.clip(x, 0, W - 1.001)
    i, j = y.astype(int), x.astype(int)
    fy, fx = (y - i).astype(np.float32), (x - j).astype(np.float32)
    if a.ndim == 3:
        fy, fx = fy[:, None, None], fx[None, :, None]
    else:
        fy, fx = fy[:, None], fx[None]
    return (a[i][:, j] * (1 - fx) + a[i][:, j + 1] * fx) * (1 - fy) + (a[i + 1][:, j] * (1 - fx) + a[i + 1][:, j + 1] * fx) * fy


def lively(colour, much=1.12):
    grey = (colour @ np.array([.30, .59, .11], np.float32))[..., None]
    return np.clip(grey + (colour - grey) * much, 0, 1)


def paint_land(work, name, whole=None, corner=(0, 0)):
    """The land's colours, painted and inked, and what its pencil drawing needs: its raw picture, the ink and the edge of the coast.
    A part of the island: `whole` is the size of all of it, `corner` where the part lies in it (pixels)."""
    raw = brush.load(f"{work}/{name}.png")
    h, w = raw.shape[:2]
    H, W = whole or (h, w)
    big = H / 2048
    alpha = raw[..., 3]
    colour = lively(brush.spread(raw[..., :3], alpha), 1.14)
    # The towns stand in the sun: lighter, warmer walls and stronger roofs than the land round them.
    v, u = np.mgrid[corner[1]:corner[1] + h, corner[0]:corner[0] + w].astype(np.float32) / H
    for su, sv in isle.SPOTS.values():
        near = step(.115, .070, np.hypot(u - su * W / H, (v - sv + .012) * 1.2))[..., None]
        wall = step(.20, .06, colour.max(-1) - colour.min(-1))[..., None]
        sun = lively(np.clip(colour, 0, 1) ** .82, 1.34) * mix(np.ones(3, np.float32), np.array([1.10, 1.02, .90], np.float32), wall)
        green = step(.02, .10, colour[..., 1] - np.maximum(colour[..., 0], colour[..., 2]))[..., None]
        colour = mix(colour, np.clip(sun, 0, 1), near * (1 - green * .8))
    line, around = ink_lines(work, name, 1.4 * big)
    busy = blur(around, 5 * big) > .10
    sizes = [(70 * big, 22 * big, 1.3, 0), (40 * big, 12 * big, 1.3, .022), (22 * big, 7 * big, 1.4, .035), (12 * big, 4.2 * big, 1.5, .05)]
    canvas, relief = brush.paint(colour, sizes, detail=busy)
    canvas = brush.lit(canvas, relief, .30)
    coast = np.clip(blur(edges(np.repeat((alpha > .5).astype(np.float32)[..., None], 3, 2)), 1.6 * big) * 2.4, 0, 1)
    ink = np.maximum(line, coast * .8)
    return raw, canvas * mix(np.ones(3, np.float32), INK, ink * .62), ink


def pencil_lead(raw, ink, big, size, calm=1.0):
    """The pencil drawing of a part of the island, `size` (across, down) pixels big. `calm`: how much of the banks and edges it draws there."""
    alpha = raw[..., 3]
    light = (raw[..., :3] @ np.array([.30, .59, .11], np.float32)) * alpha + (1 - alpha)
    # The rivers' banks and the roads' edges are only colours: the pencil draws those too.
    r, g, b = (blur(raw[..., k], big) for k in range(3))
    wet, track = step(.10, .25, b - r) * step(.55, .7, b), step(.86, .93, r) * step(.78, .86, g) * step(.12, .24, r - b)
    drawn = np.maximum(edges(blur(wet, 2 * big)[..., None]) * 9, edges(blur(track, 1.5 * big)[..., None]) * 4) * step(.9, 1, blur(alpha, 8 * big))
    drawn = np.clip(blur(drawn, 1.2 * big) * 1.5, 0, .85) * calm
    return pencil(resize(light, *size), np.clip(resize(np.maximum(ink, drawn), *size) * 1.25, 0, 1))


def paint_gorge(work, out):
    """Lays the ground round Shellport's gorge into the island there is: painted from render_map.py's part "gorge", in the light of that
    picture (its colours are fitted to it where the two agree), and only where the same part without the gorge (--plain) differs."""
    left, top, right, bottom = isle.PATCH
    today, lines = brush.load(f"{out}/island.webp"), brush.load(f"{out}/island-lines.webp", 3)
    H, W = today.shape[:2]
    spot = np.s_[top:bottom, left:right]
    raw, canvas, ink = paint_land(work, "gorge", (H, W), (left, top))
    plain, before, _ = paint_land(work, "gorge-plain", (H, W), (left, top))
    new = np.maximum(np.abs(raw - plain).max(2) > .05, 0).astype(np.float32)
    new = step(.02, .30, blur(new, 5))
    rim = np.minimum.reduce([np.mgrid[0:bottom - top, 0:right - left][0], np.mgrid[0:bottom - top, 0:right - left][1],
                             np.mgrid[0:bottom - top, 0:right - left][0][::-1], np.mgrid[0:bottom - top, 0:right - left][1][:, ::-1]])
    new *= step(4, 24, rim.astype(np.float32))
    # The town's houses stay as they are painted.
    y, x = np.mgrid[top:bottom, left:right].astype(np.float32)
    new *= np.maximum(step(634, 644, x), step(748, 758, y) * step(604, 618, x))
    # The colours: what turns the plain part into the island's picture fits the gorge to the ground beside it.
    land = (plain[..., 3] > .99) & (today[spot][..., 3] > .99)
    soft, goal = blur(before, 3)[land], blur(today[spot][..., :3], 3)[land]
    ones = np.ones((len(soft), 1), np.float32)
    fit = np.linalg.lstsq(np.concatenate([soft, ones], 1), goal, rcond=None)[0]
    canvas = np.clip(np.dstack([canvas, np.ones(canvas.shape[:2], np.float32)]) @ fit.astype(np.float32), 0, 1)
    today[spot][..., :3] = mix(today[spot][..., :3], canvas, new)
    print("gorge", round(float(new.mean()), 3), "colours fitted within", round(float(np.abs(np.concatenate([soft, ones], 1) @ fit - goal).mean()), 3))
    brush.save(f"{out}/island.webp", today, *WEBP)
    sh, sw = lines.shape[:2]
    a, b, c, d = (round(p * s) for p, s in zip((left, top, right, bottom), (sw / W, sh / H) * 2))
    lead = pencil_lead(raw, ink, H / 2048, (c - a, d - b), step(.42, .24, blur(ink, 7)))  # No banks where the trestle and the falls have lines enough.
    lines[b:d, a:c, 0] += (lead - lines[b:d, a:c, 0]) * resize(new, c - a, d - b)
    brush.save(f"{out}/island-lines.webp", lines, "-quality", "92", "-define", "webp:method=6")


def paint_island(work, out):
    raw, canvas, ink = paint_land(work, "island")
    h, w = raw.shape[:2]
    big = h / 2048
    alpha = raw[..., 3]
    # The brush stops a little unevenly at the coast.
    rng = np.random.default_rng(2)
    rough = noise(rng, (h, w), 120)
    mask = step(.38, .62, blur(alpha, 1.5 * big) + rough * .10)
    print("island", round(float(mask.mean()), 3))
    brush.save(f"{out}/island.webp", np.dstack([canvas, mask]), *WEBP)

    sw, sh = 2048, 1365
    lead = pencil_lead(raw, ink, big, (sw, sh))
    small = resize(alpha, 512, 341) > .5
    far = far_from(small) / 341 * isle.SPAN  # In shares of v.
    far = np.clip(resize(blur(far, 1), sw, sh) / .16, 0, 1)
    blots = np.clip(.5 + .33 * noise(rng, (sh, sw), 7) + .24 * noise(rng, (sh, sw), 22) + .15 * noise(rng, (sh, sw), 70), 0, 1)
    brush.save(f"{out}/island-lines.webp", np.dstack([lead, far, blots]), "-quality", "92", "-define", "webp:method=6")


SKIES = {  # top, middle, low; clouds lit and shaded; stars
    "hearthfield": ("58aee6", "a9dcf2", "fff0c8", "fffdf4", "c3dcee", 0),
    "shellport": ("6fb9c9", "b4ddd8", "eef3d9", "fbfdf4", "b7d5d6", 0),
    "cinder-hollow": ("7ea3cf", "f3c79d", "ffe2a8", "fff0d6", "e0a98d", 0),
    "galecrest": ("4f7fc4", "9cc6e6", "ffe9a6", "fffbe8", "a3b5d8", 0),
    "starfall-summit": ("36407f", "8a7fc0", "f4bfc8", "f6e4f0", "a394cd", 1),
}


def heap(shape, rng, cx, cy, wide, tall, u, v, ratio):
    """A cloud: round tops on a nearly flat foot. How much of it is at each point, and how much light it gets."""
    cover, light = np.zeros(shape, np.float32), np.zeros(shape, np.float32)
    for k in range(9):
        t = (k + .5) / 9 * 2 - 1
        r = tall * (.62 - .34 * abs(t) ** 1.5) * rng.uniform(.8, 1.2)
        px, py = cx + t * wide * .5, cy - r * rng.uniform(.5, .95) * (1 - .5 * abs(t))
        d = np.hypot((u - px) * ratio, v - py) / r
        ball = step(1.03, .90, d)
        glow = np.clip(.62 - (v - py) / r * .5 - (u - px) * ratio / r * .32, 0, 1)
        light = np.where(ball > cover * .5, glow, light)
        cover = np.maximum(cover, ball)
    return cover * step(.014, -.008, v - cy - .010 * np.sin(u * 40 + cx * 9)), light


def paint_card(work, out, place):
    raw = brush.load(f"{work}/card-{place}.png")
    h, w = raw.shape[:2]
    rng = np.random.default_rng(sum(map(ord, place)))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = x / w, y / h
    top, middle, low, lit, shade, stars = SKIES[place]
    sky = mix(mix(rgb(top), rgb(middle), step(0, .32, v)), rgb(low), step(.25, .55, v))
    for cx, cy, cw, ct in ((.16, .20, .30, .13), (.80, .16, .36, .15), (.52, .30, .22, .07)):
        cover, light = heap((h, w), rng, cx + rng.uniform(-.05, .05), cy + rng.uniform(-.02, .04), cw, ct, u, v, w / h)
        sky = mix(sky, mix(rgb(shade), rgb(lit), step(.18, .75, light)), cover * .95)
    alpha = raw[..., 3]
    colour = lively(raw[..., :3] * alpha[..., None] + sky * (1 - alpha[..., None]), 1.12)
    # Far things go a little hazy: the top of the ground blends into the low sky.
    line, around = ink_lines(work, "card-" + place, max(1, h / 704 * 1.1), fold=.30)
    s = h / 704
    sizes = [(64 * s, 20 * s, 1.3, 0), (34 * s, 11 * s, 1.3, .02), (18 * s, 6 * s, 1.4, .03), (10 * s, 3.6 * s, 1.5, .045)]
    canvas, relief = brush.paint(colour, sizes, detail=blur(around, 3) > .08, seed=7)
    if stars:
        for _ in range(60):
            sx, sy, r = rng.uniform(0, 1), rng.uniform(0, .30), rng.uniform(.8, 2.2) * s
            here = step(r + 1, r - .6, np.hypot(x - sx * w, y - sy * h)) * (1 - alpha)
            canvas = mix(canvas, np.array([1, .97, .82], np.float32), here * .9)
    canvas = brush.lit(canvas, relief, .30) * mix(np.ones(3, np.float32), INK, line * .60)
    light = (raw[..., :3] @ np.array([.30, .59, .11], np.float32)) * alpha + (1 - alpha)
    lead = pencil(light, np.clip(line * 1.2, 0, 1))
    canvas, lead = resize(canvas, 768, 528), resize(lead, 768, 528)
    # Never quite see-through, or the colours under the darkest lead would be thrown away.
    brush.save(f"{out}/card-{place}.webp", np.dstack([canvas, 1 - lead * .9]), *WEBP)


def paint_sea(out):
    n, lap = 768, 96
    rng = np.random.default_rng(21)
    base = noise(rng, (n, n), 5) * .55 + noise(rng, (n, n), 13) * .35
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n * 2 * np.pi
    waves = np.sin(9 * y + 2.2 * np.sin(2 * x) + 1.2 * np.sin(3 * x + 1) + base * 1.5)
    tone = np.clip(.5 + base * .22 + waves * .13, 0, 1)
    whole = np.pad(tone, ((0, lap), (0, lap)), mode="wrap")
    turn = np.pad(.22 * np.cos(2 * x) + base * .25, ((0, lap), (0, lap)), mode="wrap")
    canvas, relief = brush.paint(np.repeat(whole[..., None], 3, 2), [(110, 20, 1.5, 0), (62, 11, 1.4, .02), (34, 6, 1.1, .03)], loose=.05, lay=(turn, np.ones_like(turn)))
    a = np.dstack([canvas[..., 0], np.clip(.5 + relief * .9, 0, 1)])
    t = step(0, 1, np.arange(lap) / lap)[None, :, None]
    a[:, :lap] = a[:, n:] * (1 - t) + a[:, :lap] * t
    t = t.transpose(1, 0, 2)
    a[:lap] = a[n:] * (1 - t) + a[:lap] * t
    a = a[:n, :n]
    grain = np.clip(.5 + noise(rng, (n, n), 230) * .30 + noise(rng, (n, n), 60) * .16, 0, 1)
    brush.save(f"{out}/sea.webp", np.dstack([a, grain]), "-quality", "90", "-define", "webp:method=6")


def paint_clouds(out):
    """Clouds seen from above for the open sea: heaps of round puffs, lit from the upper left like the island."""
    w, h = 420, 250
    v, u = np.mgrid[0:h, 0:w].astype(np.float32)
    for n, seed in enumerate((3, 11, 26)):
        rng = np.random.default_rng(seed)
        cover, light = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
        puffs = []
        for k in range(15):
            along = rng.uniform(-1, 1)
            r = (58 - 26 * abs(along)) * rng.uniform(.72, 1.08)
            puffs.append((w / 2 + along * (128 - 12 * n), h * .56 + rng.uniform(-30, 22) * (1.1 - abs(along)), r))
        for x, y, r in sorted(puffs, key=lambda p: p[1] - p[2] * .2):
            du, dv = (u - x) / r, (v - y) / (r * .84)
            far = np.sqrt(du * du + dv * dv)
            up = np.sqrt(np.clip(1 - far * far, 0, 1))
            shine = np.clip(.30 + .34 * up - .34 * du * .8 - .46 * dv, 0, 1)
            here = step(1.0, .93, far)
            light, cover = light + (shine - light) * here, np.maximum(cover, here)
        light = blur(light, 3)
        low = step(h * .50, h * .84, v) * .22
        shade = np.clip(light - low, 0, 1)[..., None]
        colour = mix(rgb("a9bfdc"), rgb("dfe9f3"), step(.10, .40, shade))
        colour = mix(colour, rgb("fffdf4"), step(.38, .66, shade))
        canvas, relief = brush.paint(colour, [(26, 10, 1.4, 0), (15, 6, 1.2, .02), (9, 4, 1.0, .03)], seed=30 + n, loose=.012)
        rough = noise(rng, (h, w), 6) * .10
        brush.save(f"{out}/cloud-{n + 1}.webp", np.dstack([brush.lit(canvas, relief, .22), step(.38, .66, blur(cover, 2.2) + rough)]), *WEBP)


def sheet(n, edge, corner, lip, body, under, seed, hole=0):
    """One piece of hand-cut paper `n` pixels square: a torn edge, brushed grain, a darker lower lip and a soft shadow.
    `hole`: how wide the rim is when its middle is cut out (a frame); the cut throws a shadow inward."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) + .5
    rng = np.random.default_rng(seed)
    torn = (noise(rng, (n, n), n / 7.4) * .9 + noise(rng, (n, n), n / 3.2) * .6) * (1 if n > 100 else .7)

    def cut(low, inset=0.0, round_by=corner):
        half = n / 2 - edge - inset
        dx, dy = np.abs(x - n / 2) - half + round_by, np.abs(y - n / 2 + low / 2 - (1 if low else 0)) - (half - low / 2) + round_by
        return np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - round_by
    whole, face = step(1.2, -1.2, cut(0) + torn), step(1.2, -1.2, cut(lip) + torn)
    streaks = blur(np.repeat(noise(rng, (n, n), n / 5.6)[..., None], 3, 2), 1)[..., 0]
    long = np.stack([np.interp(np.arange(n), np.arange(0, n + 8, 8), rng.normal(0, 1, n // 8 + 1)) for _ in range(n)])
    tone = 1 + .010 * streaks + .016 * blur(np.repeat(long[..., None], 3, 2).astype(np.float32), 1)[..., 0]
    colour = mix(rgb(under), rgb(body) * tone[..., None], face)
    colour = mix(colour, np.minimum(colour * 1.10 + .03, 1), step(-5, -1.5, cut(lip) + torn) * face * .55 * step(n * .75, n * .2, y))
    shadow = blur(np.roll(whole, max(2, edge // 3), 0), max(2, edge // 4)) * .34
    if hole:
        inside = step(.8, -.8, cut(0, hole, corner * .55) + torn)
        whole = whole * (1 - inside)
        shadow = np.maximum(shadow * (1 - inside), inside * step(-9, 2, cut(0, hole, corner * .55)) * .38)
    alpha = whole + shadow * (1 - whole)
    return np.dstack([mix(np.zeros((n, n, 3), np.float32) + rgb("0c1630"), colour, np.clip(whole / np.maximum(alpha, 1e-3), 0, 1)), alpha])


def paint_papers(out):
    how = ("-define", "webp:lossless=true")
    for k, (name, body, under) in enumerate((("", "fdf4dd", "d9bf8d"), ("-sun", "fcc93a", "cf8f1d"), ("-night", "26345c", "141d3a"), ("-off", "dcd6cb", "a8a196"))):
        if name != "-off":
            brush.save(f"{out}/sheet{name}.webp", sheet(192, 18, 24, 9, body, under, 5 + k), *how)
        if name != "-night":
            brush.save(f"{out}/tag{name}.webp", sheet(96, 10, 15, 5, body, under, 15 + k), *how)
    brush.save(f"{out}/frame.webp", sheet(192, 18, 28, 6, "fdf4dd", "d9bf8d", 31, hole=15), *how)


def paint_compass(out):
    """A compass rose cut from paper and painted: eight points, each half light and half dark, on a ring."""
    n = 320
    y, x = (np.mgrid[0:n, 0:n].astype(np.float32) + .5 - n / 2) / (n / 2)
    r, a = np.hypot(x, y), np.arctan2(x, -y)
    colour, alpha = np.zeros((n, n, 3), np.float32) + rgb("fdf4dd"), np.zeros((n, n), np.float32)

    def lay(shape, paint):
        nonlocal colour, alpha
        colour, alpha = mix(colour, paint, shape), np.maximum(alpha, shape)
    soft = .012
    ring = lambda low, high: step(low - soft, low + soft, r) * step(high + soft, high - soft, r)
    lay(ring(.0, .66), rgb("fdf4dd"))
    lay(ring(.585, .655), rgb("caa25c"))
    lay(ring(.50, .515), rgb("caa25c"))
    for k, (reach, wide, light, dark) in enumerate(((.62, .15, "8fb7d6", "4c7ba8"), (.97, .20, "e0574a", "a8322f"))):
        for i in range(4):
            t = i * np.pi / 2 + (np.pi / 4 if k == 0 else 0)
            u, v = x * np.cos(t) + y * np.sin(t), x * np.sin(t) - y * np.cos(t)
            tip = np.where(v < wide, v / wide, (reach - v) / (reach - wide)) * wide * .72
            here = step(-soft, soft, tip - np.abs(u)) * step(0, soft, v)
            edge = step(-soft - .022, soft - .022, tip - np.abs(u)) * step(-.02, soft - .02, v)
            lay(edge, INK)
            shades = (light, dark) if k == 1 and i == 0 or k == 0 else ("f6e6bd", "b98f4e")
            lay(here, np.where((u < 0)[..., None], rgb(shades[0]), rgb(shades[1])))
    lay(step(.085, .06, r), INK)
    lay(step(.060, .035, r), rgb("fcc93a"))
    canvas, relief = brush.paint(brush.spread(colour, alpha), [(26, 8, 1.5, 0), (14, 4.5, 1.5, .02)], loose=.02)
    mask = step(.4, .6, alpha)
    brush.save(f"{out}/compass.webp", resize(np.dstack([brush.lit(canvas, relief, .3), blur(mask, 1)]), 256, 256), *WEBP)


def cut_out(path, size, soft=0):
    a = brush.load(path)
    a[..., :3] = brush.spread(a[..., :3], a[..., 3], 24)
    return np.clip(resize(a, size, size), 0, 1)


def paint_badges(work, out):
    size = 192
    row = [cut_out(f"{work}/badge-{g}.png", size) for g in GYMS]
    for a in row:
        a[..., :3] = np.clip(lively(a[..., :3], 1.15) * 1.12, 0, 1)
    # The second row: the same in weathered stone, for a badge not won yet.
    stone = []
    for a in row:
        grey = a[..., :3] @ np.array([.30, .59, .11], np.float32)
        grey = np.clip(.40 + (grey - .45) * .62 + .05 * noise(np.random.default_rng(6), (size, size), 30), 0, 1)
        stone.append(np.dstack([grey[..., None] * np.array([1.02, 1.0, 1.06], np.float32), a[..., 3]]))
    brush.save(f"{out}/badges.webp", np.concatenate([np.concatenate(row, 1), np.concatenate(stone, 1)], 0), *WEBP)


def paint_titans(work, out):
    """The titans of the work folder on their sheet. The others stay as they are, and a new one comes after the last: the list is MapLook.TITANS."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "map_look.gd")) as f:
        names = re.findall(r'"(\w+)"', re.search(r"const TITANS: Array\[String\] = \[(.*?)\]", f.read(), re.S).group(1))
    before = brush.load(f"{out}/titans.webp") if os.path.exists(f"{out}/titans.webp") else None
    known = len(names)
    ours = sorted(f[6:-4] for f in os.listdir(work) if f.startswith("titan-") and f.endswith(".png"))
    names += [name for name in ours if name not in names]
    rows = -(-len(names) // COLUMNS)
    sheet = np.zeros((rows * ICON, COLUMNS * ICON, 4), np.float32)
    for k, name in enumerate(names):
        r, c = divmod(k, COLUMNS)
        spot = np.s_[r * ICON:(r + 1) * ICON, c * ICON:(c + 1) * ICON]
        if name in ours:
            a = cut_out(f"{work}/titan-{name}.png", ICON)
            a[..., :3] = lively(a[..., :3], 1.08)
            sheet[spot] = a
        elif before is not None and k < known:
            sheet[spot] = before[spot]
    brush.save(f"{out}/titans.webp", sheet, *WEBP)
    print("MapLook.TITANS:", '["' + '", "'.join(names) + '"]')


def paint_bits(work, out):
    raw = brush.load(f"{work}/boat.png")
    colour = brush.spread(raw[..., :3], raw[..., 3], 30)
    canvas, relief = brush.paint(colour, [(26, 9, 1.4, 0), (14, 5, 1.4, .03)], loose=.02)
    line, _ = ink_lines(work, "boat", 1)
    canvas = brush.lit(canvas, relief, .25) * mix(np.ones(3, np.float32), INK, line * .6)
    brush.save(f"{out}/boat.webp", resize(np.dstack([canvas, step(.3, .7, blur(raw[..., 3], 1))]), 192, 192), *WEBP)
    paint_marks(work, out)


def disc(n, x, y, r, soft=1.5):
    """A round spot in an n by n picture: 1 inside, 0 outside."""
    v, u = np.mgrid[0:n, 0:n].astype(np.float32) + .5
    return step(r + soft, r - soft, np.hypot(u - x, v - y))


def over(under, colour, much):
    """Lays a colour (or a picture) over an RGBA picture where `much` says."""
    alpha = much + under[..., 3] * (1 - much)
    top = np.asarray(colour, np.float32) * np.ones(under.shape[:2] + (3,), np.float32)
    mixed = (top * much[..., None] + under[..., :3] * (under[..., 3] * (1 - much))[..., None]) / np.maximum(alpha, 1e-4)[..., None]
    return np.dstack([mixed, alpha])


def paint_marks(work, out):
    """The tamer's face in a round frame (face), the same on a pin (here), the goal's star, a closed place's lock and a puff of smoke:
    drawn big and brought down, so their edges are smooth."""
    n = 768
    v, u = np.mgrid[0:n, 0:n].astype(np.float32) + .5
    none = np.zeros((n, n, 4), np.float32)
    raw = brush.load(f"{work}/tamer.png")
    raw[..., :3] = brush.spread(raw[..., :3], raw[..., 3], 24)
    side = raw.shape[0]
    a, b, w = int(side * .015), 0, int(side * .97)  # The head, chin and collar.
    head = resize(raw[b:b + w, a:a + w], n, n)
    # Sunlit: the shade lifted, a warm light and rosy cheeks.
    tone = np.clip(head[..., :3], 0, 1) ** .70 * rgb("fff0d2") * 1.14
    skin = step(.05, .16, tone[..., 0] - tone[..., 2]) * step(.42, .60, tone[..., 1]) * step(.60, .40, tone[..., 0] - tone[..., 1])
    for x, y in ((.46, .71), (.76, .67)):
        glow = np.exp(-(((u / n - x) / .055) ** 2 + ((v / n - y) / .042) ** 2)) * skin * .42
        tone = mix(tone, rgb("f58f7c"), glow[..., None])
    tone = np.clip(lively(tone, 1.22), 0, 1)

    def round_face(base, x, y, r):
        base = over(base, rgb("fffaf0"), disc(n, x, y, r))
        inner = r * .885
        sky = mix(rgb("8fd4f0"), rgb("d9f2f8"), np.clip((v - y + inner) / (2 * inner), 0, 1)[..., None])
        base = over(base, sky, disc(n, x, y, inner))
        k = n / (2 * inner)
        at = np.clip(((v - y + inner) * k).astype(int), 0, n - 1), np.clip(((u - x + inner) * k).astype(int), 0, n - 1)
        base = over(base, tone[at], np.clip(head[..., 3], 0, 1)[at] * disc(n, x, y, inner))
        return over(base, rgb("2a2140"), disc(n, x, y, inner + 5, 4) * (1 - disc(n, x, y, inner - 3, 4)) * .5)

    face = over(none, rgb("3b2a33"), disc(n, n / 2, n / 2, n * .485))
    brush.save(f"{out}/face.webp", resize(round_face(face, n / 2, n / 2, n * .455), 192, 192), *WEBP)

    # The pin: a round top that narrows to a point.
    x, y, r = n / 2, n * .375, n * .335
    def drop(grow):
        foot = n * .95 + grow * 1.6
        lean = np.arcsin((r + grow) / (foot - y))
        sides = (np.abs(u - x) * np.cos(lean) - (foot - v) * np.sin(lean))
        return np.maximum(disc(n, x, y, r + grow), step(2, -2, sides) * (v > y + (r + grow) * np.sin(lean)))
    pin = over(none, rgb("3b2a33"), blur(drop(16), 1.5))
    red = mix(rgb("f0604a"), rgb("c63a33"), step(-.6, .9, (v - y) / r + (u - x) / r * .5)[..., None])
    pin = over(pin, red, blur(drop(0), 1.5))
    brush.save(f"{out}/here.webp", resize(round_face(pin, x, y, r * .86), 256, 256), *WEBP)

    def star(radius, up=0.0):
        turn = np.arctan2(u - n / 2, -(v - n / 2 - up)) % (2 * np.pi / 5)
        turn = np.minimum(turn, 2 * np.pi / 5 - turn)
        far = np.hypot(u - n / 2, v - n / 2 - up)
        inner = radius * .56
        ax, ay, bx, by = 0.0, radius, inner * np.sin(np.pi / 5), inner * np.cos(np.pi / 5)
        px, py = far * np.sin(turn), far * np.cos(turn)
        return -((bx - ax) * (py - ay) - (by - ay) * (px - ax)) / np.hypot(bx - ax, by - ay)
    edge = star(n * .40)
    mark = over(none, rgb("0c1630"), blur(step(-34, -10, star(n * .40, 14)) * .45, 6))
    mark = over(mark, rgb("3b2a33"), step(-30, -26, edge))
    gold = mix(rgb("ffdc5a"), rgb("f3a81f"), step(-.25, .35, (v - n / 2) / n + (u - n / 2) / n * .4)[..., None])
    mark = over(mark, gold, step(4, 8, edge))
    mark = over(mark, rgb("fff0b0"), step(0, 40, star(n * .27, -10)) * .75)
    brush.save(f"{out}/star.webp", resize(mark, 192, 192), *WEBP)

    # The road's dots: gold, and pale for a road that is not open.
    for name, top, low in (("dot", "ffe06a", "f2ab22"), ("dot-pale", "fffaf0", "e2d6c2")):
        dot = over(none, rgb("0c1630"), blur(disc(n, n / 2, n * .54, n * .40), 10) * .45)
        dot = over(dot, rgb("3b2a33"), disc(n, n / 2, n * .49, n * .42))
        dot = over(dot, mix(rgb(top), rgb(low), step(.30, .75, v / n)), disc(n, n / 2, n * .49, n * .33))
        brush.save(f"{out}/{name}.webp", resize(dot, 64, 64), *WEBP)

    # A closed place's lock: a chunky round-shouldered body and a thick shackle, brushed like the badges.
    def box(cx, cy, w, h, r, grow=0.0):
        a, b = np.abs(u - cx) - w / 2 + r, np.abs(v - cy) - h / 2 + r
        return step(2, -2, np.hypot(np.maximum(a, 0), np.maximum(b, 0)) + np.minimum(np.maximum(a, b), 0) - r - grow)
    def shackle(grow):
        cy, r, thick = n * .36, n * .165, n * .056 + grow
        ring = np.where(v < cy, np.abs(np.hypot(u - n / 2, v - cy) - r), np.abs(np.abs(u - n / 2) - r))
        return step(2, -2, ring - thick) * (v < n * .60)
    low, wide = n * .63, n * .60
    lock = over(none, rgb("0c1630"), blur(box(n / 2, low + 22, wide, n * .44, n * .12, 14), 16) * .45)
    lock = over(lock, rgb("3b2a33"), np.maximum(shackle(24), box(n / 2, low, wide, n * .44, n * .13, 24)))
    steel = mix(rgb("f4f1f2"), rgb("9a96ad"), step(-.20, .22, (u - n / 2) / n + (v - n * .36) / n * .5)[..., None])
    lock = over(lock, steel, shackle(0))
    lock = over(lock, rgb("ffffff"), blur(step(3, -3, np.abs(np.hypot(u - n / 2, v - n * .36) - n * .180) - 9) * (v < n * .34) * (u < n * .52), 4) * .8)
    gold = mix(rgb("ffd968"), rgb("dd8f26"), step(-.22, .30, (v - low) / n + (u - n / 2) / n * .45)[..., None])
    lock = over(lock, gold, box(n / 2, low, wide, n * .44, n * .13))
    lock = over(lock, rgb("fff2b8"), blur(box(n * .47, low - n * .155, n * .40, n * .045, n * .022), 5) * .85)
    lock = over(lock, rgb("b56a1c"), blur(box(n / 2, low + n * .185, n * .46, n * .03, n * .015), 9) * .55)
    lock = over(lock, rgb("3b2a33"), np.maximum(disc(n, n / 2, low - n * .02, n * .062), box(n / 2, low + n * .07, n * .052, n * .15, n * .026)))
    grain, relief = brush.paint(np.clip(lock[..., :3], 0, 1), [(34, 15, 1.4, 0), (18, 8, 1.2, .02)], seed=91, loose=.015)
    body = np.minimum(np.maximum(shackle(-8), box(n / 2, low, wide, n * .44, n * .13, -8)), 1 - blur(disc(n, n / 2, low + n * .02, n * .13), 8))
    lock[..., :3] = mix(lock[..., :3], brush.lit(grain, relief, .28), (body * .7)[..., None])
    brush.save(f"{out}/lock.webp", resize(lock, 160, 160), *WEBP)

    # Smoke: one soft breath, thick in the middle, thinning unevenly to nothing; many of them make the plume.
    m = 256
    v, u = np.mgrid[0:m, 0:m].astype(np.float32) + .5
    rng = np.random.default_rng(77)
    cover, light = np.zeros((m, m), np.float32), np.zeros((m, m), np.float32)
    for px, py, pr in ((104, 142, 74), (158, 146, 66), (130, 104, 70), (88, 108, 52), (172, 110, 50)):
        du, dv = (u - px) / pr, (v - py) / pr
        ball = step(1.0, .15, np.hypot(du, dv))
        light = light + (np.clip(.62 - .26 * du - .34 * dv, 0, 1) - light) * ball
        cover = np.maximum(cover, ball)
    canvas, relief = brush.paint(mix(rgb("d8cfd2"), rgb("fffaf0"), step(.20, .75, blur(light, 10))), [(26, 11, 1.4, 0), (15, 7, 1.2, .03)], seed=78, loose=.02)
    round_off = step(1.0, .55, np.hypot(u - m / 2, v - m / 2) / (m / 2))
    soft = step(.12, 1.0, blur(cover, 9) + noise(rng, (m, m), 7) * .16) * round_off
    brush.save(f"{out}/puff.webp", resize(np.dstack([brush.lit(canvas, relief, .2), soft]), 128, 128), *WEBP)


def main():
    work, out = sys.argv[1], sys.argv[2]
    what = sys.argv[3].split(",") if len(sys.argv) > 3 else ["island", "cards", "sea", "clouds", "papers", "compass", "badges", "titans", "bits"]
    os.makedirs(out, exist_ok=True)
    if "sea" in what:
        paint_sea(out)
    if "clouds" in what:
        paint_clouds(out)
    if "papers" in what:
        paint_papers(out)
    if "compass" in what:
        paint_compass(out)
    if "island" in what:
        paint_island(work, out)
    if "gorge" in what:
        paint_gorge(work, out)
    if "cards" in what:
        for place in SKIES:
            paint_card(work, out, place)
    if "badges" in what:
        paint_badges(work, out)
    if "titans" in what:
        paint_titans(work, out)
    if "bits" in what:
        paint_bits(work, out)


if __name__ == "__main__":
    main()
