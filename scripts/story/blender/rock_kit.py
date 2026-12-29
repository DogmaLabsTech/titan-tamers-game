"""Rock for the places behind the star gates and for Shellport's gorge: columns, broken blocks, rock the sea has worn, cave
walls. Every face lies on a painted picture (assets/story/paint/stone/, build_stone_paint.py) that multiplies its vertex
colours, so a rock has its place's own colours and the painter's cracks, worn edges and hollows; how much sky a point sees is
baked into the colours too (`open_sky`), so blocks stand in each other's shade. scripts/story/rock_import.gd puts the picture on.

Used with hearth_kit.Model: `Rock.into(model)` adds the rock as one more part, `clad` lays a part made there (a box, a slab)
on the picture, and `plain` keeps every other part (gold, wood, moss) off it. Positions are Godot's (x, up, south), as there.
"""

import math
import random

import bmesh
import bpy
from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

from hearth_kit import MATERIAL_NAMES, Model, at, colour, material

SIDE = 1024.0
# The sheets of basalt and slate (build_stone_paint.py: FACE, CAP): four column faces, then four broken tops.
FACE, CAP = 192.0, 256.0
# The picture's plain corner: what lies there keeps its own colour.
PLAIN = (0.8 / SIDE, 1.0 - 0.8 / SIDE)


def mix(a: tuple, b: tuple, k: float) -> tuple:
    k = min(max(k, 0.0), 1.0)
    return tuple(p + (q - p) * k for p, q in zip(a, b))


def times(a: tuple, k: float) -> tuple:
    return tuple(min(c * k, 1.0) for c in a)


def soft(low: float, high: float, x: float) -> float:
    t = min(max((x - low) / (high - low), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


class Rock:
    """Faces with a colour, a normal and a spot on the picture at each corner; one part of a Model when done."""

    # The share of the picture's width and height (from its top) the stone has: slate's sheet has leaves beside it, night's blossom under it.
    share: tuple = (1.0, 1.0)

    def __init__(self, seed: int = 0) -> None:
        self.rng = random.Random(seed)
        self.points: list = []
        self.faces: list = []
        self.colours: list = []
        self.normals: list = []
        self.spots: list = []

    def face(self, points: list, colours: list, normals: list, spots: list) -> None:
        """One face (Blender points, counter-clockwise from outside)."""
        first = len(self.points)
        self.points += [Vector(p) for p in points]
        self.colours += [tuple(c[:3]) for c in colours]
        self.normals += [Vector(n).normalized() for n in normals]
        self.spots += list(spots)
        self.faces.append(tuple(range(first, first + len(points))))

    def count(self) -> int:
        return sum(len(f) - 2 for f in self.faces)

    # -------------------------------------------------------------- columns (basalt, slate)
    def column(self, x: float, z: float, wide: float, foot: float, top: float, tones: tuple, turn: float = 0.0, sides: int = 6, tilt: float = 0.05,
               seen: tuple | None = None, lean: tuple = (0.0, 0.0), point: float = 0.0, worn: float = 0.05, scale: float = 1.0, cap: bool = True, low_at: float | None = None, grass: tuple | None = None) -> None:
        """A column of stone from height `foot` to `top`, `wide` m to its corners, its sides uneven, its top broken aslant
        (`tilt`, m of rise for every m across) with a worn edge. `tones`: (its foot's colour, its body's, its top's).
        `seen` (x, z): only the sides that look that way are made (a cliff's outside). `lean`: how far its top stands off
        its foot (x, z). `point`: it hangs, broken to a point this long under `foot`. `scale`: how big the picture lies on it.
        `grass` (colour, x, z): its top turns this colour on the side of that point, where the ground runs over it."""
        rng = self.rng
        low, body, high = (colour(t) if isinstance(t, str) else t for t in tones)
        way = rng.uniform(0, 2 * math.pi)
        angles = [turn + 2 * math.pi * (k + rng.uniform(-0.16, 0.16)) / sides for k in range(sides)]
        reach = [wide * rng.uniform(0.9, 1.07) for _ in range(sides)]

        def spot(k: int, grow: float, y: float) -> Vector:
            k %= sides
            up = (y - foot) / max(top - foot, 0.01)
            return at(x + lean[0] * up + math.cos(angles[k]) * reach[k] * grow, y, z + lean[1] * up + math.sin(angles[k]) * reach[k] * grow)

        def slant(k: int) -> float:
            k %= sides
            return tilt * reach[k] * math.cos(angles[k] - way)
        shine = rng.uniform(0.92, 1.08)
        body = times(body, shine)
        lift = rng.random()
        dim_to = low_at if low_at is not None else foot
        span = max(top - dim_to, 0.05)

        def tone_at(y: float) -> tuple:
            return mix(low, body, soft(-0.05, 0.75, (y - dim_to) / span))
        for k in range(sides):
            a, b = angles[k], angles[(k + 1) % sides] + (2 * math.pi if k == sides - 1 else 0.0)
            mid = (a + b) / 2
            out = at(math.cos(mid), 0.0, math.sin(mid))
            if seen is not None and out.dot(at(seen[0], 0.0, seen[1]).normalized()) < -0.12:
                if point > 0.0:        # its broken end shows from below on every side
                    self._point(x, z, wide, foot, point, way, spot(k + 1, 1, foot), spot(k, 1, foot), out, times(low, 0.62))
                continue
            strip = rng.randrange(4)
            flip = rng.random() < 0.5
            u0, u1 = (strip * FACE + 1.0) / SIDE, ((strip + 1) * FACE - 1.0) / SIDE
            if flip:
                u0, u1 = u1, u0
            # The picture's height follows the face's width, so its cracks are not stretched.
            side_long = (spot(k, 1, foot) - spot(k + 1, 1, foot)).length
            dense = FACE / SIDE / min(max(side_long, 0.24), 0.6) / scale
            own = lift + strip * 0.37 + rng.random()
            shoulder = [top + slant(k + d) - worn for d in (0, 1)]
            rim = [top + slant(k + d) for d in (0, 1)]
            ends = [out * 0.72 + at(math.cos(angles[(k + d) % sides]), 0.0, math.sin(angles[(k + d) % sides])) * 0.28 for d in (0, 1)]
            # A side lit from its own way: neighbours differ even in the shade.
            own_tone = rng.uniform(0.93, 1.06)
            quad = [spot(k, 1, foot), spot(k + 1, 1, foot), spot(k + 1, 1, shoulder[1]), spot(k, 1, shoulder[0])]
            tints = [times(tone_at(y), own_tone) for y in (foot, foot, shoulder[1], shoulder[0])]
            where = [(u0, own + foot * dense), (u1, own + foot * dense), (u1, own + shoulder[1] * dense), (u0, own + shoulder[0] * dense)]
            order = (1, 0, 3, 2)          # x, -south, up: round the other way
            self.face([quad[i] for i in order], [tints[i] for i in order], [ends[i in (1, 2)] for i in order], [where[i] for i in order])
            if worn > 0.0:
                edge = mix(body, high, 0.75)
                quad = [spot(k, 1, shoulder[0]), spot(k + 1, 1, shoulder[1]), spot(k + 1, 1.0 - worn / wide * 0.9, rim[1]), spot(k, 1.0 - worn / wide * 0.9, rim[0])]
                up = [(e + Vector((0, 0, 0.9))) for e in ends]
                where = [(u0, own + shoulder[0] * dense), (u1, own + shoulder[1] * dense), (u1, own + (shoulder[1] + worn) * dense), (u0, own + (shoulder[0] + worn) * dense)]
                self.face([quad[i] for i in order], [times(tone_at(top), own_tone), times(tone_at(top), own_tone), edge, edge], [up[i in (1, 2)] for i in order], [where[i] for i in order])
            if point > 0.0:
                self._point(x, z, wide, foot, point, way, spot(k + 1, 1, foot), spot(k, 1, foot), out, low, (u1, u0, own + foot * dense, own + (foot - point) * dense), ends)
        if cap:
            self.top([spot(k, 1.0 - worn / wide * 0.9, top + slant(k)) for k in range(sides)], high, body, grass)

    def _point(self, x: float, z: float, wide: float, foot: float, long: float, way: float, a: Vector, b: Vector, out: Vector, tone: tuple, lies: tuple | None = None, ends: list | None = None) -> None:
        """One side of a hanging column's broken end, from `a` and `b` down to its tip."""
        tip = at(x + math.cos(way) * wide * 0.35, foot - long, z + math.sin(way) * wide * 0.35)
        down = Vector((0, 0, 0.5))
        u0, u1, v0, v1 = lies or (FACE * 0.1 / SIDE, FACE * 0.9 / SIDE, 0.6, 0.6 - long * 0.3)
        self.face([b, a, tip], [tone, tone, times(tone, 0.8)], [(ends[0] if ends else out) - down, (ends[1] if ends else out) - down, out - down * 1.6],
                  [(u1, v0), (u0, v0), ((u0 + u1) / 2, v1)])

    def top(self, ring: list, high: tuple, body: tuple, grass: tuple | None = None) -> None:
        """A broken top laid over `ring` (Blender points), on one of the sheet's four."""
        rng = self.rng
        middle = sum(ring, Vector()) / len(ring)
        far = max((p - middle).length for p in ring)
        which, turn = rng.randrange(4), rng.uniform(0, 2 * math.pi)
        spots = []
        for p in ring:
            d = p - middle
            r, a = min(math.hypot(d.x, d.y) / far, 1.0) * (CAP / 2 - 5.0), math.atan2(d.y, d.x) + turn
            spots.append(((4 * FACE + CAP / 2 + math.cos(a) * r) / SIDE, 1.0 - (which * CAP + CAP / 2 + math.sin(a) * r) / SIDE))
        ring, spots = list(ring), list(spots)
        n = (ring[1] - ring[0]).cross(ring[2] - ring[0])
        if n.z < 0:
            ring.reverse()
            spots.reverse()
            n = -n
        n = n.normalized() + Vector((0, 0, 0.6))
        tone = times(mix(high, body, rng.uniform(0.0, 0.3)), rng.uniform(0.94, 1.05))
        tones = [tone] * len(ring)
        if grass is not None:
            way = (at(grass[1], 0.0, grass[2]) - Vector((middle.x, middle.y, 0.0))).normalized()
            tones = [mix(tone, grass[0], soft(-0.35, 0.6, (p - middle).dot(way) / far)) for p in ring]
        self.face(ring, tones, [n] * len(ring), spots)

    # -------------------------------------------------------------- rock round an upright axis (worn by the sea)
    def worn(self, middle: tuple, size: tuple, tones: tuple, around: int = 12, bands: int = 5, notch: float = 0.16, lobes: float = 0.1, picture: float = 3.4, flat: float = 0.62, turns: float = 0.0,
             floor: float = -0.12, moss: tuple | None = None) -> None:
        """A rock the tide has rounded: undercut at its foot (`notch`), bellied, its shoulders in steps, its top nearly level.
        `size` (half x, height, half z) m. `picture`: metres its picture covers. `tones` (foot, body, top)."""
        rng = self.rng
        low, body, high = (colour(t) for t in tones)
        x, y, z = middle
        off = Vector([rng.uniform(-40, 40) for _ in range(3)])
        # Its outline from foot to top: (how far out, how high), each step a ledge.
        line = [(1.0 - notch * 0.4, 0.0), (1.0 - notch, 0.13)]
        for b in range(bands):
            t = b / max(bands - 1, 1)
            out = 1.0 - (1.0 - flat) * t ** 1.7
            up = 0.3 + 0.6 * t
            line.append((out * (1.03 if b % 2 == 0 else 0.955), up + (0.0 if b % 2 == 0 else -0.015)))
        line.append((flat * 0.62, 0.985))
        planes = [(rng.uniform(0, 2 * math.pi), rng.uniform(0.78, 0.93)) for _ in range(4)]
        rows = []
        for r, up in line:
            row = []
            for k in range(around):
                a = turns + 2 * math.pi * k / around
                c, s = math.cos(a), math.sin(a)
                out = r * (1.0 + lobes * 1.4 * noise.noise(Vector((c * 1.1, s * 1.1, up * 1.6)) + off) + lobes * 0.6 * noise.noise(Vector((c * 2.7, s * 2.7, up * 3.0)) + off))
                for way, reach in planes:         # broad faces the waves have cut
                    over = out * math.cos(a - way) - reach * (r / 1.0 if r > 0.8 else r + 0.1)
                    if over > 0.0:
                        out -= over * 0.7
                rise = up + 0.05 * noise.noise(Vector((c * 0.9, s * 0.9, 7.0)) + off) * min(up * 3.0, 1.0)
                row.append(at(x + c * out * size[0], max(y + rise * size[1], floor), z + s * out * size[2]))
            rows.append(row)
        crown = at(x + size[0] * rng.uniform(-0.1, 0.1), y + size[1] * rng.uniform(0.99, 1.04), z + size[2] * rng.uniform(-0.1, 0.1))
        girth = max(round(math.pi * (size[0] + size[2]) / picture), 1)
        slide, lift = rng.random(), rng.random()
        far, run = [0.0], 0.0
        for p, q in zip(rows, rows[1:]):
            run += sum((a - b).length for a, b in zip(p, q)) / around
            far.append(run)
        far.append(run + sum((a - crown).length for a in rows[-1]) / around)
        normals = [[None] * around for _ in rows]
        for j, row in enumerate(rows):
            for k in range(around):
                side = rows[j][(k + 1) % around] - rows[j][k - 1]
                rise = (rows[j + 1][k] if j + 1 < len(rows) else crown) - (rows[j - 1][k] if j else rows[j][k])
                normals[j][k] = side.cross(rise).normalized() * -1.0
                if normals[j][k].dot(row[k] - at(x, y + size[1] * 0.4, z)) < 0:
                    normals[j][k] = -normals[j][k]

        def tint(j: int, k: int) -> tuple:
            up = line[j][1] if j < len(line) else 1.0
            n = normals[j][k] if j < len(rows) else Vector((0, 0, 1))
            p = rows[j][k] if j < len(rows) else crown
            c = mix(low, body, soft(0.0, 0.5, up))
            c = mix(c, high, soft(0.15, 0.95, n.z) * 0.85)
            if moss is not None:
                c = mix(c, moss, soft(0.35, 0.75, n.z + 0.5 * noise.noise(p * 1.7 + off)) * 0.85)
            return times(c, 1.0 + 0.1 * noise.noise(p * 1.3 + off))
        for j in range(len(rows)):
            for k in range(around):
                n = (k + 1) % around
                u0, u1 = slide + girth * k / around, slide + girth * (k + 1) / around
                v0, v1 = lift + far[j] / picture, lift + far[j + 1] / picture
                if j + 1 < len(rows):
                    self._out([rows[j][k], rows[j][n], rows[j + 1][n], rows[j + 1][k]], [tint(j, k), tint(j, n), tint(j + 1, n), tint(j + 1, k)],
                              [normals[j][k], normals[j][n], normals[j + 1][n], normals[j + 1][k]], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
                else:
                    self._out([rows[j][k], rows[j][n], crown], [tint(j, k), tint(j, n), tint(j + 1, k)], [normals[j][k], normals[j][n], Vector((0, 0, 1))],
                              [(u0, v0), (u1, v0), ((u0 + u1) / 2, v1)])

    def _out(self, points: list, colours: list, normals: list, spots: list) -> None:
        """A face turned the way its normals look."""
        n = (points[1] - points[0]).cross(points[2] - points[0])
        if n.length < 1e-9 and len(points) > 3:
            n = (points[2] - points[0]).cross(points[3] - points[0])
        if n.dot(sum(normals, Vector())) < 0:
            points, colours, normals, spots = points[::-1], colours[::-1], normals[::-1], spots[::-1]
        self.face(points, colours, normals, spots)

    # -------------------------------------------------------------- broken blocks (night rock, dressed stone)
    def block(self, middle: tuple, half: tuple, tones: tuple, picture: float = 3.0, band: tuple = (0.0, 1.0), cuts: int = 9, cells: int = 2, sink: float = 0.1, moss: tuple | None = None, round_: float = 0.3) -> None:
        """A block broken by a few flat planes. `half` (x, up, z) m, its foot at `middle`'s height less `sink`. `band`: the part of
        the picture (from its foot, 0 to 1) it lies on."""
        rng = self.rng
        low, body, high = (colour(t) for t in tones)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=cells, radius=1.0)
        ways = []
        for k in range(cuts):
            a, up = 2 * math.pi * (k + rng.uniform(-0.35, 0.35)) / cuts, rng.uniform(-0.25, 0.85)
            ways.append((Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up))), rng.uniform(0.6, 0.86)))
        ways.append((Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), 1.0)).normalized(), rng.uniform(0.55, 0.75)))
        for v in bm.verts:
            for way, reach in ways:
                over = v.co.dot(way) - reach
                if over > 0.0:
                    v.co -= way * over * 0.96
        x, y, z = middle
        grow = [max(abs(v.co[i]) for v in bm.verts) for i in range(3)]
        for v in bm.verts:
            v.co = at(x, y, z) + Vector((v.co.x / grow[0] * half[0], v.co.y / grow[1] * half[2], (v.co.z / grow[2] * 0.62 + 0.38) * half[1] * 2.0 / 1.0 * 0.5 + 0.0))
            v.co.z = max(v.co.z, y - sink)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01 * max(half))
        bmesh.ops.dissolve_limit(bm, angle_limit=0.16, verts=bm.verts, edges=bm.edges)
        bed = [f for f in bm.faces if max(v.co.z for v in f.verts) <= y - sink + 0.002]
        bmesh.ops.delete(bm, geom=bed, context="FACES")
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.normal_update()
        self.take(bm, (low, body, high), picture, band, y, half[1], moss, round_)

    def take(self, bm: bmesh.types.BMesh, tones: tuple, picture: float, band: tuple = (0.0, 1.0), foot: float = 0.0, tall: float = 1.0, moss: tuple | None = None, round_: float = 0.3) -> None:
        """Takes over a made mesh's faces: laid on the picture from the side they look to, darker low down, paler on top."""
        low, body, high = tones
        slide, lift = self.rng.random(), self.rng.random()
        off = Vector([self.rng.uniform(-40, 40) for _ in range(3)])
        whole = band == (0.0, 1.0)
        for f in bm.faces:
            n = f.normal
            points = [v.co.copy() for v in f.verts]
            normals = [(n * (1.0 - round_) + v.normal * round_) for v in f.verts]
            colours, spots = [], []
            for p, m in zip(points, normals):
                c = mix(low, body, soft(-0.1, 0.6, (p.z - foot) / max(tall, 0.01)))
                c = mix(c, high, soft(0.2, 0.95, n.z) * 0.9)
                if moss is not None:
                    c = mix(c, moss, soft(0.3, 0.7, n.z + 0.5 * noise.noise(p * 1.9 + off)) * 0.9)
                colours.append(times(c, 1.0 + 0.12 * noise.noise(p * 1.4 + off)))
                if abs(n.z) > 0.75:
                    u, v = p.x, p.y
                elif abs(n.x) > abs(n.y):
                    u, v = p.y, p.z
                else:
                    u, v = p.x, p.z
                spots.append([slide + u / picture, lift + v / picture])
            if not whole:
                # Inside its band: slid as a piece so that it stays there.
                least, most = min(s[1] for s in spots), max(s[1] for s in spots)
                room = band[1] - band[0] - (most - least)
                start = band[0] + (((least - lift) * 0.7 + lift) % max(room, 1e-3) if room > 0 else 0.0)
                for s in spots:
                    s[1] = start + (s[1] - least) * (1.0 if room > 0 else (band[1] - band[0]) / (most - least))
            self.face(points, colours, normals, [tuple(s) for s in spots])
        bm.free()

    # -------------------------------------------------------------- roots, trunks, hanging teeth
    def tube(self, line: list, wide: list, tones: tuple, sides: int = 9, spots: tuple = (0.0, 1.0), picture: float = 2.2, times_round: int = 1, lobes: float = 0.0, twist: float = 0.0, end: bool = True, foot_dark: float = 0.8) -> None:
        """A round limb along `line` [(x, up, z), ...], `wide` its half width at each point, soft all round. Its picture goes
        `times_round` times round it within `spots` (from, to across the picture) and covers `picture` m along it. `lobes`: how much it swells in ropes."""
        rng = self.rng
        low, body, high = (colour(t) for t in tones)
        points = [at(*p) for p in line]
        off, slide = rng.uniform(0, 6.28), rng.random()
        side = None
        rings, ups, run = [], [], 0.0
        for j, p in enumerate(points):
            way = (points[min(j + 1, len(points) - 1)] - points[max(j - 1, 0)]).normalized()
            side = (side - way * side.dot(way)).normalized() if side is not None else way.orthogonal().normalized()
            over = way.cross(side)
            run += (p - points[j - 1]).length if j else 0.0
            ring = []
            for k in range(sides + 1):
                a = 2 * math.pi * k / sides + twist * run
                out = side * math.cos(a) + over * math.sin(a)
                grow = 1.0 + lobes * math.sin(3.0 * (a - twist * run) + off) + lobes * 0.5 * math.sin(5.0 * (a - twist * run) + 2.0 * off + j)
                ring.append((p + out * wide[j] * grow, out, k / sides))
            rings.append((ring, run))
        first = points[0].z
        tall = max(max(p.z for p in points) - first, 0.01)
        across = (spots[1] - spots[0]) * times_round

        def tint(p: Vector, n: Vector) -> tuple:
            c = mix(low, body, soft(-0.05, foot_dark, p.z - min(first, 0.0)) if foot_dark else 1.0)
            return times(mix(c, high, soft(0.1, 0.95, n.z) * 0.8), 1.0 + 0.1 * noise.noise(p * 1.5))
        for (a, ra), (b, rb) in zip(rings, rings[1:]):
            for k in range(sides):
                four = [a[k], a[k + 1], b[k + 1], b[k]]
                where = [(spots[0] + across * four[i][2], slide + (ra if i < 2 else rb) / picture) for i in range(4)]
                self._out([f[0] for f in four], [tint(f[0], f[1]) for f in four], [f[1] for f in four], where)
        if end:
            ring, r = rings[-1]
            way = (points[-1] - points[-2]).normalized()
            self._out([f[0] for f in ring[:-1]], [tint(f[0], way) for f in ring[:-1]], [f[1] * 0.4 + way for f in ring[:-1]],
                      [(spots[0] + (spots[1] - spots[0]) * (0.5 + 0.2 * math.cos(6.283 * f[2])), slide + (r + 0.2 * math.sin(6.283 * f[2])) / picture) for f in ring[:-1]])

    # -------------------------------------------------------------- done
    def mesh(self, own: bpy.types.Material | None = None) -> bpy.types.Object:
        """The faces as an object, in hearth_kit's materials or in `own` alone."""
        me = bpy.data.meshes.new("part")
        me.from_pydata([tuple(p) for p in self.points], [], self.faces)
        for s in range(len(MATERIAL_NAMES) if own is None else 1):
            me.materials.append(material(s) if own is None else own)
        uv = me.uv_layers.new(name="UVMap")
        attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
        for loop in me.loops:
            u, v = self.spots[loop.vertex_index]
            uv.data[loop.index].uv = (u * self.share[0], 1.0 - (1.0 - v) * self.share[1])
            attr.data[loop.index].color = (*self.colours[loop.vertex_index], 1.0)
        for poly in me.polygons:
            poly.use_smooth = True
        me.normals_split_custom_set_from_vertices([tuple(n) for n in self.normals])
        ob = bpy.data.objects.new("part", me)
        bpy.context.collection.objects.link(ob)
        return ob

    def into(self, m: Model) -> bpy.types.Object:
        ob = self.mesh()
        ob["rock"] = 1
        m.parts.append(ob)
        return ob


# ------------------------------------------------------------------ parts made by hearth_kit
def crown(m: Model, middle: tuple, size: tuple, tones: tuple, seed: int, region: tuple, picture: float = 1.7, cells: int = 2, lump: float = 0.16, stream: float = 0.0) -> None:
    """A clump of leaves: a soft lump (`size`: half x, up, z) in the painted leaves of the picture's `region` (u from, u to, v from, v to).
    `tones` (its shade, its body, its light). `stream`: the wind has drawn it out to the east by this much."""
    rng = random.Random(seed)
    low, body, high = (colour(t) for t in tones)
    off = Vector([rng.uniform(-40, 40) for _ in range(3)])
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=cells, radius=1.0)
    for v in bm.verts:
        c = v.co.copy()
        grow = 1.0 + lump * 2.0 * noise.noise(c * 1.5 + off) + lump * noise.noise(c * 3.4 + off)
        x, y, z = c.x * grow, c.y * grow, c.z * grow
        if stream and x > 0:
            y, z = y * (1.0 - 0.6 * x), z * (1.0 - 0.5 * x) + 0.12 * x
            x *= 1.0 + stream
        if z < -0.35:
            z = -0.35 + (z + 0.35) * 0.45      # flat underneath
        v.co = at(*middle) + Vector((x * size[0], y * size[2], z * size[1]))
    bm.normal_update()
    u0, u1, v0, v1 = region
    wide, tall = u1 - u0, v1 - v0
    r = Rock(seed)
    r.share = (1.0, 1.0)
    slide, lift = rng.random(), rng.random()
    centre = at(*middle)
    for f in bm.faces:
        n = f.normal
        spots = []
        for v in f.verts:
            p = v.co - centre
            # Round it from the side, and over its top from above, so the leaves hang down everywhere.
            if abs(n.z) > 0.82:
                spots.append([p.x / picture, p.y / picture])
            elif abs(n.x) > abs(n.y):
                spots.append([p.y / picture, p.z / picture])
            else:
                spots.append([p.x / picture, p.z / picture])
        if wide < 1.0:                 # inside its panel: slid as a piece
            least, most = min(s[0] for s in spots), max(s[0] for s in spots)
            begin = (least + slide) % max(1.0 - (most - least), 0.05)
            for s in spots:
                s[0] = u0 + (begin + s[0] - least) * wide
        else:
            for s in spots:
                s[0] += slide
        if tall < 1.0:
            least, most = min(s[1] for s in spots), max(s[1] for s in spots)
            begin = (least + lift) % max(1.0 - (most - least), 0.05)
            for s in spots:
                s[1] = v0 + (begin + s[1] - least) * tall
        else:
            for s in spots:
                s[1] += lift
        colours = []
        for v in f.verts:
            up = (v.co.z - centre.z) / size[1]
            c = mix(low, body, soft(-0.7, 0.35, up))
            colours.append(times(mix(c, high, soft(0.25, 1.0, v.normal.z) * soft(0.0, 0.7, up)), 1.0 + 0.16 * noise.noise(v.co * 1.8 + off)))
        r.face([v.co.copy() for v in f.verts], colours, [v.normal * 0.75 + (v.co - centre).normalized() * 0.4 for v in f.verts], [tuple(s) for s in spots])
    bm.free()
    r.into(m)


def finish(m: Model, **sky) -> bpy.types.Object:
    """Model.finish for a model with rock in it: what is no rock goes on the picture's plain corner, the rock gets its shade
    (`sky`: open_sky's settings)."""
    plain(m)
    open_sky(m, only=[ob for ob in m.parts if ob.get("rock")], **sky)
    return m.finish()


def plain(m: Model) -> None:
    """The parts that are no rock keep their own colours: every corner on the picture's plain spot."""
    for ob in m.parts:
        ob.data.uv_layers[0].name = "UVMap"    # one name for all, or joining them keeps two maps
        if ob.get("rock"):
            continue
        layer = ob.data.uv_layers[0]
        for d in layer.data:
            d.uv = PLAIN


def lay(m: Model, start: int = 0, end: int | None = None, seed: int = 0, picture: float = 3.0, across: tuple = (0.0, 1.0), up: tuple = (0.0, 1.0), aspect: float = 1.0) -> None:
    """Lays these parts on a region of the picture (`across` and `up` it, 0 to 1), each face from the side it looks to. `aspect`: how
    many times wider than high the picture is."""
    rng = random.Random(seed)
    for ob in m.parts[start:end]:
        ob["rock"] = 1
        me = ob.data
        layer = me.uv_layers[0]
        for poly in me.polygons:
            n = poly.normal
            points = [me.vertices[i].co for i in poly.vertices]
            pair = [(p.x, p.y) if abs(n.z) > 0.7 else ((p.y, p.z) if abs(n.x) > abs(n.y) else (p.x, p.z)) for p in points]
            spots = []
            for axis, (a, b) in enumerate((across, up)):
                least, most = min(q[axis] for q in pair), max(q[axis] for q in pair)
                room = b - a - 0.02
                grow = min(1.0 / picture / (aspect if axis == 0 else 1.0), room / max(most - least, 1e-4))
                begin = a + 0.01 + rng.random() * max(room - (most - least) * grow, 0.0)
                spots.append([begin + (q[axis] - least) * grow for q in pair])
            for loop, u, v in zip(poly.loop_indices, *spots):
                layer.data[loop].uv = (u * Rock.share[0], 1.0 - (1.0 - v) * Rock.share[1])


def clad(m: Model, start: int = 0, end: int | None = None, seed: int = 0) -> None:
    """Lays the flat faces of these parts on basalt's or slate's sheet: an upright face takes a column's face, one that looks
    up a broken top."""
    rng = random.Random(seed)
    for ob in m.parts[start:end]:
        ob["rock"] = 1
        me = ob.data
        layer = me.uv_layers[0]
        for poly in me.polygons:
            points = [me.vertices[i].co for i in poly.vertices]
            n = poly.normal
            if abs(n.z) > 0.7:
                a, b = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                a, b = Vector((-n.y, n.x, 0.0)).normalized(), Vector((0, 0, 1))
            us, vs = [p.dot(a) for p in points], [p.dot(b) for p in points]
            wide, tall = max(max(us) - min(us), 0.02), max(max(vs) - min(vs), 0.02)
            if abs(n.z) > 0.7:
                k, grow = rng.randrange(4), (CAP - 12) / max(wide, tall, 0.5)
                spots = [((4 * FACE + 6 + (u - min(us)) * grow) / SIDE, 1.0 - (k * CAP + 6 + (v - min(vs)) * grow) / SIDE) for u, v in zip(us, vs)]
            else:
                k, lift = rng.randrange(4), rng.random()
                part = min(wide / 0.3, 1.0)         # a narrow face takes only a slice
                begin = rng.uniform(0, 1.0 - part)
                dense = FACE / SIDE / max(wide, 0.3)
                spots = [((k * FACE + 2 + (begin + (u - min(us)) / wide * part) * (FACE - 4)) / SIDE, lift + v * dense) for u, v in zip(us, vs)]
            for loop, (u, v) in zip(poly.loop_indices, spots):
                layer.data[loop].uv = (u * Rock.share[0], 1.0 - (1.0 - v) * Rock.share[1])


def open_sky(m, only: list, reach: float = 0.9, deep: float = 0.55, tint: tuple = (0.9, 0.86, 1.1), rays: int = 22, ground: bool = True) -> None:
    """Bakes into the colours of these parts how much sky each corner sees within `reach` m: `deep` of the light goes where
    it sees none, and what is left leans to `tint` (RGB factors). `ground`: the ground is in the way too."""
    points, faces = [], []
    for ob in m.parts:
        first = len(points)
        points += [v.co.copy() for v in ob.data.vertices]
        faces += [tuple(first + i for i in p.vertices) for p in ob.data.polygons]
    tree = BVHTree.FromPolygons(points, faces)
    rng = random.Random(5)
    ways = []
    for k in range(rays):
        up = (k + 0.5) / rays
        a = 2.39996 * k + rng.uniform(-0.2, 0.2)
        r = math.sqrt(1.0 - up * up)
        ways.append(Vector((math.cos(a) * r, math.sin(a) * r, up)))
    for ob in only:
        me = ob.data
        attr = me.color_attributes["Color"]
        known: dict = {}
        ups = [c.vector.copy() for c in me.corner_normals]
        for poly in me.polygons:
            if me.materials[poly.material_index].name.startswith("Glow"):
                continue
            for k in poly.loop_indices:
                p, n = me.vertices[me.loops[k].vertex_index].co, ups[k]
                key = (round(p.x, 3), round(p.y, 3), round(p.z, 3), round(n.x, 1), round(n.y, 1), round(n.z, 1))
                if key not in known:
                    side = n.orthogonal().normalized()
                    over = n.cross(side)
                    # From a little inside the face, so a corner is not lost in the neighbour it touches.
                    start_at = p.lerp(poly.center, 0.06) + n * 0.02
                    lost = 0.0
                    for w in ways:
                        d = side * w.x + over * w.y + n * w.z
                        hit = tree.ray_cast(start_at, d, reach)
                        far = hit[3] if hit[0] is not None else None
                        if ground and d.z < -0.02 and p.z < reach:
                            low = max(start_at.z, 0.0) / -d.z
                            far = low if far is None or low < far else far
                        if far is not None and far < reach:
                            lost += (1.0 - far / reach) ** 0.7
                    known[key] = lost / rays
                shut = min(known[key] * 1.25, 1.0) * deep
                c = attr.data[k].color
                attr.data[k].color = [min(c[i] * (1.0 - shut) * (1.0 + (tint[i] - 1.0) * shut), 1.0) for i in range(3)] + [1.0]
