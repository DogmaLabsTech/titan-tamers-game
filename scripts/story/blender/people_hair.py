"""The townspeople's hair, beards and glasses (build_people.py puts them on people_kit's head).

Every style is a smooth shell of hair close to the skull with a clean hairline, and big pointed locks laid
over it in layers that all follow one combing direction. Places on the head are written as (deg, up, out):
`deg` round from the middle of the face (90 is the person's right ear, 180 the back), `up` the angle above
the head's middle (90 is the crown), `out` metres off the skin.

Run by itself this file builds every style, checks it (no scalp showing, nothing over the eyes) and renders
contact sheets to $TMPDIR/people/hair/. Style: docs/art-style.md, "Surface and texture", Hair.
"""

import math
import os
import random
import sys
import traceback

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import people_kit as kit
from people_kit import HX, HY, HZ, Cage, X, Y, Z, ease, ellipsoid, plain, skull, soft_box, surface, weigh

CENTRE = Vector((HX, HY, HZ))
## people_kit.head() is this much bigger than its skull().
SKIN = 1.012
## About how round (radius, metres) the hair lies over the head.
ROUND = 0.13
## How much deeper (metres) than asked a lock's root lies, so its blunt end is never seen.
SINK = 0.008


# ---------------------------------------------------------------- places on the head

def ray(deg: float, up: float) -> Vector:
    """The direction from the head's middle to a place on it."""
    a, e = math.radians(deg), math.radians(up)
    return Vector((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), math.sin(e)))


def at(deg: float, up: float, out: float = 0.0) -> Vector:
    """The point `out` metres off the skin at (deg, up)."""
    u = ray(deg, up)
    return CENTRE + skull(u) * SKIN + u * out


def spot(x: float, y: float, z: float) -> Vector:
    """A point by its place from the head's centre height: x and y as they are, z from HZ."""
    return Vector((x, y, HZ + z))


def up_at(deg: float, z: float) -> float:
    """The angle `up` where the skin round at `deg` is z metres over the head's centre."""
    low, high = -80.0, 89.0
    for _ in range(24):
        mid = 0.5 * (low + high)
        if at(deg, mid).z - HZ < z:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def between(points: list, deg: float) -> float:
    """A soft curve through `points` (deg 0 to 180, value), the same on both sides of the head; points
    with a negative deg make the left side its own."""
    deg = (deg + 180.0) % 360.0 - 180.0
    side = [p for p in points if p[0] <= 0] if deg < 0 and any(p[0] < 0 for p in points) else [p for p in points if p[0] >= 0]
    side = sorted((abs(d), v) for d, v in side)
    deg = abs(deg)
    for (d0, v0), (d1, v1) in zip(side, side[1:]):
        if deg <= d1:
            return v0 + (v1 - v0) * ease((deg - d0) / (d1 - d0))
    return side[-1][1]


# ---------------------------------------------------------------- the hair's pieces

## Hairlines: (deg, metres over the head's centre). The head is open over 0.068 in front and 0.014 behind the ears.
SHORT = [(0, 0.060), (28, 0.060), (48, 0.050), (62, 0.022), (76, -0.012), (88, 0.010), (100, 0.008), (116, -0.040), (145, -0.070), (180, -0.076)]
SWEPT = [(0, 0.062), (30, 0.058), (50, 0.044), (64, 0.022), (76, 0.000), (88, 0.012), (100, 0.006), (116, -0.040), (145, -0.072), (180, -0.080)]


def shell(name: str, line: list, thick: float = 0.011, puffs: list = (), colour: str = "hair", around: int = 28) -> bpy.types.Object:
    """The closed cap of hair from the crown down to the hairline `line`, its edge turned under into the
    skin. `puffs` swell it: (deg, up, how wide in degrees, metres more)."""
    c = Cage(name)
    crown = at(0, 90, thick + sum(p[3] * math.exp(-((90 - p[1]) / p[2]) ** 2) for p in puffs))
    rows = []
    for f, share in ((0.17, 1.0), (0.35, 1.0), (0.53, 1.0), (0.70, 1.0), (0.85, 0.95), (0.955, 0.72), (1.0, -0.25)):
        row = []
        for k in range(around):
            deg = 360.0 * k / around
            up = 90.0 - f * (90.0 - up_at(deg, between(line, deg)))
            u = ray(deg, up)
            more = sum(p[3] * math.exp(-(math.degrees(u.angle(ray(p[0], p[1]))) / p[2]) ** 2) for p in puffs)
            row.append(c.vert(at(deg, up, (thick + more) * share), "head"))
        rows.append(row)
    c.fan(rows[0], crown, "head", colour)
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, colour)
    return c.finish(0)


def curve(pts: list, n: int) -> list:
    """n + 1 points, evenly spaced, of a smooth curve through all of `pts`."""
    p = [Vector(q) for q in pts]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    fine = []
    for k in range(len(p) - 3):
        a, b, c, d = p[k:k + 4]
        for t in (i / 12 for i in range(12)):
            fine.append(0.5 * (b * 2 + (c - a) * t + (a * 2 - b * 5 + c * 4 - d) * t * t + (b * 3 - a - c * 3 + d) * t ** 3))
    fine.append(p[-2])
    walked = [0.0]
    for a, b in zip(fine, fine[1:]):
        walked.append(walked[-1] + (b - a).length)
    out, k = [], 0
    for i in range(n + 1):
        want = walked[-1] * i / n
        while k < len(fine) - 2 and walked[k + 1] < want:
            k += 1
        out.append(fine[k].lerp(fine[k + 1], min(1.0, (want - walked[k]) / max(1e-9, walked[k + 1] - walked[k]))))
    return out


def outward(p: Vector) -> Vector:
    """Away from the head at p; level with the ground below the head's middle."""
    return (p - Vector((HX, HY, min(HZ, p.z)))).normalized()


def tress(bm: bmesh.types.BMesh, pts: list, half: float, out=None, flat: float = 0.36, root: float = 0.8, n: int = 7, tip: float = 2.4) -> None:
    """A long lock through all of `pts`, with people_kit.lock's section and ridge, that turns with the
    head as it goes round it (or faces `out`). `root` is how wide it starts (of `half`): small for a
    combed strand that is thin at both ends; a higher `tip` keeps it wide for longer (a blunter end)."""
    path = curve(pts, n)
    rows = []
    for i, q in enumerate(path[:-1]):
        t = i / n
        d = (path[i + 1] - path[max(i - 1, 0)]).normalized()
        nor = Vector(out) if out is not None else outward(q)
        nor = (nor - d * nor.dot(d)).normalized()
        side = d.cross(nor)
        w = half * (root + (1.05 - root) * ease(t / 0.45)) * (1.0 - t ** tip) ** 0.8
        h = w * flat
        rows.append([bm.verts.new(q + side * (w * a) + nor * (h * b))
                     for a, b in ((-1.0, -0.15), (-0.55, 0.75), (0.0, 1.15), (0.55, 0.75), (1.0, -0.15), (0.0, -0.8))])
    if out is None:
        hug(rows)
    for a, b in zip(rows, rows[1:]):
        for k in range(6):
            bm.faces.new((a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]))
    end = bm.verts.new(path[-1])
    for k in range(6):
        bm.faces.new((rows[-1][k], rows[-1][(k + 1) % 6], end))
    bm.faces.new(rows[0])


def comb(bm: bmesh.types.BMesh, places: list, half: float, **more) -> None:
    """tress() through places on the head (deg, up, out)."""
    tress(bm, [at(*q) for q in places], half, **more)


def tail(bm: bmesh.types.BMesh, middle: list, strands: list, n: int = 7) -> None:
    """A gathered tail of hair: strands round the curve `middle`, close together at the band, swelling out
    and running to staggered points. Each strand: (degrees round the curve, 0 is to the person's right;
    how far it bulges from it; how far down it reaches, 1 the end; half width; how much its tip flicks out)."""
    core = curve(middle, 24)
    for turn, bulge, reach, half, flick in strands:
        pts, a = [], math.radians(turn)
        out = Vector()
        for i in range(6):
            t = reach * i / 5
            k = min(23, int(t * 24))
            d = (core[k + 1] - core[max(0, k - 1)]).normalized()
            side = (X - d * d.x).normalized()
            e = side * math.cos(a) + d.cross(side) * math.sin(a)
            pts.append(core[k].lerp(core[k + 1], t * 24 - k) + e * (bulge * (0.15 + 0.85 * ease(i / 2)) * (1.0 - 0.35 * i / 5) + flick * (i / 5) ** 3))
            out += e
        tress(bm, pts, half, out, 0.5, 0.42, n)


def puff(bm: bmesh.types.BMesh, deg: float, up: float, out: float, half: tuple, turn: float = 0.0) -> None:
    """A soft round clump on the head: `half` its half sizes along the head, across and outwards, `turn` it in its place."""
    c = at(deg, up, out)
    m = kit.oriented(c, (1.0, 1.0, 1.0), outward(c)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Diagonal((*half, 1.0))
    put(bm, ellipsoid(m, 10, 6))


def hug(rows: list) -> None:
    """Bends the locks' slices (six points each) round the head, so a wide lock lies on it like a tile on
    a dome and its long edges do not stand off."""
    for r in rows:
        middle = (r[0].co + r[4].co) * 0.5
        down = outward(middle)
        for v in (r[0], r[1], r[3], r[4]):
            aside = v.co - middle
            v.co -= down * ((aside - down * aside.dot(down)).length_squared / (2.0 * ROUND))


def lay(bm: bmesh.types.BMesh, locks: list, flat: float = 0.36) -> None:
    """people_kit.lock for each of `locks`: (root, middle, tip, half width), the places as (deg, up, out);
    the lock runs through all three, its blunt root sunk into the shell."""
    for a, b, c, half in locks:
        a, b, c = at(a[0], a[1], a[2] - SINK), at(*b), at(*c)
        before = len(bm.verts)
        kit.lock(bm, [a, b * 2 - (a + c) * 0.5, c], half, b - CENTRE, flat)
        new = list(bm.verts)[before:-1]
        hug([new[i:i + 6] for i in range(0, len(new), 6)])


def row(bm: bmesh.types.BMesh, degs: list, ups: tuple, outs: tuple, half: float, lean: float = 0.0, seed: int = 1, loose: float = 1.0) -> None:
    """A layer of locks side by side at `degs`, from ups[0] down to ups[2], their tips swept `lean` degrees
    round the head, each a little different (`loose`)."""
    rng = random.Random(seed)
    for deg in degs:
        a, b, c = (rng.uniform(-1.0, 1.0) * loose for _ in range(3))
        lay(bm, [((deg - lean * 0.5, ups[0], outs[0]), (deg + a * 3, ups[1], outs[1]),
                  (deg + lean + a * 7, ups[2] + b * 5, outs[2] + 0.004 * c), half * (1.0 + 0.14 * c))])


def made(name: str, bm: bmesh.types.BMesh, colour: str = "hair") -> bpy.types.Object:
    return weigh(plain(name, bm, [colour]), "head")


def put(into: bmesh.types.BMesh, part: bmesh.types.BMesh) -> None:
    """Adds one mesh to another."""
    me = bpy.data.meshes.new("part")
    part.to_mesh(me)
    part.free()
    into.from_mesh(me)
    bpy.data.meshes.remove(me)


def hoop(bm: bmesh.types.BMesh, centre, axis, radius: float, thick: float, seg: int = 10, sides: int = 5, wide: float = 1.0) -> None:
    """A ring round `axis`: a hair band (`wide` stretches it along the axis) or a glasses' rim."""
    m = kit.oriented(centre, (1.0, 1.0, 1.0), axis, Z if abs(Vector(axis).normalized().z) < 0.9 else Y)
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        ring = []
        for k in range(sides):
            b = 2 * math.pi * (k + 0.5) / sides
            far = radius + thick * math.cos(b)
            ring.append(bm.verts.new(m @ Vector((far * math.cos(a), far * math.sin(a), thick * wide * math.sin(b)))))
        rows.append(ring)
    for i in range(seg):
        a, b = rows[i], rows[(i + 1) % seg]
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))


def band(centre, axis, radius: float, thick: float = 0.007) -> bpy.types.Object:
    """A soft hair band."""
    bm = bmesh.new()
    hoop(bm, centre, axis, radius, thick, 12, 4, 1.7)
    return made("hairband", bm, "trim")


def swirl(bm: bmesh.types.BMesh, centre, axis, radius: float, tall: float = 0.85, turns: float = 0.62, strands: int = 4) -> None:
    """A bun: a soft ball whose strands wind round `axis` into its middle."""
    axis = Vector(axis).normalized()
    side = axis.cross(Z if abs(axis.z) < 0.9 else Y).normalized()
    fwd = axis.cross(side)
    put(bm, ellipsoid(kit.oriented(centre, (radius * 0.93, radius * 0.93, radius * tall * 0.93), axis, side), 10, 7))
    for s in range(strands):
        pts = []
        for i in range(6):
            t = i / 5
            a = 2 * math.pi * (s / strands + turns * t)
            p = math.radians(118 - 108 * t)
            pts.append(Vector(centre) + (side * math.cos(a) + fwd * math.sin(a)) * (math.sin(p) * radius) + axis * (math.cos(p) * radius * tall))
        path = curve(pts, 7)
        wound(bm, path, Vector(centre), radius * 0.52)


def wound(bm: bmesh.types.BMesh, path: list, centre: Vector, half: float) -> None:
    """One strand of a bun along `path`, facing away from the bun's middle all the way."""
    n = len(path) - 1
    rows = []
    for i, q in enumerate(path):
        t = i / n
        d = (path[min(i + 1, n)] - path[max(i - 1, 0)]).normalized()
        nor = (q - centre).normalized()
        nor = (nor - d * nor.dot(d)).normalized()
        side = d.cross(nor)
        w = half * (0.55 + 0.45 * math.sin(math.pi * min(1.0, t * 1.15))) * (1.0 - 0.55 * t)
        rows.append([bm.verts.new(q + side * (w * a) + nor * (w * b)) for a, b in ((-1.0, -0.2), (-0.5, 0.30), (0.5, 0.30), (1.0, -0.2), (0.0, -0.5))])
    for a, b in zip(rows, rows[1:]):
        for k in range(5):
            bm.faces.new((a[k], a[(k + 1) % 5], b[(k + 1) % 5], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])


def curl(bm: bmesh.types.BMesh, deg: float, up: float, out: float, size: float, turn: float, start: float) -> None:
    """One fat round curl lying on the head: a thick strand winding into its own middle, its middle highest.
    `turn` 1 or -1 is the way it winds, `start` (degrees) where it begins."""
    c = at(deg, up, out)
    nor = outward(c) if up > -20 else (c - CENTRE).normalized()
    side = nor.cross(Z).normalized() if abs(nor.z) < 0.95 else X.copy()
    top = side.cross(nor)
    steps, sides = 7, 5
    path, thick = [], []
    for i in range(steps + 1):
        t = i / steps
        a = math.radians(start + turn * 330.0 * t)
        r = size * (0.66 - 0.50 * t)
        path.append(c + (side * math.cos(a) + top * math.sin(a)) * r + nor * (size * 0.42 * ease(t)))
        thick.append(size * (0.28 + 0.20 * math.sin(math.pi * min(1.0, 0.25 + 0.75 * t))))
    rows = []
    for i, q in enumerate(path):
        d = (path[min(i + 1, steps)] - path[max(i - 1, 0)]).normalized()
        n = (nor - d * nor.dot(d)).normalized()
        b = d.cross(n)
        rows.append([bm.verts.new(q + (b * math.cos(2 * math.pi * k / sides) + n * math.sin(2 * math.pi * k / sides)) * thick[i]) for k in range(sides)])
    for a, b in zip(rows, rows[1:]):
        for k in range(sides):
            bm.faces.new((a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])


# ---------------------------------------------------------------- the kids

def messy(bvh) -> list:
    """A kid's tousled short hair: it turns round a whorl at the crown and flicks up and out all over, the fringe swept to one side."""
    bm = bmesh.new()
    row(bm, [114, 141, 168, 195, 222, 246], (26, -10, -42), (0.004, 0.017, 0.013), 0.037, 10, 3)
    row(bm, [71, -71], (42, 14, -12), (0.004, 0.016, 0.009), 0.028, -4, 5, 0.4)
    row(bm, [92, 126, 160, 197, 232, 266], (66, 30, -8), (0.004, 0.022, 0.034), 0.043, 16, 8)
    lay(bm, [((74, 66, 0.002), (46, 44, 0.020), (22, 14, 0.012), 0.036), ((44, 72, 0.004), (18, 47, 0.024), (-5, 11, 0.013), 0.040),
             ((14, 74, 0.006), (-14, 47, 0.027), (-31, 14, 0.014), 0.037), ((-20, 72, 0.004), (-42, 42, 0.022), (-57, 7, 0.016), 0.036),
             ((88, 60, 0.002), (67, 34, 0.018), (53, 4, 0.012), 0.032)])
    lay(bm, [((180, 74, 0.002), (72, 74, 0.024), (47, 46, 0.029), 0.042), ((180, 72, 0.002), (-70, 74, 0.024), (-54, 44, 0.031), 0.043),
             ((180, 72, 0.002), (118, 60, 0.024), (108, 30, 0.034), 0.043), ((180, 72, 0.002), (-124, 58, 0.024), (-106, 26, 0.036), 0.043),
             ((170, 74, 0.002), (180, 54, 0.024), (186, 22, 0.036), 0.043), ((176, 70, 0.0), (30, 82, 0.027), (4, 60, 0.034), 0.036)], 0.42)
    return [shell("hair.messy", SHORT, 0.012, [(180, 60, 50, 0.004)]), made("locks.messy", bm)]


def bob(bvh) -> list:
    """A kid's chin-length bob: a full fringe, the ends curling in, the left side tucked behind the ear under a clip."""
    bm = bmesh.new()
    for deg, half, lean, end in ((78, 0.042, -8, -46), (103, 0.036, 3, -50), (128, 0.050, -5, -46), (158, 0.040, 4, -52), (184, 0.052, -4, -47),
                                 (212, 0.038, 5, -52), (237, 0.048, -3, -46)):
        comb(bm, [(deg, 76, -0.003), (deg, 42, 0.018), (deg + lean * 0.5, 2, 0.030), (deg + lean, -30, 0.028), (deg + lean, end, 0.004)], half, tip=4.5)
    comb(bm, [(60, 64, -0.004), (66, 34, 0.020), (64, -4, 0.018), (56, -34, 0.007)], 0.028, tip=3.0, n=6)
    comb(bm, [(-42, 66, -0.004), (-66, 40, 0.018), (-94, 16, 0.020), (-116, -16, 0.024), (-122, -44, 0.008)], 0.038, tip=3.5)
    comb(bm, [(-34, 60, -0.004), (-54, 38, 0.014), (-78, 21, 0.013), (-106, 0, 0.012)], 0.026, n=6)
    for deg, half, end in ((46, 0.030, 12), (25, 0.037, 15), (1, 0.033, 11), (-19, 0.036, 15), (-39, 0.028, 13)):
        comb(bm, [(deg * 1.2, 74, -0.004), (deg * 1.05, 48, 0.025), (deg, 27, 0.021), (deg * 0.95, end, 0.010)], half, tip=3.6, n=6)
    clip = bmesh.new()
    for up, turn in ((29, -30), (20, -22)):
        p = at(-70, up, 0.026)
        part = soft_box((0, 0, 0), (0.021, 0.0058, 0.0045), 1)
        bmesh.ops.transform(part, matrix=kit.oriented(p, (1, 1, 1), outward(p)) @ Matrix.Rotation(math.radians(turn), 4, "Z"), verts=part.verts)
        put(clip, part)
    return [shell("hair.bob", SHORT, 0.013, [(180, 30, 60, 0.006)]), made("locks.bob", bm), made("clip.bob", clip, "trim")]


def pigtails(bvh) -> list:
    """A kid's two low bunches with bands, a centre parting and a soft fringe."""
    bm = bmesh.new()
    out = [shell("hair.pigtails", SHORT, 0.011)]
    for s in (1, -1):
        combed(bm, (s * 122, -22), [(s * 10, 70), (s * 174, 78), (s * 175, 48), (s * 175, 18), (s * 174, -12)], 0.040, 0.016)
        lay(bm, [((s * 5, 68, 0.004), (s * 15, 45, 0.021), (s * 27, 12, 0.012), 0.033), ((s * 3, 58, 0.003), (s * 8, 38, 0.017), (s * 9, 15, 0.010), 0.022),
                 ((s * 8, 74, 0.004), (s * 38, 46, 0.020), (s * 55, 5, 0.013), 0.036)])
        knot = at(s * 121, -26, 0.022)
        away = Vector((s * 0.62, -0.34, -0.70)).normalized()
        out.append(band(knot + away * 0.004, away, 0.019, 0.0085))
        middle = [knot - away * 0.008, knot + away * 0.034 + X * (s * 0.012), knot + Vector((s * 0.058, -0.026, -0.052)),
                  knot + Vector((s * 0.050, -0.030, -0.108))]
        tail(bm, middle, [(0 if s > 0 else 180, 0.021, 0.94, 0.038, 0.012), (90, 0.018, 1.0, 0.038, 0.0), (270, 0.018, 0.86, 0.038, 0.006),
                          (180 if s > 0 else 0, 0.016, 0.76, 0.034, 0.0)], 6)
    return out + [made("locks.pigtails", bm)]


def curls(bvh) -> list:
    """A kid's round cloud of curly hair: fat soft clumps with round curls winding out of them."""
    bm = bmesh.new()
    rng = random.Random(11)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    places = []
    for i in range(46):
        up = math.degrees(math.asin(1.0 - 2.0 * (i + 0.5) / 46))
        deg = (math.degrees(i * golden) + 180.0) % 360.0 - 180.0
        if at(deg, up).z - HZ > between(SHORT, deg) + (0.022 if abs(deg) < 60 else 0.034 if abs(deg) < 125 else 0.010):
            places.append((deg, up))
    for i, (deg, up) in enumerate(places):
        if i % 2:
            curl(bm, deg, up, 0.024, 0.046 * rng.uniform(0.94, 1.08), 1 if i % 4 == 1 else -1, rng.uniform(0, 360))
        else:
            wide = rng.uniform(0.040, 0.045)
            puff(bm, deg, up, 0.016, (wide, wide * 0.9, 0.028), rng.uniform(0, 180))
    for deg, up, size in ((36, 29, 0.030), (12, 27, 0.032), (-14, 28, 0.031), (-38, 28, 0.030)):
        curl(bm, deg, up, 0.014, size, 1 if deg > 0 else -1, 250)
    return [shell("hair.curls", SHORT, 0.016, around=24), made("locks.curls", bm)]


# ---------------------------------------------------------------- the grown-ups

def short_part(bvh) -> list:
    """A man's neat short hair: parted on his left, full at the front, short sides, a clean nape."""
    bm = bmesh.new()
    row(bm, [122, 151, 180, 209, 238], (28, -8, -38), (0.004, 0.011, 0.006), 0.036, 0, 6, 0.4)
    row(bm, [72, -72], (38, 12, -9), (0.004, 0.010, 0.006), 0.024, 0, 2, 0.2)
    for places, half in (([(-36, 48, -0.002), (-6, 52, 0.031), (28, 40, 0.025), (54, 17, 0.012)], 0.038),
                         ([(-40, 60, -0.002), (8, 66, 0.036), (58, 46, 0.024), (80, 12, 0.012)], 0.044),
                         ([(-60, 72, -0.002), (70, 80, 0.030), (100, 48, 0.019), (107, 8, 0.012)], 0.046),
                         ([(-130, 74, -0.002), (150, 72, 0.024), (138, 40, 0.018), (132, 0, 0.012)], 0.046),
                         ([(-32, 40, -0.003), (-14, 40, 0.022), (6, 34, 0.018), (24, 22, 0.010)], 0.026)):
        comb(bm, places, half, n=6)
    lay(bm, [((-42, 58, 0.002), (-64, 39, 0.014), (-82, 8, 0.009), 0.036), ((-62, 68, 0.002), (-96, 42, 0.016), (-114, 1, 0.011), 0.042),
             ((-118, 74, 0.002), (-138, 42, 0.017), (-144, -3, 0.012), 0.044), ((180, 72, 0.002), (178, 38, 0.018), (174, -6, 0.013), 0.044)])
    return [shell("hair.short", SHORT, 0.010, [(20, 60, 34, 0.007)]), made("locks.short", bm)]


def long_wave(bvh) -> list:
    """A woman's wavy hair to the shoulders, parted at the side, falling behind them."""
    bm = bmesh.new()
    for i, (deg, x, z, half) in enumerate(((126, 0.098, -0.205, 0.044), (149, 0.060, -0.238, 0.048), (172, 0.020, -0.222, 0.048),
                                           (195, -0.022, -0.242, 0.048), (218, -0.062, -0.220, 0.048), (238, -0.100, -0.208, 0.044))):
        w = 0.016 if i % 2 else -0.016
        tress(bm, [at(deg, 70, -0.003), at(deg, 28, 0.020), at(deg + w * 300, -8, 0.026), spot(x * 1.12 + w, -0.122 + w * 0.4, -0.090),
                   spot(x * 1.0 - w, -0.146 - w * 0.4, -0.155), spot(x * 1.12 + w * 0.9, -0.150, z)], half, tip=3.2, n=10)
    for s, start in ((1, 2), (-1, -46)):
        comb(bm, [(start, 68, -0.003), (s * 60, 38, 0.024), (s * 74, 8, 0.018), (s * 82, -20, 0.027),
                  (s * 88, -44, 0.014), (s * 78, -56, 0.034)], 0.034, tip=3.0, n=9)
        tress(bm, [at(start + s * 14, 76, -0.003), at(s * 86, 46, 0.020), at(s * 101, 8, 0.026), at(s * 104, -20, 0.040), spot(s * 0.112, -0.062, -0.105),
                   spot(s * 0.126, -0.106, -0.150), spot(s * 0.118, -0.128, -0.190)], 0.045, tip=3.0, n=10)
    comb(bm, [(-34, 54, -0.003), (-6, 50, 0.028), (24, 32, 0.020), (44, 8, 0.013)], 0.038, n=6)
    comb(bm, [(-36, 64, -0.003), (14, 62, 0.032), (52, 34, 0.022), (64, -8, 0.017)], 0.042)
    lay(bm, [((-38, 52, 0.002), (-49, 32, 0.018), (-58, 2, 0.013), 0.030)])
    return [shell("hair.long", SHORT, 0.012, [(20, 60, 40, 0.005)]), made("locks.long", bm)]


def combed(bm: bmesh.types.BMesh, knot: tuple, starts: list, half: float, lift: float = 0.014) -> None:
    """Strands swept from the hairline (`starts`: deg, up) over the head to a bun or tail at `knot` (deg, up)."""
    end = ray(*knot)
    for deg, up in starts:
        first = ray(deg, up)
        pts = []
        for i in range(5):
            t = 0.02 + 0.93 * i / 4
            u = (first * (1 - t) + end * t).normalized()
            pts.append(CENTRE + skull(u) * SKIN + u * (lift * (0.10 + 0.90 * math.sin(math.pi * min(0.5, 0.03 + 1.6 * t))) if t < 0.3 else lift * (0.50 + 0.50 * math.sin(math.pi * (0.04 + 0.86 * t)))))
        tress(bm, pts, half, root=0.10, n=7 if first.angle(end) > 1.6 else 6)


def bun(bvh) -> list:
    """A woman's hair pulled up into a loose high bun, two loose locks by the ears."""
    bm = bmesh.new()
    combed(bm, (180, 62), [(-8, 27), (24, 26), (-38, 24), (54, 19), (-62, 14), (82, 9), (-88, 9), (122, -22),
                           (-122, -22), (152, -32), (-152, -32), (180, -33)], 0.040, 0.015)
    axis = ray(180, 58)
    middle = at(180, 63, 0.050)
    swirl(bm, middle, axis, 0.060, 0.82)
    for s in (1, -1):
        comb(bm, [(s * 54, 30, 0.0), (s * 68, 14, 0.013), (s * 72, -14, 0.017), (s * 64, -40, 0.013)], 0.020, n=6)
    lay(bm, [((10, 58, 0.004), (26, 42, 0.021), (45, 13, 0.012), 0.028)])
    kit.lock(bm, [middle + Vector((0.02, 0.0, 0.01)), middle + Vector((0.058, 0.0, 0.022)), middle + Vector((0.088, -0.012, 0.006))], 0.018, Z)
    return [shell("hair.bun", SWEPT, 0.009), made("locks.bun", bm), band(at(180, 62, 0.013), axis, 0.036, 0.0095)]


def ponytail(bvh) -> list:
    """The gym leader's: a swept fringe and a big high ponytail that swings out and falls to her shoulders."""
    bm = bmesh.new()
    combed(bm, (180, 46), [(50, 22), (-52, 20), (82, 9), (-86, 9), (122, -22), (-122, -22), (155, -33), (-155, -33)], 0.042, 0.015)
    comb(bm, [(-32, 60, -0.003), (-4, 52, 0.029), (22, 32, 0.021), (38, 9, 0.013)], 0.038, n=6)
    comb(bm, [(-34, 70, -0.003), (18, 64, 0.033), (54, 34, 0.022), (66, -20, 0.017)], 0.040)
    lay(bm, [((-32, 52, 0.003), (-14, 37, 0.019), (6, 15, 0.011), 0.026), ((-36, 62, 0.004), (-54, 34, 0.021), (-64, -18, 0.017), 0.034)])
    knot, axis = at(180, 47, 0.018), Vector((0.0, -0.80, 0.60)).normalized()
    tail(bm, [knot - axis * 0.006, knot + axis * 0.050, spot(0.0, -0.205, 0.128), spot(0.004, -0.246, 0.045),
              spot(0.010, -0.232, -0.045), spot(0.026, -0.262, -0.150)],
         [(90, 0.026, 1.0, 0.052, 0.010), (25, 0.036, 0.90, 0.048, 0.020), (155, 0.036, 0.95, 0.048, 0.014), (325, 0.030, 0.80, 0.044, 0.010),
          (215, 0.030, 0.84, 0.044, 0.006), (270, 0.018, 0.70, 0.044, 0.0), (60, 0.048, 0.60, 0.034, 0.026)], 9)
    return [shell("hair.ponytail", SWEPT, 0.009), made("locks.ponytail", bm), band(knot + axis * 0.014, axis, 0.026, 0.0110)]


# ---------------------------------------------------------------- the old ones

def scalp(bvh) -> bpy.types.Object:
    """The bald crown: skin that closes the skull, its edge lying just on the head's own skin."""
    c = Cage("scalp")
    around = 28
    rows = []
    for f in (0.2, 0.4, 0.6, 0.8, 0.94, 1.0):
        ring = []
        for k in range(around):
            deg = 360.0 * k / around
            edge = up_at(deg, between([(0, 0.052), (84, 0.050), (101, 0.004), (180, 0.002)], deg))
            hem = ray(deg, edge)
            fit = (surface(bvh, CENTRE, hem)[0] - CENTRE).length / (skull(hem) * SKIN).length
            u = ray(deg, 90.0 - f * (90.0 - edge))
            ring.append(c.vert(CENTRE + skull(u) * (SKIN * fit) + u * (-0.0012 if f == 1.0 else 0.0005), "head"))
        rows.append(ring)
    c.fan(rows[0], at(0, 90), "head", "skin")
    for a, b in zip(rows, rows[1:]):
        c.bridge(a, b, "skin")
    return c.finish(0)


def horseshoe(name: str, first: float, top: list, low: list, thick: float) -> bpy.types.Object:
    """A band of hair round the back of the head from ear to ear, between the heights `top` and `low`, its edges in the skin."""
    c = Cage(name)
    cols = 18
    grid = []
    for k in range(cols + 1):
        deg = first + (360.0 - 2 * first) * k / cols
        a, b = up_at(deg, between(top, deg)), up_at(deg, between(low, deg))
        end = 1.0 if 0 < k < cols else -0.2
        grid.append([c.vert(at(deg, a + (b - a) * f, thick * share * (end if share > 0 else 1.0)), "head")
                     for f, share in ((0.0, -0.25), (0.10, 0.7), (0.35, 1.0), (0.65, 1.0), (0.92, 0.7), (1.0, -0.25))])
    for a, b in zip(grid, grid[1:]):
        c.bridge(a, b, "hair", False)
    return c.finish(0)


def elder_sides(bvh) -> list:
    """An old man's: a smooth bald crown with fluffy tufts at the sides and the back."""
    bm = bmesh.new()
    for s in (1, -1):
        puff(bm, s * 90, 13, 0.006, (0.036, 0.026, 0.017), s * -20)
        puff(bm, s * 110, 8, 0.008, (0.038, 0.030, 0.019))
        lay(bm, [((s * 74, 13, 0.004), (s * 90, 19, 0.022), (s * 110, 16, 0.027), 0.030),
                 ((s * 88, 6, 0.006), (s * 106, 8, 0.026), (s * 124, 0, 0.030), 0.034),
                 ((s * 104, 0, 0.006), (s * 116, -8, 0.024), (s * 126, -24, 0.022), 0.035),
                 ((s * 74, 16, 0.003), (s * 74, 0, 0.012), (s * 71, -20, 0.007), 0.019)])
    for deg, up in ((132, 9), (156, 7), (180, 9), (204, 7), (228, 9)):
        puff(bm, deg, up, 0.008, (0.038, 0.029, 0.018), deg - 180)
    row(bm, [144, 168, 192, 216], (4, -10, -26), (0.012, 0.030, 0.030), 0.036, 8, 4)
    row(bm, [127, 153, 180, 207, 233], (2, -24, -44), (0.004, 0.016, 0.012), 0.036, 0, 9, 0.7)
    ring = horseshoe("hair.sides", 72, [(0, 0.03), (72, 0.030), (100, 0.040), (140, 0.036), (180, 0.036)],
                     [(0, -0.01), (72, -0.010), (88, 0.010), (102, 0.004), (118, -0.045), (180, -0.076)], 0.013)
    return [scalp(bvh), ring, made("locks.sides", bm)]


def elder_bun(bvh) -> list:
    """An old woman's soft hair, swept back and puffy at the sides, with a low round bun."""
    bm = bmesh.new()
    combed(bm, (180, -8), [(0, 27), (22, 26), (-22, 26), (150, -34), (-150, -34)], 0.044, 0.022)
    for s in (1, -1):
        for places, half in (([(38, 24, 0.004), (58, 38, 0.028), (88, 34, 0.036), (122, 14, 0.028), (156, -4, 0.014)], 0.042),
                             ([(54, 19, 0.004), (72, 24, 0.024), (98, 16, 0.032), (128, 2, 0.026), (158, -8, 0.014)], 0.038)):
            comb(bm, [(s * d, u, o) for d, u, o in places], half, root=0.4)
        comb(bm, [(s * 60, 22, 0.0), (s * 70, 8, 0.013), (s * 73, -10, 0.014), (s * 66, -28, 0.010)], 0.019, n=6)
    swirl(bm, at(180, -8, 0.042), ray(180, -4), 0.054, 0.82)
    return [shell("hair.elder", SWEPT, 0.013, [(88, 28, 28, 0.010), (-88, 28, 28, 0.010), (0, 56, 30, 0.006)]), made("locks.elder", bm)]


# ---------------------------------------------------------------- beards and glasses

def beard(bvh) -> list:
    """A grandfather's full round beard from ear to ear, the mouth left free."""
    c = Cage("beard")
    top = [(0, -0.087), (9, -0.084), (18, -0.064), (34, -0.054), (56, -0.040), (72, -0.014), (84, 0.012)]
    cols = 14
    grid = []
    for k in range(cols + 1):
        deg = -86.0 + 172.0 * k / cols
        a = up_at(deg, between(top, deg))
        b = -68.0 + 30.0 * ease((abs(deg) - 30) / 56)
        thin = 1.0 - 0.6 * ease((abs(deg) - 40) / 46)
        grid.append([c.vert(at(deg, a + (b - a) * f, out * thin if 0 < k < cols else -0.002), "head")
                     for f, out in ((0.0, -0.003), (0.12, 0.012), (0.55, 0.026), (1.0, 0.016))])
    for a, b in zip(grid, grid[1:]):
        c.bridge(a, b, "hair", False)
    bm = bmesh.new()
    lay(bm, [((s * 54, -26, 0.006), (s * 50, -46, 0.030), (s * 36, -62, 0.042), 0.036) for s in (1, -1)]
        + [((s * 27, -34, 0.008), (s * 25, -54, 0.036), (s * 12, -68, 0.060), 0.038) for s in (1, -1)]
        + [((2, -42, 0.012), (0, -58, 0.042), (-3, -71, 0.076), 0.036)], 0.42)
    return [c.finish(0), made("locks.beard", bm)]


def moustache(bvh) -> list:
    """A bushy moustache: two fat locks from under the nose, out and down past the corners of the mouth."""
    bm = bmesh.new()
    for s in (1, -1):
        pts = [surface(bvh, (x * s, HY - 0.02, HZ + z), (0, 1, 0))[0] + Y * lift
               for x, z, lift in ((-0.002, -0.0620, 0.005), (0.026, -0.0635, 0.0085), (0.052, -0.0840, 0.006))]
        kit.lock(bm, [pts[0], pts[1] * 2 - (pts[0] + pts[2]) * 0.5, pts[2]], 0.0140, Vector((0.25 * s, 1, 0.1)), 0.5)
    return [made("moustache", bm)]


def wire(bm: bmesh.types.BMesh, pts: list, r: float) -> None:
    """A thin square wire through `pts`, closed at both ends."""
    rows = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(Z).normalized()
        b = a.cross(d)
        rows.append([bm.verts.new(p + (a * math.cos(q) + b * math.sin(q)) * r) for q in (math.pi / 4 + k * math.pi / 2 for k in range(4))])
    for a, b in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(rows[0])
    bm.faces.new(rows[-1])


def glasses(bvh) -> list:
    """Round thin metal frames before the eyes, a bridge over the nose and arms to the ears; no lenses."""
    bm = bmesh.new()
    r, wide = 0.0280, 0.0022
    ex, ez = kit.EYE_X + 0.0015, HZ + kit.EYE_Z + 0.001
    rim = [(ex + r * math.cos(a), ez + r * math.sin(a)) for a in (2 * math.pi * k / 16 for k in range(16))]
    front = max(surface(bvh, (x, HY - 0.02, z), (0, 1, 0))[0].y - (ex - x) * 0.16 for x, z in rim) + 0.0050
    for s in (1, -1):
        hoop(bm, (s * ex, front, ez), (s * 0.16, 1, 0), r, wide, 18, 4)
        pts = [Vector((s * (ex + r), front - r * 0.16, ez + 0.006))]
        for y, z in ((HY + 0.050, 0.004), (HY + 0.002, 0.008)):
            p = surface(bvh, (0, y, HZ + z), (s, 0, 0))[0]
            pts.append(p + X * (s * 0.0045))
        pts.append(Vector((s * 0.1130, HY - 0.032, HZ - 0.008)))
        wire(bm, pts, wide)
    inner = ex - r
    wire(bm, [Vector((x, front + r * 0.16 + y, ez + 0.006 + z)) for x, y, z in ((inner, -0.001, 0.0), (0.0, 0.002, 0.005), (-inner, -0.001, 0.0))], wide)
    return [made("glasses", bm, "metal")]


# ---------------------------------------------------------------- the check and the contact sheets

STYLES = [messy, bob, pigtails, curls, short_part, long_wave, bun, ponytail, elder_sides, elder_bun]
EXTRAS = [beard, moustache, glasses]


def triangles(parts: list) -> int:
    return sum(len(p.vertices) - 2 for ob in parts for p in ob.data.polygons)


def check(name: str, parts: list, head_bvh) -> None:
    """Prints a style's triangles, any scalp that shows and any hair over the eyes."""
    trees = [kit.bvh_of(ob) for ob in parts]
    bare = 0
    for deg in range(0, 360, 6):
        for up in range(-10, 90, 5):
            u = ray(deg, up)
            if head_bvh.ray_cast(CENTRE, u)[0] is None and all(t.ray_cast(CENTRE, u)[0] is None for t in trees):
                bare += 1
    eyes = 0
    for ob in parts:
        if ob.name.startswith("glasses"):
            continue
        for v in ob.data.vertices:
            p = v.co - CENTRE
            eyes += p.y > 0.05 and abs(abs(p.x) - kit.EYE_X) < 0.022 and -0.034 < p.z < 0.010
    low = min(v.co.z for ob in parts for v in ob.data.vertices)
    body = sum(1 for ob in parts for v in ob.data.vertices if v.co.z < 1.30 and v.co.y > -0.10 and abs(v.co.x) < 0.17)
    print("HAIR %-12s %5d triangles, %d bare spots, %d points over the eyes, lowest %.3f, %d points in the shoulders"
          % (name, triangles(parts), bare, eyes, low, body))


def sheets(built: list, folder: str) -> None:
    """Renders the styles in rows: front, three-quarter, side, back and down on the crown; one picture for every three styles."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.world = scene.world or bpy.data.worlds.new("World")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.72, 1.0)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.55
    scene.view_settings.view_transform = "Standard"
    for energy, turn in ((3.2, (50, 0, 150)), (0.8, (70, 0, -140))):
        light = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
        light.data.energy = energy
        light.data.angle = 0.2
        light.rotation_euler = [math.radians(d) for d in turn]
        scene.collection.objects.link(light)
    kit.stand_in("hair").node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*kit.hexc("8a5633"), 1.0)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.rotation_euler = (math.radians(86), 0, math.radians(180))
    scene.collection.objects.link(cam)
    scene.camera = cam
    turns = ((0, 0), (-38, 0), (90, 0), (180, 0), (150, 48))
    wide, tall = 0.46, 0.50
    for name, parts in built:
        for ob in parts:
            ob.hide_render = True
    for start in range(0, len(built), 3):
        group = built[start:start + 3]
        copies = []
        for r, (name, parts) in enumerate(group):
            for c, (turn, nod) in enumerate(turns):
                for ob in parts:
                    twin = bpy.data.objects.new("twin", ob.data)
                    twin.matrix_world = Matrix.Translation((-(c - 2) * wide, 0, -r * tall)) @ Matrix.Translation(CENTRE) \
                        @ Matrix.Rotation(math.radians(-nod), 4, "X") @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation(-CENTRE)
                    scene.collection.objects.link(twin)
                    copies.append(twin)
        cam.data.ortho_scale = max(wide * 5, tall * len(group))
        cam.location = Vector((0, 0, 1.400 - (len(group) - 1) * tall / 2)) + Vector((0, 4 * math.sin(math.radians(86)), 4 * math.cos(math.radians(86))))
        scene.render.resolution_x, scene.render.resolution_y = 1700, round(1700 * tall / (wide * 5)) * len(group)
        scene.render.filepath = os.path.join(folder, "hair-%s.png" % "-".join(n for n, _ in group))
        bpy.ops.render.render(write_still=True)
        for twin in copies:
            bpy.data.objects.remove(twin)


def main() -> None:
    """Builds, checks and renders every style, or the ones named after `--` (with `mesh`: no pictures). A style
    that fails is reported and left out, so the others still get their pictures."""
    asked = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    names = [a for a in asked if a != "mesh"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    skin = kit.head()
    bvh = kit.bvh_of(skin)
    person = [skin, kit.neck(), kit.ear(1.0), kit.ear(-1.0), *kit.face(bvh)]
    body = made("body", ellipsoid(Matrix.Translation((0, -0.004, 1.195)) @ Matrix.Diagonal((0.185, 0.095, 0.060, 1.0)), 24, 12), "top")
    built = []
    for style in STYLES + EXTRAS:
        if names and style.__name__ not in names:
            continue
        try:
            parts = style(bvh)
            if style in EXTRAS:
                print("HAIR %-12s %5d triangles" % (style.__name__, triangles(parts)))
                parts = elder_sides(bvh) + parts
            else:
                check(style.__name__, parts, bvh)
        except Exception:
            print("HAIR %s FAILED" % style.__name__)
            traceback.print_exc()
            continue
        built.append((style.__name__, person + [body] + parts))
    if "mesh" not in asked:
        folder = os.path.join(os.environ.get("TMPDIR", "."), "people", "hair")
        os.makedirs(folder, exist_ok=True)
        sheets(built, folder)


if __name__ == "__main__":
    main()
