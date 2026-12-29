"""What Galecrest's main street is made of, on top of house_kit's walls, roofs and windows: mouldings and walls that follow a
plan (round corners too), neon tubes, rows of bulbs, striped awnings, brackets, stone lintels, lattice masts. Used by
build_houses.py. Run only inside Blender's Python; positions are Godot's (x, up, south).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts", "story", "blender"))
from house_kit import BANDS, GLOW, SIZE, TEXEL, TILES, WHITE, House, _step, at, pane_uv, shade  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

BULB = "ffb84a"
IRON = "2b2e35"
STEEL = "8f98a3"


def arc(cx: float, cz: float, r: float, a0: float, a1: float, n: int) -> list:
    """Plan points round (cx, cz) from a0 to a1 degrees: 0 south, 90 east, 180 north."""
    return [(cx + r * math.sin(math.radians(a0 + (a1 - a0) * i / n)), cz + r * math.cos(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


class Street(House):
    def sweep(self, path: list, profile: list, code: str, paint: str = "trim", closed: bool = False, caps: bool = True, soft: float = 52.0, origin: float = 0.0, codes: tuple = (), square: bool = False) -> None:
        """A moulding or a wall drawn along `path` [(x, south)...], its outside on the right hand of a walker going west to
        east along a front (so: front from west to east, then up the east side). `profile`: its section from the bottom up
        [(out, up)...]. A band that tiles (brick) runs on round corners. `codes`: colours the path's pieces take in turn (no `code` then).
        `square`: the paint does not slant towards the mitres (a hipped roof drawn round its eaves)."""
        n = len(path)
        ways = []
        for i in range(n if closed else n - 1):
            a, b = path[i], path[(i + 1) % n]
            long = math.dist(a, b)
            ways.append(((b[0] - a[0]) / long, (b[1] - a[1]) / long, long))
        tiles = paint in TILES
        high = BANDS[paint][1] / TEXEL
        rows = [profile[0]]
        for (o0, u0), (o1, u1) in zip(profile, profile[1:]):
            if tiles and u1 > u0:
                k = math.floor((u0 - origin) / high + 1e-6) + 1
                while origin + k * high < u1 - 1e-4:
                    t = (origin + k * high - u0) / (u1 - u0)
                    rows.append((o0 + (o1 - o0) * t, origin + k * high))
                    k += 1
            rows.append((o1, u1))
        spots = []
        runs = [0.0]
        for w in ways:
            runs.append(runs[-1] + w[2])
        for i in range(n):
            before = ways[i - 1] if (i > 0 or closed) else ways[i]
            after = ways[i] if i < len(ways) else ways[-1]
            nx, nz = -before[1] - after[1], before[0] + after[0]
            long = math.hypot(nx, nz)
            nx, nz = nx / long, nz / long
            far = 1.0 / max(nx * -after[1] + nz * after[0], 0.3)
            spots.append([at(path[i][0] + nx * o * far, u, path[i][1] + nz * o * far) for o, u in rows])
        top, tall = BANDS[paint]
        shift = self.rng.random()
        slides: dict = {}
        for tone, hue in enumerate(codes or (code,)):
            bm = bmesh.new()
            grid = [[bm.verts.new(p) for p in ring] for ring in spots]
            lays: dict = {}
            for i in range(tone, len(ways), len(codes) or 1):
                p, q = grid[i], grid[(i + 1) % n]
                for j in range(len(rows) - 1):
                    f = bm.faces.new((p[j], q[j], q[j + 1], p[j + 1]))
                    if tiles:
                        row = math.floor(((rows[j][1] + rows[j + 1][1]) / 2 - origin) / high)
                        slide = slides.setdefault(row, _step(paint, shift, self.rng))
                        lo = [(rows[k][1] - origin - row * high) / high for k in (j, j + 1)]
                    else:
                        slide, lo = shift, [0.02, 0.98]
                    u = [runs[i] * TEXEL / SIZE + slide, runs[i + 1] * TEXEL / SIZE + slide]
                    v = [1.0 - (top + 0.5 + (1.0 - min(max(t, 0), 1)) * (tall - 1)) / SIZE for t in lo]
                    lays[f] = {p[j]: (u[0], v[0]), q[j]: (u[1], v[0]), q[j + 1]: (u[1], v[1]), p[j + 1]: (u[0], v[1])}
                    if square:
                        for c, (_u, w) in list(lays[f].items()):
                            along = (c.co.x - path[i][0]) * ways[i][0] + (-c.co.y - path[i][1]) * ways[i][1]
                            lays[f][c] = ((runs[i] + along) * TEXEL / SIZE + slide, w)
            if caps and not closed and len(rows) > 2 and not codes:
                for ring, flip in ((grid[0], False), (grid[-1], True)):
                    f = bm.faces.new(list(reversed(ring)) if flip else ring)
                    lays[f] = {v: (shift + k * 0.01, 1.0 - (top + tall * 0.5 + k % 2) / SIZE) for k, v in enumerate(ring)}
            bm.normal_update()
            big = [f for f in bm.faces if len(f.verts) > 4]
            if big:
                for f in bmesh.ops.triangulate(bm, faces=big)["faces"]:
                    lays[f] = [lay for lay in lays.values() if all(v in lay for v in f.verts)][0]
            self.add(bm, hue, paint, uv=lambda f, loop: lays[f][loop.vert], soft=soft)

    def tube(self, points: list, r: float, code: str, closed: bool = False, sides: int = 5, paint: str = "plain") -> None:
        """A bent tube through Godot points: a neon tube (inside `with h.neon(...)`), a rail, a cable."""
        pts = [at(*p) for p in points]
        n = len(pts)
        bm = bmesh.new()
        rings = []
        side = None
        for i in range(n):
            a = pts[i - 1] if (i > 0 or closed) else pts[i]
            b = pts[(i + 1) % n] if (i < n - 1 or closed) else pts[i]
            way = ((pts[i] - a).normalized() + (b - pts[i]).normalized()).normalized()
            if side is None:
                side = way.orthogonal().normalized()
            side = (side - way * side.dot(way)).normalized()
            up = way.cross(side)
            rings.append([bm.verts.new(pts[i] + (side * math.cos(2 * math.pi * k / sides) + up * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
        for i in range(n if closed else n - 1):
            p, q = rings[i], rings[(i + 1) % n]
            for k in range(sides):
                bm.faces.new((p[k], p[(k + 1) % sides], q[(k + 1) % sides], q[k]))
        if not closed:
            bm.faces.new(list(reversed(rings[0])))
            bm.faces.new(rings[-1])
        self.add(bm, code, paint, soft=80.0, along=(pts[1] - pts[0]).normalized())

    def bulbs(self, points: list, r: float = 0.034, code: str = "ffe2a0", hue: str = BULB, facing: str = "south") -> None:
        """Round bulbs on a face looking `facing`, each a dome with its back left out."""
        way = {"south": Vector((0, -1, 0)), "east": Vector((1, 0, 0)), "west": Vector((-1, 0, 0)), "down": Vector((0, 0, -1)), "up": Vector((0, 0, 1))}[facing]
        a = way.orthogonal().normalized()
        b = way.cross(a)
        with self.neon(hue):
            bm = bmesh.new()
            for p in points:
                c = at(*p)
                rings = [[bm.verts.new(c + (a * math.cos(2 * math.pi * k / 5) + b * math.sin(2 * math.pi * k / 5)) * r * w + way * r * d) for k in range(5)] for w, d in ((0.9, -0.1), (0.85, 0.6))]
                tip = bm.verts.new(c + way * r * 1.1)
                for k in range(5):
                    bm.faces.new((rings[0][k], rings[0][(k + 1) % 5], rings[1][(k + 1) % 5], rings[1][k]))
                    bm.faces.new((rings[1][k], rings[1][(k + 1) % 5], tip))
            self.add(bm, code, "plain", soft=80.0)

    def awning(self, x: tuple, y: tuple, z: tuple, codes: tuple, n: int, frame: str = IRON, drop: float = 0.2) -> None:
        """A striped awning over a south front: from y[1] at the wall z[0] down to y[0] at z[1], with a scalloped edge."""
        wide = (x[1] - x[0]) / n
        mid = (z[0] + (z[1] - z[0]) * 0.5, y[0] + (y[1] - y[0]) * 0.46)
        belly = [(z[0], y[1]), mid, (z[1], y[0])]
        for tone in range(len(codes)):
            bm = bmesh.new()
            for k in range(tone, n, len(codes)):
                a, b = x[0] + k * wide, x[0] + (k + 1) * wide
                for lift, over in ((0.0, True), (-0.025, False)):    # its top and its underside
                    rows = [[bm.verts.new(at(c, u + lift, v)) for c in (a, b)] for v, u in belly]
                    for p, q in zip(rows, rows[1:]):
                        bm.faces.new((p[0], q[0], q[1], p[1]) if over else (p[1], q[1], q[0], p[0]))
                for v, front in ((z[1], True), (z[1] - 0.02, False)):  # the scallop
                    edge = [(b, y[0]), (a, y[0]), (a, y[0] - drop * 0.6)] + [(a + wide * (0.5 - 0.5 * math.cos(math.pi * j / 4)), y[0] - drop * (0.6 + 0.4 * math.sin(math.pi * j / 4))) for j in range(1, 4)] + [(b, y[0] - drop * 0.6)]
                    bm.faces.new([bm.verts.new(at(c, u, v)) for c, u in (edge if front else reversed(edge))])
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            self.add(bm, codes[tone], "plaster", soft=40.0)
        for ex, turn in ((x[0], 1), (x[1], -1)):                     # its closed ends
            self.plate([(z[0], y[1] - 0.02), (z[1], y[0] - 0.02), (z[1], y[0] - drop * 0.6), (z[0], y[0] - drop * 0.6)], ex, ex + turn * 0.02, codes[0], "plaster", facing="east", back=True)
        self.rod((x[0] + 0.03, y[0] - 0.02, z[1] - 0.035), (x[1] - 0.03, y[0] - 0.02, z[1] - 0.035), 0.018, frame, "metal")

    def bracket(self, a: float, top: float, place: float, deep: float, tall: float, wide: float, code: str, facing: str = "south", paint: str = "trim") -> None:
        """A scrolled bracket under a cornice, its top at `top`, reaching `deep` out of the wall at `place`."""
        with self._placed(a, place, facing):
            self.plate([(0.0, top), (0.0, top - tall), (deep * 0.3, top - tall * 0.96), (deep * 0.42, top - tall * 0.62), (deep * 0.92, top - tall * 0.42), (deep, top - tall * 0.2), (deep, top)],
                       -wide / 2, wide / 2, code, paint, facing="east", back=True)

    def lintel(self, a: float, place: float, wide: float, y: float, code: str, facing: str = "south", tall: float = 0.24, key: bool = True, out: float = 0.055) -> None:
        """A flared stone lintel over a window `wide`, its foot at `y`, with a keystone."""
        w = wide / 2
        with self._placed(a, place, facing):
            self.plate([(-w - 0.03, y), (w + 0.03, y), (w + 0.08, y + tall), (-w - 0.08, y + tall)], 0.0, out, code, "plaster", bevel=0.01)
            if key:
                self.plate([(-0.06, y - 0.03), (0.06, y - 0.03), (0.1, y + tall + 0.05), (-0.1, y + tall + 0.05)], 0.0, out + 0.035, shade(code, 1.04), "plaster", bevel=0.012)

    def lattice(self, foot: tuple, high: float, wide: float, top: float, codes: list, r: float = 0.028, rungs: int = 4, braces: bool = True) -> None:
        """A four-legged mast, `wide` half across at its foot and `top` at its head, banded in `codes`."""
        x, y, z = foot
        for k in range(rungs):
            t0, t1 = k / rungs, (k + 1) / rungs
            w0, w1 = wide + (top - wide) * t0, wide + (top - wide) * t1
            y0, y1 = y + high * t0, y + high * t1
            code = codes[k % len(codes)]
            legs = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            for i, (sx, sz) in enumerate(legs):
                self.rod((x + sx * w0, y0, z + sz * w0), (x + sx * w1, y1, z + sz * w1), r, code, "metal", sides=4)
                nx, nz = legs[(i + 1) % 4]
                self.rod((x + sx * w1, y1, z + sz * w1), (x + nx * w1, y1, z + nz * w1), r * 0.75, code, "metal", sides=3)
                if braces:
                    self.rod((x + sx * w0, y0, z + sz * w0), (x + nx * w1, y1, z + nz * w1), r * 0.55, code, "metal", sides=3)

    def slab_wall(self, a: tuple, b: tuple, y: tuple, code: str, paint: str = "plain") -> None:
        """One upright pane from plan point a to b (its outside on the right hand walking there)."""
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(at(p[0], u, p[1])) for p, u in ((a, y[0]), (b, y[0]), (b, y[1]), (a, y[1]))])
        self.add(bm, code, paint)

    def flat_up(self, line: list, up: float, code: str, paint: str = "plaster") -> None:
        """A flat roof or floor over the plan `line` [(x, south)...]."""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new(at(x, up, z)) for x, z in line])
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
        bmesh.ops.triangulate(bm, faces=[f])
        top, tall = BANDS[paint]
        self.add(bm, code, paint, uv=lambda _f, l: (l.vert.co.x * TEXEL / SIZE, 1.0 - (top + 1 + min(max((l.vert.co.y + 4.0) * TEXEL * 0.055, 0.0), tall - 2)) / SIZE))

    def glass_up(self, x: tuple, up: float, z: tuple, kind: str = "works") -> None:
        """A pane of a skylight, lit from below at night."""
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(at(a, up, b)) for a, b in ((x[0], z[1]), (x[1], z[1]), (x[1], z[0]), (x[0], z[0]))])
        self.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv(kind, (l.vert.co.x - x[0]) / (x[1] - x[0]), (-l.vert.co.y - z[0]) / (z[1] - z[0])))

    def disc(self, x: float, y: float, z: float, r: float, code: str, sides: int = 12, paint: str = "plaster") -> None:
        """A flat round spot facing south, its middle at (x, y), at `z`."""
        self.flat([(x + r * math.cos(2 * math.pi * k / sides), y + r * math.sin(2 * math.pi * k / sides)) for k in range(sides)], z, code, paint)

    def flat(self, line: list, z: float, code: str, paint: str = "plaster") -> None:
        """A flat shape `line` [(x, up)...] facing south at `z`: paint on a wall."""
        bm = bmesh.new()
        f = bm.faces.new([bm.verts.new(at(a, u, z)) for a, u in line])
        f.normal_update()
        if f.normal.y > 0:
            f.normal_flip()
        bmesh.ops.triangulate(bm, faces=[f] if len(line) > 4 else [])
        self.add(bm, code, paint)

    def note(self, x: float, y: float, z: float, s: float, code: str, pair: bool = False) -> None:
        """A painted music note, `s` tall, its head's middle at (x, y): one alone, or a pair under a beam."""
        for k in range(2 if pair else 1):
            a = x + k * s * 0.55
            u = y + k * s * 0.08
            self.flat([(a + s * 0.17 * math.cos(t) * 1.1 + s * 0.03 * math.sin(t), u + s * 0.13 * math.sin(t) + s * 0.05 * math.cos(t)) for t in [2 * math.pi * i / 10 for i in range(10)]], z, code)
            self.flat([(a + s * 0.13, u), (a + s * 0.19, u), (a + s * 0.19, u + s * 0.86), (a + s * 0.13, u + s * 0.86)], z, code)
        if pair:
            self.flat([(x + s * 0.13, y + s * 0.7), (x + s * 0.74, y + s * 0.78), (x + s * 0.74, y + s * 0.96), (x + s * 0.13, y + s * 0.88)], z + 0.001, code)
        else:
            self.flat([(x + s * 0.19, y + s * 0.86), (x + s * 0.19, y + s * 0.6), (x + s * 0.4, y + s * 0.36), (x + s * 0.36, y + s * 0.62)], z, code)

    def globe(self, x: float, y: float, z: float, r: float, foot: float = 0.07) -> None:
        """A round milk-glass lamp, lit at night, on a small brass cup."""
        self.lamp(x, y, z, r / 0.09)
        self.lathe((x, y - r * 0.92, z), [(r * 0.42, 0), (r * 0.86, r * 0.42), (r, r), (r * 0.8, r * 1.55), (0.0, r * 1.95)], "ffffff", slot=GLOW, sides=8, soft=80.0, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
        self.lathe((x, y - r - foot, z), [(r * 0.4, 0), (r * 0.62, foot), (r * 0.5, foot * 1.3)], "d9a845", "metal", sides=8, soft=40.0)

    def gooseneck(self, x: float, y: float, z: float, code: str, out: float = 0.5, size: float = 1.0, lit: bool = True) -> None:
        """A bent-arm lamp over a sign on a south wall."""
        s = size
        self.tube([(x, y, z), (x, y + 0.14 * s, z + out * 0.3), (x, y + 0.15 * s, z + out * 0.7), (x, y + 0.05 * s, z + out)], 0.014 * s, code, sides=4, paint="metal")
        self.lathe((x, y - 0.09 * s, z + out), [(0.13 * s, 0), (0.1 * s, 0.05 * s), (0.04 * s, 0.1 * s), (0.03 * s, 0.15 * s)], code, "metal", sides=8, soft=30.0)
        self.lathe((x, y - 0.115 * s, z + out), [(0.0, 0.0), (0.05 * s, 0.015 * s), (0.05 * s, 0.04 * s)], "ffffff", slot=GLOW, sides=6, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
        if lit:
            self.lamp(x, y - 0.2 * s, z + out, 0.8 * s)
