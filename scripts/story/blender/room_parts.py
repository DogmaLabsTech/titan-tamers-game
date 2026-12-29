"""Parts the four rooms share (build_home.py, build_shop.py, build_medical.py, build_gym.py): walls with
panelling, rails and cornices, windows with a view and curtains, lamps, shelves, books and pictures.
Run only inside Blender 5 (or its bpy package).

What hangs on a wall is built as if on a wall facing south at the origin (Godot axes: x along it, up,
z out of it) in a Kit of its own, then `hang` puts it on the room's back, left or right wall.
"""

import math
import random

import bmesh
import room_finish
from mathutils import Matrix, Vector
from mathutils.geometry import tessellate_polygon
from room_kit import C, Kit, at

BRASS = C("c9973e")
SHADE_LIT = C("ffe3ad")
IRON = C("3a3440")
PAPER = C("f3e8cc")
LEAVES = (C("3f7a22"), C("528c29"), C("6aa232"))
BOOKS = ("b2302c", "2e7d74", "3a5f9c", "d2a046", "6b4a86", "4c7d3a", "c8643c", "2b3566", "e6d6b0")


# ---------------------------------------------------------------- putting parts in place
def pour(into: Kit, kit: Kit, m: Matrix) -> None:
    """Adds `kit`'s parts to `into`, moved by `m`."""
    base = len(into.verts)
    turn = m.to_3x3()
    into.verts += [m @ v for v in kit.verts]
    into.faces += [[base + n for n in f] for f in kit.faces]
    into.grains += [turn @ g for g in kit.grains]
    for part in ("colours", "glow", "paints", "lits"):
        getattr(into, part).extend(getattr(kit, part))


def on_wall(wall: str, along: float, size: tuple) -> Matrix:
    """Where a part made for `hang` goes: wall "back" (`along` is Godot x), "left" or "right" (`along`
    is Godot z) of a room `size` (x, z) big."""
    if wall == "back":
        return Matrix.Translation(at(along, 0.0, -size[1] / 2))
    side = -1 if wall == "left" else 1
    return Matrix.Translation(at(side * size[0] / 2, 0.0, along)) @ Matrix.Rotation(-side * math.pi / 2, 4, "Z")


def spot_on(wall: str, along: float, size: tuple, x: float, up: float, out: float) -> tuple:
    """The Godot spot of (x, up, out) of a part hung there (for its Lamp)."""
    v = on_wall(wall, along, size) @ at(x, up, out)
    return (v.x, v.z, -v.y)


def poly(kit: Kit, outline: list, out: float, colour: tuple, paint: str = "picture") -> None:
    """A flat shape (one layer) facing south, `out` from the wall."""
    bm = bmesh.new()
    corners = [bm.verts.new(at(x, up, out)) for x, up in outline]
    for tri in tessellate_polygon([[Vector((x, up, 0.0)) for x, up in outline]]):
        a, b, c = (corners[i] for i in tri)
        bm.faces.new((a, b, c) if (b.co - a.co).cross(c.co - a.co).y < 0.0 else (a, c, b))
    kit.add(bm, colour, paint=paint, recalc=False)


def floor_poly(kit: Kit, outline: list, up: float, colour: tuple, paint: str = "fabric") -> None:
    """A flat shape (one layer) lying face up, its points Godot (x, z)."""
    bm = bmesh.new()
    corners = [bm.verts.new(at(x, up, z)) for x, z in outline]
    for tri in tessellate_polygon([[Vector((x, -z, 0.0)) for x, z in outline]]):
        a, b, c = (corners[i] for i in tri)
        bm.faces.new((a, b, c) if (b.co - a.co).cross(c.co - a.co).z > 0.0 else (a, c, b))
    kit.add(bm, colour, paint=paint, recalc=False)


def round_points(x: float, y: float, r: float, n: int = 16, sq: float = 1.0) -> list:
    return [(x + r * math.cos(2 * math.pi * i / n), y + r * sq * math.sin(2 * math.pi * i / n)) for i in range(n)]


def star_points(x: float, y: float, r: float, points: int = 5, inner: float = 0.45, turn: float = 0.0) -> list:
    out = []
    for i in range(points * 2):
        a = math.pi / 2 + turn + math.pi * i / points
        rr = r if i % 2 == 0 else r * inner
        out.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    return out


# ---------------------------------------------------------------- the walls
def moulding(kit: Kit, profile: list, size: tuple, colour: tuple, paint: str = "wood", front: float = 0.0, walls: tuple = (0, 1, 2)) -> None:
    """A moulding along the left, back and right walls (`walls`: 0, 1, 2), mitred in the corners: `profile`
    [(out of the wall, up), ...] from its foot up; it stops `front` short of the open front."""
    hx, hz = size[0] / 2, size[1] / 2
    # A strip a wall, each on its own (its picture then lies in three straight pieces, not in a U).
    for i in walls:
        bm = bmesh.new()
        rows = []
        for out, up in profile:
            ends = ((-hx + out, up, hz - front), (-hx + out, up, -hz + out), (hx - out, up, -hz + out), (hx - out, up, hz - front))
            rows.append([bm.verts.new(at(*ends[i])), bm.verts.new(at(*ends[i + 1]))])
        for a, b in zip(rows, rows[1:]):
            bm.faces.new((a[0], a[1], b[1], b[0]))
        kit.add(bm, colour, paint=paint, recalc=False, grain=Vector((1.0, 0.0, 0.0)) if i == 1 else Vector((0.0, 1.0, 0.0)))


def wall_faces(kit: Kit, size: tuple, y0: float, y1: float, out: float, colour: tuple, paint: str, front: float = 0.0) -> None:
    """The three walls' faces from y0 to y1, `out` proud of the room's edge."""
    moulding(kit, [(out, y0), (out, y1)], size, colour, paint, front)


def skirting(kit: Kit, size: tuple, colour: tuple, high: float = 0.2, front: float = 0.02) -> None:
    moulding(kit, [(0.06, 0.0), (0.06, high * 0.72), (0.05, high * 0.8), (0.052, high * 0.88), (0.03, high), (0.0, high)],
             size, colour, "wood", front)


def rail(kit: Kit, size: tuple, up: float, colour: tuple, front: float = 0.02, out: float = 0.075, paint: str = "wood",
         walls: tuple = (0, 1, 2)) -> None:
    """A dado rail: a rounded cap over a small cove."""
    moulding(kit, [(0.0, up - 0.07), (out * 0.45, up - 0.06), (out * 0.55, up - 0.03), (out * 0.95, up - 0.02), (out, up),
                   (out * 0.85, up + 0.022), (0.0, up + 0.025)], size, colour, paint, front, walls)


def cornice(kit: Kit, size: tuple, top: float, colour: tuple, line: tuple | None = None, front: float = 0.02, deep: float = 0.15) -> None:
    """A crown moulding under the ceiling, `line` a gold bead along its foot."""
    moulding(kit, [(0.0, top - 0.24), (0.03, top - 0.235), (0.035, top - 0.19), (deep * 0.45, top - 0.16), (deep * 0.62, top - 0.09),
                   (deep * 0.92, top - 0.065), (deep, top - 0.05), (deep, top + 0.01), (0.0, top + 0.012)], size, colour, "wood", front)
    if line is not None:
        moulding(kit, [(0.0, top - 0.275), (0.03, top - 0.27), (0.034, top - 0.255), (0.03, top - 0.24), (0.0, top - 0.236)], size, line, "metal", front)


def panels(kit: Kit, size: tuple, y0: float, y1: float, out: float, count: tuple, colour: tuple, front: float = 0.0,
           skip: tuple = ()) -> None:
    """Raised frames on the wainscot: `count` (back, each side) panels between y0 and y1."""
    for wall, n, long_ in (("back", count[0], size[0]), ("left", count[1], size[1] - front), ("right", count[1], size[1] - front)):
        if wall in skip:
            continue
        each = long_ / n
        k = Kit(painted=True)
        for i in range(n):
            x = -long_ / 2 + each * (i + 0.5)
            hx, m = each / 2 - 0.09, 0.028
            for a, b in (((x - hx, y0), (x + hx, y0 + m)), ((x - hx, y1 - m), (x + hx, y1)),
                         ((x - hx, y0 + m), (x - hx + m, y1 - m)), ((x + hx - m, y0 + m), (x + hx, y1 - m))):
                plate(k, (a[0], b[0]), (a[1], b[1]), out, 0.014, colour, "wood")
        mid = 0.0 if wall == "back" else -front / 2
        pour(kit, k, on_wall(wall, mid, size))


def plate(kit: Kit, x: tuple, y: tuple, back: float, thick: float, colour: tuple, paint: str | None = None, chamfer: float = 0.006) -> None:
    """A thin raised plate on a wall: a front face and four slanted edges, no back (10 triangles)."""
    bm = bmesh.new()
    low = [bm.verts.new(at(a, b, back)) for a, b in ((x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1]))]
    c = min(chamfer, (x[1] - x[0]) / 3, (y[1] - y[0]) / 3)
    top = [bm.verts.new(at(a, b, back + thick)) for a, b in ((x[0] + c, y[0] + c), (x[1] - c, y[0] + c), (x[1] - c, y[1] - c), (x[0] + c, y[1] - c))]
    bm.faces.new(top)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((low[i], low[j], top[j], top[i]))
    long_ = Vector((1, 0, 0)) if x[1] - x[0] > y[1] - y[0] else Vector((0, 0, 1))
    kit.add(bm, colour, paint=paint, recalc=False, grain=long_)


def corner_posts(kit: Kit, size: tuple, top: float, colour: tuple, foot: tuple, paint: str = "wood") -> None:
    """A square post at the front end of each side wall: it finishes the wall where the room opens."""
    for side in (-1, 1):
        x, z = side * (size[0] / 2 + 0.06), size[1] / 2 - 0.05
        kit.box((x, top / 2, z), (0.24, top - 0.02, 0.2), colour, 0.02, segments=2, paint=paint)
        kit.box((x, 0.14, z), (0.28, 0.28, 0.24), foot, 0.02, segments=2, paint=paint)
        kit.box((x, top - 0.12, z), (0.29, 0.2, 0.25), foot, 0.03, segments=2, paint=paint)


# ---------------------------------------------------------------- windows
def window(kit: Kit, wall: str, along: float, size: tuple, w: float, y0: float, y1: float, frame: tuple, cloth: tuple,
           rod: tuple = BRASS, panes: tuple = (2, 2), view: str = "hills", seed: int = 1, tie: tuple | None = None,
           sill_out: float = 0.13) -> room_finish.Lamp:
    """A window with a bright view of the valley behind its panes, a deep white frame, a sill and curtains
    gathered to each side under a rod. Returns the daylight it throws on the floor."""
    k = Kit(painted=True)
    rng = random.Random(seed)
    h = y1 - y0
    with k.shining(0.8):
        steps = 6
        sky = (C("9fd2ee"), C("fdf3dc"))
        for i in range(steps):
            t = i / (steps - 1)
            c = tuple(b + (a - b) * t for a, b in zip(sky[0], sky[1]))
            y = y0 + h * (0.28 + 0.72 * i / steps)
            poly(k, [(-w / 2, y - (0.01 if i else h * 0.3)), (w / 2, y - (0.01 if i else h * 0.3)), (w / 2, y0 + h * (0.28 + 0.72 * (i + 1) / steps)),
                     (-w / 2, y0 + h * (0.28 + 0.72 * (i + 1) / steps))], 0.006 + i * 0.0002, c)
        for cx, cy, r in ((-0.22, 0.8, 0.1), (-0.1, 0.83, 0.12), (0.02, 0.79, 0.09), (0.27, 0.66, 0.07), (0.34, 0.68, 0.06)):
            poly(k, round_points(cx * w, y0 + cy * h, r * w, 10, 0.55), 0.0085, C("ffffff"))
        for layer, (base, swell, c) in enumerate(((0.44, 0.07, C("a9cfc4")), (0.33, 0.06, C("86bd7c")), (0.18, 0.05, C("5f9f4c")))):
            phase = rng.uniform(0, 6.28)
            line = [(w / 2 - w * i / 12, y0 + h * (base + swell * math.sin(phase + i * 0.55 + layer))) for i in range(13)]
            poly(k, [(-w / 2, y0), (w / 2, y0)] + line, 0.010 + layer * 0.0015, c)
            if layer == 1:
                for i in range(5):
                    tx = rng.uniform(-0.42, 0.42) * w
                    ty = y0 + h * rng.uniform(0.25, 0.36)
                    poly(k, round_points(tx, ty, 0.06 * w * rng.uniform(0.7, 1.2), 9, 1.25), 0.0122, C("4f8c46") if i % 2 else C("639f4f"))
    # The frame: a reveal, a casing, bars between the panes, a head and a sill.
    b = 0.075
    for sx in (-1, 1):
        k.box((sx * (w / 2 + b / 2), (y0 + y1) / 2, 0.035), (b, h + 0.02, 0.07), frame, 0.012, segments=1, paint="wood")
    k.box((0.0, y1 + b / 2, 0.036), (w + 2 * b, b, 0.072), frame, 0.012, segments=1, paint="wood")
    k.box((0.0, y1 + b + 0.02, 0.045), (w + 2 * b + 0.06, 0.05, 0.09), frame, 0.015, segments=1, paint="wood")
    for i in range(1, panes[0]):
        k.box((-w / 2 + w * i / panes[0], (y0 + y1) / 2, 0.024), (0.034, h, 0.03), frame, 0.008, segments=1, paint="wood")
    for i in range(1, panes[1]):
        k.box((0.0, y0 + h * i / panes[1], 0.024), (w, 0.034, 0.028), frame, 0.008, segments=1, paint="wood")
    k.box((0.0, y0 - 0.02, sill_out / 2), (w + 2 * b + 0.1, 0.045, sill_out), frame, 0.014, segments=1, paint="wood")
    k.box((0.0, y0 - 0.075, 0.02), (w + 2 * b, 0.07, 0.035), frame, 0.01, segments=1, paint="wood")
    if cloth is not None:
        ry = y1 + b + 0.1
        k.cyl((0.0, ry, 0.1), 0.017, w + 0.72, rod, seg=10, paint="metal", m=Matrix.Rotation(math.pi / 2, 4, "Y"))
        for sx in (-1, 1):
            k.ball((sx * (w / 2 + 0.37), ry, 0.1), 0.034, rod, seg=10, paint="metal")
            curtain(k, sx, w / 2 + 0.32, w / 2 - 0.06, ry - 0.01, y0 - 0.14, cloth, tie or rod)
    pour(kit, k, on_wall(wall, along, size))
    # Daylight: from the panes' middle, in and down.
    inward = on_wall(wall, along, size).to_3x3() @ at(0.18, -0.95, 1.0)
    way = (inward.x, inward.z, -inward.y)
    return room_finish.Lamp(spot_on(wall, along, size, 0.0, (y0 + y1) / 2, 0.16), (1.0, 0.9, 0.7), 6.0,
                            window=(way, 0.42, 0.42, panes[0], panes[1]))


def curtain(k: Kit, side: int, outer: float, inner: float, top: float, low: float, cloth: tuple, tie: tuple) -> None:
    """A curtain hanging from the rod, gathered at its outer side by a tie a third up, in soft folds."""
    bm = bmesh.new()
    rows, cols = 12, 18
    waist = low + (top - low) * 0.34
    grid = []
    for j in range(rows + 1):
        y = top - (top - low) * j / rows
        t = (top - y) / (top - low)
        # Wide at the rod, narrow at the tie, a little fuller again below it.
        near = math.exp(-((y - waist) / 0.17) ** 2)
        wide = (outer - inner) * (1.0 - 0.62 * near - 0.16 * t)
        grid.append([bm.verts.new(at(side * (outer - wide * i / cols), y,
                                     0.088 + (0.024 - 0.012 * near) * math.sin(i / cols * math.pi * 6 + 0.4 * math.sin(3 * t)) + 0.01 * t))
                     for i in range(cols + 1)])
    for a, b in zip(grid, grid[1:]):
        for i in range(cols):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]) if side < 0 else (a[i], a[i + 1], b[i + 1], b[i]))
    k.add(bm, cloth, paint="fabric", recalc=False)
    x = side * (outer - (outer - inner) * 0.18)
    k.box((x, waist, 0.085), ((outer - inner) * 0.42, 0.035, 0.07), tie, 0.014, segments=1, paint="fabric")


# ---------------------------------------------------------------- lamps
def sconce(kit: Kit, wall: str, along: float, size: tuple, up: float, power: float = 0.42, metal: tuple = BRASS,
           shade: tuple = SHADE_LIT, colour: tuple = (1.0, 0.7, 0.38)) -> room_finish.Lamp:
    """A wall lamp: a round plate, a curled arm and a lit cloth shade."""
    k = Kit(painted=True)
    k.disc((0.0, up, 0.012), 0.06, 0.022, metal, seg=20, paint="metal")
    k.tube([at(0.0, up, 0.02), at(0.0, up - 0.05, 0.08), at(0.0, up - 0.03, 0.14), at(0.0, up + 0.05, 0.15)], 0.011, metal, sides=6, paint="metal")
    k.lathe([(0.0, 0.0), (0.03, 0.0), (0.034, 0.012), (0.0, 0.016)], metal, seg=14, paint="metal", m=Matrix.Translation(at(0.0, up + 0.045, 0.15)))
    with k.shining(0.85):
        k.lathe([(0.1, 0.0), (0.098, 0.02), (0.066, 0.17), (0.06, 0.18), (0.0, 0.18)], shade, seg=18, paint="fabric",
                m=Matrix.Translation(at(0.0, up + 0.07, 0.15)))
    k.lathe([(0.1, 0.0), (0.104, 0.008), (0.1, 0.016)], metal, seg=18, paint="metal", m=Matrix.Translation(at(0.0, up + 0.07, 0.15)))
    pour(kit, k, on_wall(wall, along, size))
    return room_finish.Lamp(spot_on(wall, along, size, 0.0, up + 0.3, 0.2), colour, power)


def pendant(kit: Kit, x: float, z: float, low: float, top: float, r: float, shade: tuple, metal: tuple = BRASS, power: float = 1.2,
            colour: tuple = (1.0, 0.76, 0.45)) -> room_finish.Lamp:
    """A hanging lamp: a cord, a brass cap and a wide enamel shade, lit inside."""
    m = Matrix.Translation(at(x, low, z))
    k = Kit(painted=True)
    k.cyl((x, (low + r * 0.75 + top) / 2, z), 0.01, top - low - r * 0.75, IRON, seg=6)
    k.lathe([(r * 0.12, r * 0.62), (r * 0.16, r * 0.7), (r * 0.1, r * 0.84), (0.0, r * 0.88)], metal, seg=16, paint="metal", m=m)
    k.lathe([(r, 0.0), (r * 1.02, r * 0.05), (r * 0.9, r * 0.24), (r * 0.5, r * 0.5), (r * 0.12, r * 0.64)], shade, seg=28, m=m)
    k.lathe([(r * 1.02, r * 0.05), (r * 1.05, r * 0.02), (r, 0.0), (r * 0.96, 0.0)], metal, seg=28, paint="metal", m=m)
    with k.shining(0.9):
        k.lathe([(r * 0.12, r * 0.6), (r * 0.48, r * 0.46), (r * 0.87, r * 0.2), (r * 0.97, 0.004)], SHADE_LIT, seg=28, m=m)
        k.ball((x, low + r * 0.22, z), r * 0.2, C("fff3d2"), seg=12)
    pour(kit, k, Matrix.Identity(4))
    return room_finish.Lamp((x, low - 0.03, z), colour, power)


# ---------------------------------------------------------------- things on walls and shelves
def frame(k: Kit, x: float, up: float, w: float, h: float, wood: tuple, mount: tuple | None = None, bar: float = 0.05,
          deep: float = 0.035, paint: str = "wood") -> None:
    """A picture's frame round (x, up), the picture's own face at 0.012 out: put flat shapes over it."""
    for sx in (-1, 1):
        k.box((x + sx * (w / 2 + bar / 2), up, deep / 2), (bar, h + 2 * bar, deep), wood, 0.01, segments=1, paint=paint)
        k.box((x, up + sx * (h / 2 + bar / 2), deep / 2), (w + 0.004, bar, deep - 0.004), wood, 0.01, segments=1, paint=paint)
    if mount is not None:
        poly(k, [(x - w / 2, up - h / 2), (x + w / 2, up - h / 2), (x + w / 2, up + h / 2), (x - w / 2, up + h / 2)], 0.012, mount)


def books(k: Kit, x0: float, x1: float, up: float, back: float, tall: float, rng: random.Random, colours: tuple = BOOKS, deep: float = 0.15) -> None:
    """A row of books standing from x0 to x1 on `up`, some leaning, a gold band on some spines."""
    x = x0
    while x < x1 - 0.03:
        w = min(rng.uniform(0.026, 0.05), x1 - x)
        h = tall * rng.uniform(0.76, 1.0)
        c = C(rng.choice(colours))
        plate_box(k, (x + 0.001, x + w - 0.001), (up, up + h), (back, back + deep * rng.uniform(0.85, 1.0)), c)
        if rng.random() < 0.45:
            poly(k, [(x + 0.003, up + h * 0.74), (x + w - 0.003, up + h * 0.74), (x + w - 0.003, up + h * 0.82), (x + 0.003, up + h * 0.82)],
                 back + deep + 0.002, C("e8c777"), "plain")
        x += w


def plate_box(k: Kit, x: tuple, y: tuple, z: tuple, colour: tuple, paint: str | None = None) -> None:
    """A plain box without its back and foot (8 triangles): books, tins, packs on a shelf."""
    bm = bmesh.new()
    v = {(i, j, n): bm.verts.new(at(x[i], y[j], z[n])) for i in (0, 1) for j in (0, 1) for n in (0, 1)}
    for f in (((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((0, 1, 1), (1, 1, 1), (1, 1, 0), (0, 1, 0)),
              ((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 1), (1, 0, 0), (1, 1, 0), (1, 1, 1))):
        bm.faces.new([v[i] for i in f])
    k.add(bm, colour, paint=paint, recalc=False, grain=Vector((0, 0, 1)))


def shelf(k: Kit, x: float, up: float, w: float, deep: float, wood: tuple, brackets: tuple | None = None, thick: float = 0.035) -> None:
    """A wall shelf, its top at `up`, on two curved brackets."""
    k.box((x, up - thick / 2, deep / 2), (w, thick, deep), wood, 0.01, segments=1, paint="wood")
    for sx in (-1, 1):
        bx = x + sx * (w / 2 - 0.12)
        out = [(0.0, 0.0), (deep * 0.8, 0.0), (deep * 0.72, -0.03), (deep * 0.3, -0.06), (0.03, -0.16), (0.0, -0.17)]
        bm = bmesh.new()
        a = [bm.verts.new(at(bx - 0.014, up - thick + u, o)) for o, u in out]
        b = [bm.verts.new(at(bx + 0.014, up - thick + u, o)) for o, u in out]
        bm.faces.new(a)
        bm.faces.new(list(reversed(b)))
        for i in range(len(out) - 1):
            bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
        k.add(bm, brackets or wood, paint="wood", grain=Vector((0, 0, 1)))


def bunting(k: Kit, x0: float, x1: float, up: float, sag: float, out: float, colours: list, size: float = 0.15) -> None:
    """A string of small flags between two pins."""
    n = max(4, int((x1 - x0) / (size * 1.15)))
    def line(t: float) -> tuple:
        return (x0 + (x1 - x0) * t, up - sag * 4 * t * (1 - t))
    k.tube([at(*line(i / 14), out) for i in range(15)], 0.006, C("e9dfc8"), sides=4)
    for i in range(n):
        t = (i + 0.5) / n
        x, y = line(t)
        poly(k, [(x - size * 0.42, y), (x, y - size), (x + size * 0.42, y)], out + 0.004 + 0.002 * (i % 2), colours[i % len(colours)], "fabric")


LANDSCAPES = {"sunset": (("e98a5a", "f0a868", "f7cd8a", "fbe0ae"), "8a5a86", "5b3a66", "3c5a4a"),
              "lake": (("5b78b8", "7fa3cf", "a9c8dc", "d3e3e2"), "5c6f9c", "3f5f7c", "4f8c5a")}


def landscape(k: Kit, x: float, up: float, w: float, h: float, name: str) -> None:
    """A painted view of the hills for a frame round (x, up): a sky in bands, a low sun, three ridges."""
    sky, *ridges = LANDSCAPES[name]
    for i, c in enumerate(sky):
        low, high = up + h * (0.5 - 0.26 * (i + 1)), up + h * (0.5 - 0.26 * i)
        poly(k, [(x - w / 2, max(low, up - h / 2)), (x + w / 2, max(low, up - h / 2)), (x + w / 2, high), (x - w / 2, high)], 0.0125, C(c))
    poly(k, round_points(x + 0.18 * w, up + 0.12 * h, 0.13 * h, 16), 0.013, C("fff0c4"))
    lines = (((-0.5, 0.05), (-0.25, 0.28), (-0.05, 0.02), (0.2, 0.2), (0.5, -0.05)),
             ((-0.5, -0.12), (-0.3, -0.02), (0.0, -0.2), (0.3, 0.04), (0.5, -0.14)),
             ((-0.5, -0.3), (-0.1, -0.24), (0.2, -0.32), (0.5, -0.24)))
    for j, (line, c) in enumerate(zip(lines, ridges)):
        poly(k, [(x - w / 2, up - h / 2), (x + w / 2, up - h / 2)] + [(x + a * w, up + b * h) for a, b in reversed(line)], 0.0137 + j * 0.0012, C(c))


def clock(k: Kit, x: float, up: float, r: float, rim: tuple, face: tuple = PAPER, paint: str = "wood") -> None:
    """A round wall clock at ten past ten."""
    k.disc((x, up, 0.02), r, 0.04, rim, seg=28, paint=paint)
    poly(k, round_points(x, up, r * 0.84, 28), 0.0415, face, "plain")
    for i in range(12):
        a = math.pi * i / 6
        poly(k, round_points(x + r * 0.7 * math.sin(a), up + r * 0.7 * math.cos(a), r * (0.05 if i % 3 else 0.085), 6), 0.043, IRON, "plain")
    for a, long_, wide in ((-1.05, 0.42, 0.05), (1.05, 0.62, 0.035)):
        d, s = (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))
        poly(k, [(x - s[0] * r * wide, up - s[1] * r * wide), (x + s[0] * r * wide, up + s[1] * r * wide),
                 (x + d[0] * r * long_, up + d[1] * r * long_)], 0.045, IRON, "plain")
    k.disc((x, up, 0.047), r * 0.08, 0.01, rim, seg=10)


def potted(kit: Kit, x: float, up: float, z: float, r: float, pot: tuple, leaves: int = 7, seed: int = 1, tall: float = 1.0) -> None:
    """A small plant in a pot for a shelf or a table (leaves of two triangles a side)."""
    rng = random.Random(seed)
    kit.lathe([(0.0, 0.0), (r * 0.7, 0.0), (r * 0.95, r * 1.2), (r * 1.1, r * 1.25), (r * 1.08, r * 1.5), (r * 0.85, r * 1.5), (r * 0.8, r * 1.35), (0.0, r * 1.35)],
              pot, seg=14, m=Matrix.Translation(at(x, up, z)))
    for i in range(leaves):
        a = 2 * math.pi * i / leaves + rng.uniform(-0.3, 0.3)
        long_ = r * rng.uniform(1.7, 2.6) * tall
        lean = rng.uniform(0.35, 0.95)
        d = Vector((math.cos(a), math.sin(a), 0.0))
        side = Vector((-d.y, d.x, 0.0)) * r * 0.42
        foot = at(x, up + r * 1.35, z)
        mid = foot + d * long_ * lean * 0.45 + Vector((0, 0, long_ * 0.62))
        tip = foot + d * long_ * lean + Vector((0, 0, long_ * (0.85 - 0.3 * lean)))
        bm = bmesh.new()
        f, l, m, q, t = (bm.verts.new(p) for p in (foot, mid + side, mid - Vector((0, 0, r * 0.12)), mid - side, tip))
        for tri in ((f, l, m), (f, m, q), (l, t, m), (m, t, q)):
            bm.faces.new(tri)
        both = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])
        bmesh.ops.reverse_faces(bm, faces=[g for g in both["geom"] if isinstance(g, bmesh.types.BMFace)])
        for g in both["geom"]:
            if isinstance(g, bmesh.types.BMVert):
                g.co.z -= 0.0015
        kit.add(bm, LEAVES[i % 3], paint="plain", recalc=False)


def tall_plant(kit: Kit, x: float, z: float, reach: tuple, pot: tuple, seed: int = 1, leaf=None) -> None:
    """The rooms' floor plant: a pot with a rolled rim and arching leaves over an oval `reach`."""
    from room_kit import leaf as long_leaf
    kit.lathe([(0.0, 0.0), (0.16, 0.0), (0.19, 0.03), (0.22, 0.33), (0.255, 0.35), (0.265, 0.4), (0.25, 0.43), (0.225, 0.42),
               (0.215, 0.39), (0.0, 0.39)], pot, seg=28, m=Matrix.Translation(at(x, 0.0, z)))
    rng = random.Random(seed)
    for i in range(13):
        a = 2 * math.pi * i / 13 + rng.uniform(-0.15, 0.15)
        inner = i % 3 == 1
        edge = 1.0 / math.sqrt((math.cos(a) / reach[0]) ** 2 + (math.sin(a) / reach[1]) ** 2) - 0.05
        long_leaf(kit, (x + 0.04 * math.cos(a), 0.4, z + 0.04 * math.sin(a)), a, edge * (0.55 if inner else 0.98),
                  0.75 if inner else 0.55, 0.15 if inner else 0.38, 0.07 if inner else 0.085, LEAVES[(i + (1 if inner else 0)) % 3])


def round_rug(kit: Kit, x: float, z: float, r: float, stretch: float, field: tuple, border: tuple, marks: tuple, thread: tuple,
              petals: int = 16, middle: str = "star") -> None:
    """A woven rug: a border with diamonds, a pale line each side of it, a field with a ring of petals
    and a star in the middle, and a fringe. Under 3 cm high (walked over)."""
    def oval(rr: float, up: float, colour: tuple, n: int = 56, hole: float = 0.0) -> None:
        """A flat oval, or a ring round `hole` (what lies over its middle covers the hole's edge)."""

        def rim(q: float) -> list:
            return [bm.verts.new(at(x + q * stretch * math.cos(2 * math.pi * i / n), up, z + q * math.sin(2 * math.pi * i / n))) for i in range(n)]
        bm = bmesh.new()
        out = rim(rr)
        within = rim(hole) if hole > 0.0 else [bm.verts.new(at(x, up, z))] * n
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((within[i], within[j], out[j], out[i]) if hole > 0.0 else (within[0], out[j], out[i]))
        kit.add(bm, colour, paint="fabric", recalc=False)

    def place(rr: float, a: float) -> tuple:
        return (x + rr * stretch * math.cos(a), z + rr * math.sin(a))

    kit.lathe([(r, 0.011), (r - 0.012, 0.024), (r - 0.05, 0.024)], border, seg=56, paint="fabric", stretch=stretch, m=Matrix.Translation(at(x, 0.0, z)))
    for rr, hole, up, c in ((r - 0.045, 0.94, 0.0245, border), (r * 0.955, 0.92, 0.0246, thread), (r * 0.935, 0.76, 0.0252, border),
                            (r * 0.775, 0.73, 0.0258, thread), (r * 0.75, 0.3, 0.0264, field)):
        oval(rr, up, c, hole=r * hole)
    n = petals * 2
    for i in range(n):
        a = 2 * math.pi * i / n
        mid, half = r * 0.855, 0.42 * math.pi / n * 1.5
        floor_poly(kit, [place(mid - r * 0.05, a), place(mid, a + half), place(mid + r * 0.05, a), place(mid, a - half)], 0.0262, marks[i % len(marks)])
    for i in range(petals):
        a = 2 * math.pi * i / petals
        w = 0.72 * math.pi / petals
        leaf_ = [place(r * 0.38, a), place(r * 0.5, a + w * 0.7), place(r * 0.6, a + w), place(r * 0.68, a + w * 0.5), place(r * 0.715, a),
                 place(r * 0.68, a - w * 0.5), place(r * 0.6, a - w), place(r * 0.5, a - w * 0.7)]
        floor_poly(kit, leaf_, 0.027, marks[(i + 1) % len(marks)])
        floor_poly(kit, [place(r * 0.47, a), place(r * 0.59, a + w * 0.45), place(r * 0.66, a), place(r * 0.59, a - w * 0.45)], 0.0276, thread)
    oval(r * 0.36, 0.0272, border, 40, r * 0.32)
    oval(r * 0.335, 0.0278, thread, 40, r * 0.29)
    oval(r * 0.31, 0.0284, field, 40)
    if middle == "star":
        floor_poly(kit, [(x + (p[0]) * stretch, z - p[1]) for p in star_points(0.0, 0.0, r * 0.27, 8, 0.5)], 0.029, marks[0])
        floor_poly(kit, [(x + (p[0]) * stretch, z - p[1]) for p in star_points(0.0, 0.0, r * 0.14, 8, 0.5, 0.39)], 0.0296, thread)


def mat(kit: Kit, x: float, z: float, w: float, d: float, colour: tuple, line: tuple) -> None:
    """The doormat: a thick woven mat with a border line and a fringe at its short ends."""
    kit.box((x, 0.018, z), (w, 0.028, d), colour, 0.01, segments=2, paint="fabric")
    for a, b in ((w / 2 - 0.05, d / 2 - 0.05),):
        for sx in (-1, 1):
            floor_poly(kit, [(x + sx * a - 0.012, z - b), (x + sx * a + 0.012, z - b), (x + sx * a + 0.012, z + b), (x + sx * a - 0.012, z + b)], 0.0328, line)
            floor_poly(kit, [(x - a, z + sx * b - 0.012), (x + a, z + sx * b - 0.012), (x + a, z + sx * b + 0.012), (x - a, z + sx * b + 0.012)], 0.033, line)
    n = int(d / 0.035)
    for sx in (-1, 1):
        for i in range(n):
            zz = z - d / 2 + d * (i + 0.5) / n
            floor_poly(kit, [(x + sx * w / 2, zz - 0.011), (x + sx * (w / 2 + 0.045), zz - 0.006), (x + sx * (w / 2 + 0.045), zz + 0.006), (x + sx * w / 2, zz + 0.011)],
                       0.0145, line)


def planks(kit: Kit, size: tuple, colours: tuple, seed: int, wide: float = 0.5, top: float = 0.01) -> None:
    """A floor of boards, their tops at `top`, each its own shade, a dark groove between them: a face and its
    two long cut edges each (6 triangles), over a slab."""
    hx, hz = size[0] / 2, size[1] / 2
    rng = random.Random(seed)
    kit.box((0, top - 0.152, 0), (size[0], 0.28, size[1]), tuple(c * 0.55 for c in colours[0]), 0.0, segments=1, paint="floor")
    x = -hx
    while x < hx - 1e-6:
        s = -hz
        while s < hz - 1e-6:
            ln = min(rng.uniform(1.2, 2.6), hz - s)
            if hz - (s + ln) < 0.4:
                ln = hz - s
            base = rng.choice(colours)
            tone = rng.uniform(0.92, 1.06)
            c = tuple(min(1.0, v * tone) for v in base)
            bm = bmesh.new()
            x0, x1, z0, z1, g, b = x + 0.004, x + wide - 0.004, s + 0.004, s + ln - 0.004, 0.006, top
            low = [bm.verts.new(at(*p)) for p in ((x0, top - 0.012, z1), (x1, top - 0.012, z1), (x1, top - 0.012, z0), (x0, top - 0.012, z0))]
            face = [bm.verts.new(at(*p)) for p in ((x0 + g, b, z1 - g), (x1 - g, b, z1 - g), (x1 - g, b, z0 + g), (x0 + g, b, z0 + g))]
            bm.faces.new(face)
            for i in range(4):
                bm.faces.new((low[i], low[(i + 1) % 4], face[(i + 1) % 4], face[i]))
            kit.add(bm, c, grain=Vector((0.0, 1.0, 0.0)), recalc=False, paint="floor")
            s += ln
        x += wide
