"""The island on the pause menu's map, as numbers: its coast, mountains, rivers, roads and the colours of its
ground. render_map.py builds the small model from it in Blender; `python3 scripts/game/map/island.py out.png`
draws a quick shaded look at the ground alone (numpy and ImageMagick).

Everything is in the map's own shares: u across and v down, 0 to 1, the same numbers as GamePlaces' "map" spots.
The picture is 3 wide to 2 tall, so distances are measured in (u * ASPECT, v). It reaches MARGIN past 0 and 1 on
every side, for the shoals round the coast.
"""
import subprocess
import sys

import numpy as np

ASPECT = 1.5
MARGIN = 0.07
SPAN = 1 + 2 * MARGIN

# GamePlaces.PLACES: where each place sits on the map.
SPOTS = {
    "hearthfield": (0.22, 0.72), "shellport": (0.12, 0.34), "cinder-hollow": (0.52, 0.50),
    "galecrest": (0.80, 0.70), "starfall-summit": (0.72, 0.18),
}
# The picture looks down at the island at TILT degrees, so what stands high is drawn further up it: a town's ground
# lies this much lower down, and its middle is then drawn just where its spot says.
TILT = 50.0
RISE = float(np.cos(np.radians(TILT)))


# The pixels of the whole picture (3072 by 2048) that are painted again round Shellport's gorge: left, top, right, bottom.
PATCH = (500, 430, 1040, 960)


def patch_shares():
    left, top, right, bottom = PATCH
    return left / 3072 * SPAN - MARGIN, top / 2048 * SPAN - MARGIN, right / 3072 * SPAN - MARGIN, bottom / 2048 * SPAN - MARGIN


def ground_spot(name):
    u, v = SPOTS[name]
    return u, v + SITE[name][0] * RISE


# How high each town's shelf stands, and how wide it is.
SITE = {
    "hearthfield": (0.012, 0.075), "shellport": (0.008, 0.060), "cinder-hollow": (0.016, 0.070),
    "galecrest": (0.014, 0.080), "starfall-summit": (0.075, 0.062),
}
COAST = [
    (0.030, 0.36), (0.045, 0.24), (0.11, 0.165), (0.185, 0.19), (0.25, 0.125), (0.34, 0.085), (0.42, 0.12), (0.475, 0.15),
    (0.54, 0.075), (0.63, 0.02), (0.75, 0.005), (0.87, 0.05), (0.925, 0.15), (0.885, 0.26), (0.915, 0.35), (0.97, 0.45),
    (0.955, 0.575), (0.99, 0.69), (0.945, 0.81), (0.85, 0.875), (0.765, 0.85), (0.69, 0.915), (0.59, 0.945), (0.525, 0.875),
    (0.465, 0.80), (0.415, 0.885), (0.36, 0.95), (0.25, 0.965), (0.14, 0.94), (0.06, 0.85), (0.045, 0.73), (0.085, 0.625),
    (0.06, 0.53), (0.005, 0.455),
]
# Small islands: middle and size.
ISLETS = [(0.115, 0.045, 0.030), (0.165, 0.075, 0.016), (0.985, 0.90, 0.026), (0.93, 0.945, 0.015), (0.47, 0.965, 0.018), (0.995, 0.30, 0.020)]
# Mountain chains: their crest, how high and how wide, and how rugged.
CHAINS = [
    ([(0.55, 0.115), (0.64, 0.075), (0.735, 0.065), (0.83, 0.10), (0.865, 0.18)], 0.150, 0.070, 0.55),
    ([(0.865, 0.18), (0.86, 0.29), (0.79, 0.345), (0.70, 0.345)], 0.080, 0.060, 0.55),
    ([(0.40, 0.445), (0.47, 0.385), (0.555, 0.345), (0.635, 0.33)], 0.100, 0.042, 0.45),
    ([(0.37, 0.355), (0.44, 0.31), (0.52, 0.275)], 0.068, 0.034, 0.35),
    ([(0.615, 0.77), (0.665, 0.70), (0.70, 0.60), (0.745, 0.52)], 0.078, 0.036, 0.40),
    ([(0.80, 0.50), (0.86, 0.455), (0.915, 0.47)], 0.066, 0.036, 0.30),
    ([(0.12, 0.875), (0.20, 0.905), (0.29, 0.885)], 0.072, 0.040, 0.30),
    ([(0.235, 0.24), (0.265, 0.30), (0.25, 0.36)], 0.064, 0.034, 0.40),
]
# Rivers from the hills to the sea, and how wide they get.
RIVERS = {
    "tide": ([(0.63, 0.225), (0.555, 0.24), (0.48, 0.225), (0.40, 0.235), (0.335, 0.30), (0.29, 0.385), (0.215, 0.415), (0.15, 0.405),
             (0.095, 0.43), (0.03, 0.44), (-0.02, 0.45)], 0.006, 0.013),
    "ember": ([(0.655, 0.425), (0.605, 0.435), (0.575, 0.49), (0.555, 0.565), (0.495, 0.60), (0.445, 0.655), (0.455, 0.72), (0.468, 0.80), (0.47, 0.86)], 0.008, 0.014),
}
LAKES = [(0.685, 0.42, 0.036, 0.024), (0.345, 0.455, 0.024, 0.016)]
ROADS = [
    [(0.22, 0.72), (0.175, 0.635), (0.185, 0.545), (0.16, 0.47), (0.135, 0.405), (0.12, 0.345)],
    [(0.12, 0.345), (0.165, 0.27), (0.225, 0.20), (0.30, 0.165), (0.385, 0.18), (0.47, 0.19), (0.545, 0.185), (0.62, 0.205), (0.675, 0.235), (0.72, 0.228)],
    [(0.22, 0.72), (0.29, 0.69), (0.325, 0.61), (0.385, 0.545), (0.45, 0.545), (0.52, 0.50)],
    [(0.52, 0.50), (0.57, 0.535), (0.615, 0.60), (0.645, 0.665), (0.715, 0.735), (0.80, 0.70)],
    [(0.80, 0.70), (0.855, 0.735), (0.91, 0.72), (0.965, 0.70)],
]


# Shellport's gorge, cut into the hill beside the town (the game's own models stand in it, see render_map.py): the middle of its back
# wall, and how large one metre of the town is here (map units across, deep and up; TALL of them are one whole v). Its falls come down
# FALLS metres from there (across, south) into a pool, and a brook runs from it to the river; a trail leads in from the town.
GORGE = (0.216, 0.288)
METRE = (0.052, 0.0317, 0.088)
FALLS = (-8.0, 11.0)
FLOOR = 0.012
BROOK = [(0.2021, 0.3030), (0.2025, 0.322), (0.1985, 0.345), (0.2015, 0.372), (0.195, 0.395), (0.194, 0.416)]
TRAIL = [(0.153, 0.358), (0.166, 0.362), (0.188, 0.358), (0.211, 0.344), (0.2165, 0.322)]
UNITS = 20.0  # render_map.py's TALL

# Farm fields: middle, half width and height, turn, how many strips, and their colours.
FIELDS = [
    ((0.325, 0.80), (0.050, 0.030), -.25, 5, ("e3c65a", "8fb949", "c9d36a", "6f9f3e", "e7b651")),
    ((0.115, 0.755), (0.026, 0.034), .20, 4, ("d9cf6c", "7fae45", "e6bd5c", "9cc255")),
    ((0.90, 0.60), (0.030, 0.030), .15, 4, ("eed27a", "b5bf52", "e0b557", "93ad45")),
    ((0.655, 0.835), (0.045, 0.026), .18, 5, ("d99a45", "b9b34e", "e8c566", "a87c39", "c8c662")),
    ((0.235, 0.47), (0.026, 0.026), -.30, 4, ("a8cb68", "d8d177", "7fb06a", "c2d47c")),
]


def rgb(text):
    return np.array([int(text[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    return a + (b - a) * (t[..., None] if t.ndim == 2 else t)


def curve(points, closed=False, fine=14):
    """A smooth line through the points (Catmull-Rom)."""
    p = np.array(points, np.float32)
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (p[(i + k) % n] if closed else p[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2))
        t = np.arange(fine)[:, None] / fine
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - 3 * c + d - a) * t ** 3))
    if not closed:
        out.append(p[-1:])
    return np.concatenate(out).astype(np.float32)


def noise(rng, shape, turns):
    """Soft noise, about -1 to 1, with `turns` bumps down the picture."""
    h, w = shape
    fy, fx = np.fft.fftfreq(h)[:, None] * h, np.fft.fftfreq(w)[None] * w
    turn = np.hypot(fx, fy)
    keep = np.exp(-((turn - turns) / (turns * .45 + .5)) ** 2)
    made = np.fft.ifft2(np.fft.fft2(rng.standard_normal((h, w))) * keep).real
    return (made / (made.std() * 2.2)).astype(np.float32)


def to_line(x, y, line, taper=None):
    """Distance of every point to a line of points (already scaled), and how far along it (0 to 1) the nearest bit is."""
    best = np.full(x.shape, 9., np.float32)
    along = np.zeros(x.shape, np.float32)
    for i in range(len(line) - 1):
        a, b = line[i], line[i + 1]
        d = b - a
        t = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / max(float(d @ d), 1e-9), 0, 1)
        r = np.hypot(x - a[0] - t * d[0], y - a[1] - t * d[1])
        near = r < best
        best = np.where(near, r, best)
        along = np.where(near, (i + t) / (len(line) - 1), along)
    return best, along


def scaled(line):
    return line * np.array([ASPECT, 1], np.float32)


class Island:
    """The ground on a grid of `size` by `size` points over the whole picture (u and v from -MARGIN to 1 + MARGIN)."""

    def __init__(self, size=760, seed=11, gorge=True):
        rng = np.random.default_rng(seed)
        self.size = size
        t = np.linspace(-MARGIN, 1 + MARGIN, size, dtype=np.float32)
        self.u, self.v = np.meshgrid(t, t)
        n = (size, size)
        self.big, self.mid, self.fine, self.grain = (noise(rng, n, k) for k in (5, 14, 38, 90))
        wx = self.u * ASPECT + self.mid * .008 + self.fine * .0035
        wy = self.v + np.roll(self.mid, 91, 0) * .008 + np.roll(self.fine, 57, 1) * .0035
        x, y = self.u * ASPECT, self.v

        # How far inside the coast each point is (below 0: in the sea).
        coast = scaled(curve(COAST, True))
        far, _ = to_line(wx, wy, np.concatenate([coast, coast[:1]]))
        inside = np.zeros(n, bool)
        for a, b in zip(coast, np.roll(coast, -1, 0)):
            over = (a[1] > wy) != (b[1] > wy)
            with np.errstate(divide="ignore", invalid="ignore"):
                inside ^= over & (wx < (b[0] - a[0]) * (wy - a[1]) / (b[1] - a[1]) + a[0])
        land = np.where(inside, far, -far)
        for cu, cv, r in ISLETS:
            land = np.maximum(land, r - np.hypot(wx - cu * ASPECT, (wy - cv) * 1.25))
        self.land = land

        self.river = np.full(n, 9., np.float32)
        for line, thin, wide in RIVERS.values():
            r, along = to_line(wx, wy, scaled(curve(line)))
            self.river = np.minimum(self.river, r - (thin + (wide - thin) * along))
        for cu, cv, rx, ry in LAKES:
            r = np.hypot((wx - cu * ASPECT) / (rx * ASPECT), (wy - cv) / ry)
            self.river = np.minimum(self.river, (r - 1) * ry)
        self.road = np.full(n, 9., np.float32)
        for line in ROADS:
            self.road = np.minimum(self.road, to_line(x + self.fine * .0022, y + np.roll(self.fine, 33, 0) * .0022, scaled(curve(line)))[0])

        # Heights: a soft plain, the chains with ribs down their sides, a shelf for each town.
        high = .014 + .008 * self.big + .003 * self.mid
        self.mount = np.zeros(n, np.float32)
        for line, tall, wide, rough in CHAINS:
            r, along = to_line(x + self.mid * .012, y + np.roll(self.mid, 40, 1) * .012, scaled(curve(line)))
            ends = step(0, .16, along) * step(1, .84, along) * .5 + .5
            shape = np.exp(-(r / wide) ** 2 * 1.4) * ends
            ribs = 1 - np.abs(np.sin(along * 34 + self.mid * 1.8 + self.fine * .7))
            peaks = .84 + .22 * np.sin(along * 17 + tall * 90) + .12 * self.mid
            up = tall * shape * (peaks - rough * .55 * ribs * step(.02, .9, r / wide))
            high = np.maximum(high, up) + .25 * np.minimum(high, np.maximum(up, 0))
            self.mount = np.maximum(self.mount, np.maximum(up, 0))
        self.site = np.zeros(n, np.float32)
        self.near = {}
        for name in SPOTS:
            cu, cv = ground_spot(name)
            tall, wide = SITE[name]
            r = np.hypot(x - cu * ASPECT, (y - cv) * 1.15)
            flat = step(wide * 1.7, wide * .9, r)
            high = high * (1 - flat) + tall * flat
            self.near[name] = r
            self.site = np.maximum(self.site, flat)
        near_road = step(.03, .008, self.road)
        high = high * (1 - near_road * .35) + np.minimum(high, .05) * near_road * .35
        # Beaches run down into the water; on the north-east the rock stands higher.
        rise = step(-.004, .040, land)
        cliff = step(.55, .8, self.u) * step(.42, .2, self.v)
        rise = rise * (1 - cliff) + step(-.002, .013, land) * cliff
        high = high * rise + .0022 * step(-.004, .01, land)
        water = step(.010, -.001, self.river)
        self.wet = step(.0012, -.0008, self.river)
        high = high * (1 - water * .9) + water * np.minimum(high, .006) * .5
        self.brook, self.trail, self.in_gorge = np.full(n, 9., np.float32), np.full(n, 9., np.float32), np.zeros(n, bool)
        if gorge:
            high = self._gorge(high, x, y)
        self.high = np.where(land > -.006, high, -.02).astype(np.float32)
        self.beach = step(.017, .007, land + self.mid * .003) * (1 - cliff * .85)
        self._paint(cliff)

    def _gorge(self, high, x, y):
        """The gorge's flat floor, the hill round its walls, its pool and brook, and the trail to it."""
        across = (self.u - GORGE[0]) * ASPECT * UNITS / METRE[0]  # metres from its middle
        south = (self.v - GORGE[1]) * UNITS / np.sin(np.radians(TILT)) / METRE[1]  # metres from its back wall
        wall = 10.0 * METRE[2] / UNITS
        inside = step(24.5, 22.5, np.abs(across)) * step(-1.0, 1.5, south) * step(66, 46, south)
        high = high * (1 - inside) + FLOOR * inside
        aside = np.maximum(np.abs(across) - 23.0, 0) * METRE[0]
        behind = np.maximum(1.0 - south, 0) * METRE[1]
        reach = np.where(across < 0, .50, .95)
        hill = step(1, 0, np.hypot(aside / reach, behind / .85)) * step(58, 38, south) * (1 - inside)
        high = high + np.maximum(FLOOR + wall * .96 + self.fine * .0015 - high, 0) * hill
        line, along = to_line(x + self.fine * .002, y + np.roll(self.fine, 21, 1) * .002, scaled(curve(BROOK)))
        self.brook = line - (.0036 + .0016 * along)
        pool = np.hypot((across - FALLS[0]) * METRE[0], (south - FALLS[1] - 5.5) * METRE[1]) / UNITS
        self.brook = np.minimum(self.brook, pool - .0105)
        self.trail = to_line(x + self.fine * .0022, y + np.roll(self.fine, 33, 0) * .0022, scaled(curve(TRAIL)))[0]
        self.in_gorge = (np.abs(across) < 27) & (south > -4) & (south < 56) | (np.abs(across) < 21) & (south > 0) & (south < 74)
        return high

    def share(self, *names, wide=.33):
        """How much each point belongs to a place, by its distance to all of them (softly, uneven like a brushed edge)."""
        keys = list(SPOTS)
        pull = np.stack([np.exp(-(self.near[k] + self.big * .02 + self.mid * .012) / wide * 9) for k in keys])
        pull /= pull.sum(0)
        return [pull[keys.index(n)] for n in names]

    def _paint(self, cliff):
        jc, el, kp, br, rm = self.share(*SPOTS)
        self.shares = dict(zip(SPOTS, (jc, el, kp, br, rm)))
        tone = np.clip(.5 + self.big * .30 + self.mid * .22 + self.fine * .10, 0, 1)
        looks = (  # deep, light, dry: the grass round each place
            (jc, "5f9c3c", "a5cf55", "d3d873"), (el, "3f8c62", "83bf7e", "b6d18c"), (kp, "9a8a38", "d3b352", "ecc874"),
            (br, "7c9a35", "bccb55", "e6d779"), (rm, "5e7f6c", "95a978", "c3bf97"))
        grass = np.zeros((*self.u.shape, 3), np.float32)
        for share, deep, light, dry in looks:
            col = mix(mix(rgb(deep), rgb(light), step(.15, .75, tone)), rgb(dry), step(.72, 1.0, tone) * .75)
            grass += col * share[..., None]
        # Higher up: woods, then bare grassy tops (the Starfall Summit's balds) or warm rock.
        lift = step(.022, .060, self.mount)
        wood = rgb("3f7350") * (jc + el * 1.05)[..., None] + rgb("b0622c") * kp[..., None] + rgb("6f8a3a") * br[..., None] + rgb("5a7f6a") * rm[..., None]
        grass = mix(grass, wood, lift * (.55 + .25 * tone))
        bald = step(.085, .125, self.mount + self.mid * .008) * rm
        grass = mix(grass, mix(rgb("a9b86f"), rgb("dccf9a"), tone), bald * .9)
        pink = step(.25, .75, self.fine + self.grain * .35 + .25 * self.mid) * step(.45, .8, rm) * step(.02, .05, self.mount)
        grass = mix(grass, rgb("d877a6"), pink * .55)
        dy, dx = np.gradient(self.high, SPAN / self.size)
        self.steep = np.hypot(dx / ASPECT, dy)
        rock = step(1.5, 2.8, self.steep + self.fine * .25) * step(.02, .05, self.high)
        grass = mix(grass, mix(rgb("8d8378"), rgb("b9ab97"), tone), rock * .55)
        sand = mix(rgb("e9cf93"), rgb("f7e7b9"), tone)
        grass = mix(grass, sand, self.beach)
        for (cu, cv), (hw, hh), angle, strips, colours in FIELDS:
            fx, fy = (self.u - cu) * ASPECT, self.v - cv
            a, b = fx * np.cos(angle) + fy * np.sin(angle), -fx * np.sin(angle) + fy * np.cos(angle)
            a, b = a / (hw * ASPECT) + self.mid * .05, b / hh + np.roll(self.mid, 70, 0) * .05
            here = step(1.0, .94, np.abs(a)) * step(1.0, .92, np.abs(b)) * step(.010, .016, self.road) * step(.004, .010, self.river) * step(.02, .03, self.land)
            strip = np.clip(((a + 1) / 2 * strips).astype(int), 0, strips - 1)
            split = np.where(b > .1 * np.sin(strip * 2.3), 1, 0)
            pick = np.stack([rgb(c) for c in colours])[(strip * 2 + split * 3 + strip // 2) % len(colours)]
            rows = .5 + .5 * np.sin(np.where((strip + split) % 2 == 0, b * hh, a * hw * ASPECT) * 2 * np.pi / .0065)
            hedge = np.minimum(np.abs((a + 1) / 2 * strips % 1 - .5) * -2 + 1, np.abs(b - .1 * np.sin(strip * 2.3)) * 4)
            grass = mix(grass, mix(pick * (.86 + .18 * rows[..., None]), rgb("5d7f36"), step(.09, .03, hedge) * .7), here)
        bank = step(.0075, .001, self.river)
        grass = mix(grass, rgb("d9c58d"), bank * .55 * (1 - self.beach))
        # Roads: a pale track with a darker edge, broader by the towns.
        broad = .0048 + .0012 * self.site
        edge = step(broad + .0036, broad + .0012, self.road)
        track = step(broad + .0008, broad - .0012, self.road)
        dry = 1 - self.wet
        grass = mix(grass, rgb("8e6a3e"), edge * .55 * dry)
        grass = mix(grass, rgb("f6e2b0"), track * dry)
        # The gorge's trail and its brook, paler where the falls come down.
        grass = mix(grass, rgb("8e6a3e"), step(.0052, .0034, self.trail) * .45)
        grass = mix(grass, rgb("f0dba8"), step(.0036, .0020, self.trail))
        grass = mix(grass, rgb("cfc3a0"), step(.0060, .0010, self.brook) * .75)
        grass = mix(grass, mix(rgb("4ba6cf"), rgb("9adbe6"), step(-.005, .001, self.brook) * .6 + .2 * tone), step(.0010, -.0008, self.brook))
        water = mix(rgb("4ba6cf"), rgb("8fd3df"), step(-.006, .001, self.river) * .7 + .2 * tone)
        self.colour = np.clip(mix(grass, water, self.wet), 0, 1)

    def at(self, u, v, what=None):
        """The height (or another of the grid's numbers) at one spot."""
        what = self.high if what is None else what
        s = (self.size - 1) / SPAN
        i = min(max((v + MARGIN) * s, 0), self.size - 1.001)
        j = min(max((u + MARGIN) * s, 0), self.size - 1.001)
        a, b = int(i), int(j)
        f, g = i - a, j - b
        return float((what[a, b] * (1 - g) + what[a, b + 1] * g) * (1 - f) + (what[a + 1, b] * (1 - g) + what[a + 1, b + 1] * g) * f)


def save(path, image):
    h, w = image.shape[:2]
    kind = "rgb" if image.ndim == 3 else "gray"
    raw = (np.clip(image, 0, 1) * 255 + .5).astype(np.uint8).tobytes()
    subprocess.run(["magick", "-size", f"{w}x{h}", "-depth", "8", f"{kind}:-", path], input=raw, check=True)


if __name__ == "__main__":
    isle = Island(900)
    dy, dx = np.gradient(isle.high, SPAN / isle.size)
    light = np.clip(.82 + (dx / ASPECT * .5 + dy * .45) * .55, .35, 1.35)
    look = np.where((isle.land > 0)[..., None], isle.colour * light[..., None], mix(rgb("7cc9d6"), rgb("2f7fae"), step(0, -.09, isle.land)))
    for cu, cv in SPOTS.values():
        look[np.hypot((isle.u - cu) * ASPECT, isle.v - cv) < .008] = (1, .2, .2)
    save(sys.argv[1], look)
