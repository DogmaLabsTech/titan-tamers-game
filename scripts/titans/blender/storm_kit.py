"""Parts and paint for the storm family: lightning bolts, crackling arcs, wind
swirls, a twisting funnel band, cogs and curly locks. (Lightning veins painted all over a skin read as
marble or a map. A few big jagged strokes with a glow round them do not: Stormzilla.)

A storm builder imports both this file and titan_kit.py,
`import titan_kit as k` and `import storm_kit as st`. Front faces -Y, +X is the titan's own left.

What each part is for, and what makes it read as itself and not as balls and sticks:
- bolt(): a cartoon lightning bolt, the zigzag of the cards (Zaplet's trail, Voltjaw's mouth): a
  flat solid ribbon with sharp corners, wide at its root and coming to a point, in two nested layers
  (a deep yellow outside, a pale hot core narrower but thicker across, so it shows on both faces and
  no faces lie on each other). A round tube along a zigzag reads as a bent stick; a flat one with
  width reads as a bolt.
- arc(): a crackle of electricity: a thin glowing jagged tube, many short kinks, pointed at both ends.
- swirl(): a wind curl (Galeforce's): a flat ribbon wound into a spiral, light blue, with a yellow stripe
  down its middle the same nesting way as the bolt.
- helix_band(): a streak wound round a funnel (Galeforce's tornado bands).
- wind_blade(): a thick blade of wind peeling off a funnel to a point (Galeforce's layered wisps).
- cog(): a small toothed wheel (the gears caught up in Galeforce's wind).
- shell_plate(): a glossy armour plate hugging the skin (for plates that are part of the skin, as smooth
  fields, see build_voltjaw.py): a thick curved slab with a
  rounded outline and softened edges, its underside sunk into the skin, riding one bone rigidly. Paint
  on the skin reads as a striped dog; plates standing off it read as armour. on_plate() bends a flat
  part (a bolt) onto a plate's curved top.
- locks(): curly fur locks round a ring, grown in the sculpt (a ruff, a tail plume): plain spikes read as thorns and round blobs melt away in the smoothing.
"""

import math
import random

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import titan_kit as k

## Bolt and swirl materials a storm builder adds to its palette (name: colour, roughness, metallic, emission).
BOLT_PALETTE = {
    "M_Bolt": ((1.0, 0.62, 0.02), 0.4, 0.0, 1.2),
    "M_BoltCore": ((1.0, 0.95, 0.55), 0.3, 0.0, 2.0),
    "M_Arc": ((0.2, 0.7, 1.0), 0.3, 0.0, 1.0),  # stronger glow washes it out to white
}


def zigzag(start, direction, side, length: float, kinks: int = 3, swing: float = 0.35, seed: int = 0) -> list:
    """The centre line of a cartoon bolt: from `start` along `direction`, stepping out to one side
    and back `kinks` times (`swing` of the step length out), each step a little different (seeded)."""
    rnd = random.Random(seed)
    d = Vector(direction).normalized()
    s = (Vector(side) - d * Vector(side).dot(d)).normalized()
    pts = [Vector(start)]
    step = length / (kinks + 1)
    for i in range(kinks):
        along = step * (i + 1) * (1.0 + 0.12 * (rnd.random() - 0.5))
        out = (1 if i % 2 == 0 else -1) * swing * step * (0.8 + 0.4 * rnd.random())
        pts.append(Vector(start) + d * along + s * out)
    pts.append(Vector(start) + d * length)
    return pts


def _ribbon(points: list, widths: list, normal, thickness: float, pointed: bool = True) -> bmesh.types.BMesh:
    """A flat solid ribbon along points (a polyline in roughly one plane facing `normal`): each point
    gets a cross-section `widths[i]` wide in the plane and `thickness` across it; mitred at the
    corners so the zigzag keeps sharp elbows; the last point is a tip when `pointed`."""
    n = Vector(normal).normalized()
    bm = bmesh.new()
    rings = []
    count = len(points)
    for i, p in enumerate(points):
        p = Vector(p)
        a = Vector(points[max(0, i - 1)])
        b = Vector(points[min(count - 1, i + 1)])
        d_in = (p - a).normalized() if i > 0 else (b - p).normalized()
        d_out = (b - p).normalized() if i < count - 1 else d_in
        tangent = (d_in + d_out).normalized() if (d_in + d_out).length > 1e-4 else d_out
        across = n.cross(tangent).normalized()
        # the mitre: wider at a sharp corner so both edges keep their width
        mitre = 1.0 / max(0.35, abs(across.dot(n.cross(d_out).normalized())))
        w = widths[i] * 0.5 * min(mitre, 2.2)
        t = thickness * 0.5 * (0.35 if (pointed and i == count - 1) else 1.0)
        if pointed and i == count - 1:
            w = max(w, 0.0005)
        rings.append([bm.verts.new(p + across * w + n * t), bm.verts.new(p - across * w + n * t),
                      bm.verts.new(p - across * w - n * t), bm.verts.new(p + across * w - n * t)])
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return bm


def bolt(start, direction, side, length: float, width: float, mats: dict, name: str, label: str, group: str = "",
         kinks: int = 3, swing: float = 0.45, thickness: float | None = None, seed: int = 0,
         normal=None) -> list:
    """A cartoon lightning bolt (two nested layers, see the top of this file) from `start` along
    `direction`, zigzagging towards `side` and back, `width` wide at its root and pointed at its tip.
    `normal` is the way its flat face looks (default: across direction and side). Needs BOLT_PALETTE."""
    pts = zigzag(start, direction, side, length, kinks, swing, seed)
    d = Vector(direction).normalized()
    nrm = Vector(normal) if normal is not None else d.cross(Vector(side)).normalized()
    th = thickness if thickness is not None else width * 0.32
    count = len(pts)
    widths = [width * (1.0 - 0.85 * (i / (count - 1)) ** 1.1) for i in range(count)]
    outer = _ribbon(pts, widths, nrm, th)
    core_pts = [pts[0].lerp(pts[1], 0.15)] + pts[1:-1] + [pts[-2].lerp(pts[-1], 0.6)]  # both ends inside the outer layer
    core = _ribbon(core_pts, [widths[0] * 0.4] + [w * 0.45 for w in widths[1:]], nrm, th * 1.45)
    return [k.part(f"{name}_0", outer, mats["M_Bolt"], label=label, group=group),
            k.part(f"{name}_1", core, mats["M_BoltCore"], label=label, group=group)]


def arc_points(a, b, kinks: int = 7, jitter: float = 0.18, bulge=None, seed: int = 0) -> list:
    """A jagged path from a to b: `kinks` sharp turns, each pushed off the line by up to `jitter` of
    the length, the whole arc bowed out along `bulge` (a vector, metres at the middle)."""
    rnd = random.Random(seed)
    a, b = Vector(a), Vector(b)
    d = b - a
    ref = Vector((0, 0, 1)) if abs(d.normalized().z) < 0.9 else Vector((1, 0, 0))
    u = d.cross(ref).normalized()
    v = d.cross(u).normalized()
    pts = [a]
    for i in range(1, kinks + 1):
        t = i / (kinks + 1)
        off = (u * (rnd.random() * 2 - 1) + v * (rnd.random() * 2 - 1)) * jitter * d.length
        bow = Vector(bulge) * math.sin(math.pi * t) if bulge is not None else Vector()
        pts.append(a + d * t + off + bow)
    pts.append(b)
    return pts


def arc(points: list, radius: float, mat, name: str, label: str, group: str = "", sides: int = 6) -> object:
    """A crackle of electricity along a jagged path: a glowing tube, thickest in the middle, pointed
    at both ends (a blunt end reads as a stick)."""
    count = len(points)
    radii = [radius * max(0.15, max(0.0, math.sin(math.pi * i / (count - 1))) ** 0.5) for i in range(count)]
    return k.part(name, k.tube(points, radii, sides), mat, smooth=False, label=label, group=group)


def spiral_points(centre, axis, start, r0: float, r1: float, turns: float, steps: int = 28, rise: float = 0.0) -> list:
    """Points of a flat spiral round `centre` in the plane facing `axis`, from radius r0 at the
    direction `start` winding inwards (or outwards) to r1 over `turns`, rising `rise` along axis."""
    ax = Vector(axis).normalized()
    s = (Vector(start) - ax * Vector(start).dot(ax)).normalized()
    t2 = ax.cross(s)
    pts = []
    for i in range(steps + 1):
        f = i / steps
        a = 2 * math.pi * turns * f
        r = r0 + (r1 - r0) * f
        pts.append(Vector(centre) + (s * math.cos(a) + t2 * math.sin(a)) * r + ax * (rise * f))
    return pts


def swirl(centre, axis, start, r0: float, r1: float, turns: float, width: float, thickness: float, mats: dict,
          name: str, label: str, group: str = "", tail=None, outer: str = "M_Swirl", stripe: str = "M_SwirlStripe",
          steps: int = 28) -> list:
    """A wind curl: a flat ribbon `width` wide wound from radius r0 to r1 over `turns` (inwards when
    r1 < r0, ending in a soft round eye), with a stripe down its middle (narrower, thicker across, so
    it shows on both faces and never lies on them). `tail` = a point the ribbon starts from, sweeping
    into the spiral (the wind streaming off the body)."""
    r1 = max(r1, width * 0.75)  # a tighter eye folds the ribbon onto itself (z-fighting)
    pts = spiral_points(centre, axis, start, r0, r1, turns, steps)
    if tail is not None:
        lead = [Vector(tail).lerp(pts[0], f) for f in (0.0, 0.35, 0.7)]
        pts = lead + pts
    count = len(pts)
    widths = [width * (0.35 + 0.65 * math.sin(math.pi * min(1.0, i / (count - 1) * 1.25)) ** 0.4) for i in range(count)]
    widths[-1] = width * 0.5
    body = _ribbon(pts, widths, axis, thickness, pointed=False)
    core = _ribbon(pts[1:-4], [w * 0.38 for w in widths[1:-4]], axis, thickness * 1.6, pointed=False)  # ends before the eye
    return [k.part(f"{name}_0", body, mats[outer], smooth=True, label=label, group=group),
            k.part(f"{name}_1", core, mats[stripe], smooth=True, label=label, group=group)]


def helix_band(axis_fn, radius_fn, turns: float, width: float, thickness: float, start: float = 0.0,
               steps: int = 48, phase: float = 0.0) -> bmesh.types.BMesh:
    """A streak wound round a funnel: axis_fn(t) is the funnel's centre at t in 0..1 (top to bottom),
    radius_fn(t) its radius there; the band winds `turns` round it from angle `phase`, standing
    across the funnel's side (`width` up and down it, `thickness` out from it), tapering at both
    ends. Returns the bmesh (one material: a streak)."""
    pts, widths, normals = [], [], []
    for i in range(steps + 1):
        t = start + (1.0 - start) * i / steps
        a = phase + 2 * math.pi * turns * i / steps
        c = Vector(axis_fn(t))
        r = radius_fn(t)
        out = Vector((math.cos(a), math.sin(a), 0.0))
        pts.append(c + out * r)
        normals.append(out)
        widths.append(width * max(0.08, math.sin(math.pi * i / steps)) ** 0.6)
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        up = Vector((0, 0, 1))
        n = normals[i]
        w, th = widths[i] * 0.5, thickness * 0.5 * max(0.3, widths[i] / width)
        rings.append([bm.verts.new(p + up * w + n * th), bm.verts.new(p - up * w + n * th),
                      bm.verts.new(p - up * w - n * th), bm.verts.new(p + up * w - n * th)])
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return bm


def wind_blade(axis_fn, radius_fn, z0: float, angle: float, sweep: float, drop: float, width: float,
               thickness: float, flare: float, lift: float = 0.0, steps: int = 10) -> bmesh.types.BMesh:
    """A flaring blade of wind: it grows out of a funnel's side at height z0 and angle `angle`
    (radians, out = (cos a, sin a)) and sweeps `sweep` radians round it, dropping `drop`, while it
    peels away from the side (`flare` out at the tip) and curls up `lift`; widest near its root
    (sunk into the funnel, so it never floats) and pointed at its tip. axis_fn(z) and radius_fn(z)
    are the funnel's centre and radius at height z. Layered round a funnel, these are the card's
    feather-like wisps of wind (a painted streak cannot stick out of the outline)."""
    bm = bmesh.new()
    rings = []
    for i in range(steps + 1):
        u = i / steps
        a = angle + sweep * u
        z = z0 - drop * u + lift * u * u
        out = Vector((math.cos(a), math.sin(a), 0.0))
        p = Vector(axis_fn(z)) + out * (radius_fn(z) * (0.9 + 0.1 * min(1.0, u * 4)) + flare * u ** 1.3)
        w = width * 0.5 * (0.0015 / width + (1.0 - u) ** 0.6 * (0.6 + 0.4 * math.sin(math.pi * min(1.0, u * 2.0))))
        t = thickness * 0.5 * max(0.3, 1.0 - u)
        up = Vector((0.0, 0.0, 1.0))
        rings.append([bm.verts.new(p + up * w + out * t), bm.verts.new(p - up * w + out * t),
                      bm.verts.new(p - up * w - out * t), bm.verts.new(p + up * w - out * t)])
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(4):
            bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
    bm.faces.new(rings[0][::-1])
    bm.faces.new(rings[-1])
    return bm


def cog(centre, axis, radius: float, teeth: int = 8, thickness: float = 0.02, hole: float = 0.35) -> bmesh.types.BMesh:
    """A small toothed wheel facing `axis`: `teeth` square teeth round a rim, a hole in the middle
    (a ring, so it reads as a cog and not a flower)."""
    m = k.frame_to(Vector(axis), Vector(centre))
    bm = bmesh.new()
    n = teeth * 4
    outer, inner = [], []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        r = radius if (i % 4) in (1, 2) else radius * 0.78
        outer.append((math.cos(a) * r, math.sin(a) * r))
        inner.append((math.cos(a) * radius * hole, math.sin(a) * radius * hole))
    rings = []
    for z in (thickness / 2, -thickness / 2):
        rings.append(([bm.verts.new(m @ Vector((x, y, z))) for x, y in outer],
                      [bm.verts.new(m @ Vector((x, y, z))) for x, y in inner]))
    (fo, fi), (bo, bi) = rings
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fo[i], fo[j], fi[j], fi[i]))
        bm.faces.new((bi[i], bi[j], bo[j], bo[i]))
        bm.faces.new((bo[i], bo[j], fo[j], fo[i]))
        bm.faces.new((fi[i], fi[j], bi[j], bi[i]))
    return bm


def locks(centre, radius: float, count: int, length: float, thick: float, around, up, spread: float = 360.0,
          phase: float = 0.0, curl: float = 0.5, curl_to=None, lean=None) -> list:
    """Curly fur locks round a ring (the scalloped ruff on the chest and neck, the cheeks, the tail
    plume): each a soft lock (k.flame_lock, as a lock of hair) standing out of the ring, leaning along
    `lean` and curling towards `curl_to` (default: round the ring), so the outline is a row of curls
    like the card's, not a smooth ball (round blobs melt away in the smoothing, plain spikes read
    as thorns)."""
    around, up = Vector(around).normalized(), Vector(up).normalized()
    out = []
    for i in range(count):
        a = math.radians(phase + spread * (i + 0.5) / count - spread / 2)
        d = around * math.cos(a) + up * math.sin(a)
        if lean is not None:
            d = (d + Vector(lean)).normalized()
        side = Vector(curl_to) if curl_to is not None else around.cross(up).cross(d)
        root = Vector(centre) + d * radius
        out += k.flame_blobs(k.flame_lock(root, d, length * (0.85 + 0.3 * ((i * 7) % 5) / 4), thick, curl, side, steps=5), steps=3)  # steps=3: no gap for a thin tip to break off
    return out


def shell_plate(bvh, inside, aim, across, half: tuple, thick: float, sink: float = 0.02, grid: tuple = (8, 5),
                roundness: float = 2.6) -> tuple:
    """A glossy armour plate on the skin: rays from `inside` fan out round `aim`, `half` = (spread
    along `across`, spread along aim x across) as tangents; where each leaves the skin the plate's top
    stands `thick` out (its rim lower, so the edge reads rounded) and its underside `sink` under the
    skin, so it never floats and its edge never shows a gap. The outline is a rounded rectangle
    (`roundness`: 2 an ellipse, higher squarer). Returns (bmesh, the top's grid point at (nu // 2, nv // 2), normal there): the middle only
    when both grid counts are even (an odd count puts it one row off)."""
    aim = Vector(aim).normalized()
    u = (Vector(across) - aim * aim.dot(Vector(across))).normalized()
    v = aim.cross(u).normalized()
    nu, nv = grid
    top, bottom = [], []
    bm = bmesh.new()
    centre = None
    for j in range(nv + 1):
        row_t, row_b = [], []
        for i in range(nu + 1):
            a, b = -1 + 2 * i / nu, -1 + 2 * j / nv
            r = max(abs(a), abs(b))
            norm = (abs(a) ** roundness + abs(b) ** roundness) ** (1 / roundness)
            if norm > 1e-6:  # the square grid squeezed into the rounded outline
                a, b = a * r / norm, b * r / norm
            d = aim + u * (a * half[0]) + v * (b * half[1])
            hit, n = k.surface(bvh, inside, d)
            lift = thick * (1.0 - 0.55 * r ** 6)
            row_t.append(bm.verts.new(hit + n * lift))
            row_b.append(bm.verts.new(hit - n * sink))
            if i == nu // 2 and j == nv // 2:
                centre = (hit + n * lift, n)
        top.append(row_t)
        bottom.append(row_b)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i]))
            bm.faces.new((bottom[j][i], bottom[j + 1][i], bottom[j + 1][i + 1], bottom[j][i + 1]))
    ring = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv)] + [(nv, i) for i in range(nu, 0, -1)] + \
        [(j, 0) for j in range(nv, 0, -1)]
    for idx, (j, i) in enumerate(ring):
        j2, i2 = ring[(idx + 1) % len(ring)]
        bm.faces.new((top[j][i], bottom[j][i], bottom[j2][i2], top[j2][i2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm, centre[0], centre[1]


def on_plate(parts: list, plate: bmesh.types.BMesh, normal, ref) -> None:
    """Bends flat parts (a bolt laid at `ref` on a plate's top, facing `normal`) onto the plate's
    curved top: each vertex moves along `normal` by how far the top under it stands above or below
    `ref`, so the ends neither float off nor sink into the plate."""
    tree = BVHTree.FromBMesh(plate)
    n, ref = Vector(normal).normalized(), Vector(ref)
    for ob in parts:
        for vert in ob.data.vertices:
            flat = vert.co - n * (vert.co - ref).dot(n)  # the same shift for a vertex's top and bottom: the part keeps its thickness
            top, _, _, _ = tree.ray_cast(flat + n * 0.3, -n)  # from outside, straight down: the first surface is the top
            if top is None:
                top = tree.find_nearest(flat)[0]  # past the plate's edge: follow its nearest point
            vert.co += n * (top - ref).dot(n)
