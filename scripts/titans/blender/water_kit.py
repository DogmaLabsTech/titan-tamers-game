"""Parts the water titans share, on top of titan_kit.py. Imported by build_driplet.py,
build_tsunamaw.py, build_frostnip.py and build_frostfang.py next to it.

- WATER_PALETTE: the foam and spray materials (white foam, pale blue spray, gold sparkles); a builder
  may override an entry in its own palette (Tsunamaw's teal M_Water).
- splash_sheet: one continuous wavy sheet of splashing water round the skin, clear at its foot
  with white foam along its edge, tapering tongues curling outwards (Tsunamaw's wave). Water
  parts read as water only as sheets and tongues: lumps of foam read as cotton balls, thin stalks as
  antennae.
- ice_shard: a faceted ice crystal (Frostnip's whiskers and tail, Frostfang's armour spikes).
- ice_plate: a flat faceted ice plate laid on the skin (Frostfang's armour).
- snowflake: a flat six-armed snowflake laid on the skin.
- gape_surface: where a ray from the air of an open mouth meets the skin (teeth on the jaws).
- ride_together: a face's parts (eye, iris, pupil, glint) all ride one set of weights, so they never
  slide through each other when the body squashes (Driplet's face).
Front faces -Y, +X is the titan's own left, as in titan_kit.
"""

import math

import bmesh
from mathutils import Vector

import titan_kit as k

WATER_PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Foam": ((0.86, 0.94, 1.0), 0.55, 0.0, 0.0),
    "M_Water": ((0.06, 0.42, 0.95), 0.2, 0.0, 0.0),  # deep: the game's toon light turns a pale blue white
    "M_Sparkle": ((1.0, 0.78, 0.2), 0.3, 0.0, 0.8),
}


def splash_sheet(bvh, centre: Vector, mats: dict, height: float, tongues: list, tilt: float = 10.0,
                 flare: float = 0.6, lean: float = 0.25, thickness: float = 0.014, sink: float = 0.01,
                 ripple: float = 0.15, foam_base: float = 0.22, foam_edge: float = 0.2, samples: int = 72,
                 rows: int = 8, label: str = "Splash", group: str = "", drops: bool = True,
                 sparkles: tuple = (), curl: float = 0.25, drop_size: float = 0.6, froth: float = 0.8,
                 bulk: float = 0.0, sparkle_size: float = 0.012, bubbles: int = 0) -> list:
    """Sweep a closed profile round the skin, then grow the drops out of the rolled rim.
    Tongues are (degrees from front, extra height, half width in degrees). On tall crests
    the last stretch of that height goes into the finger and its bead of water. The sheet is painted by
    vertex from M_Water to M_Foam, so the foam breaks up into the water; bubbles: how many small ones ride in it.
    (`rows` is not used.)
    """
    centre = Vector(centre)
    up = Vector((0, 0, 1))
    t = math.radians(tilt)
    m = {"label": label, "group": group, "smooth": True}
    bm = bmesh.new()
    water, white = Vector(k.material_colour(mats["M_Water"])), Vector(k.material_colour(mats["M_Foam"]))
    colours = {}

    def wet(foam: float, light: float = 0.0) -> tuple:
        """The sheet's paint: `foam` 0 clear water to 1 white, `light` lifts the water towards pale blue."""
        return tuple(water.lerp(water.lerp(white, 0.5), light).lerp(white, foam))
    finger_share = 0.41
    fingers = {}
    for deg, extra, half in tongues:
        if drops and extra >= height:
            fingers[round(deg * samples / 360) % samples] = extra

    def column(theta: float) -> list:
        out = Vector((math.sin(theta), -math.cos(theta), 0))
        loc, _ = k.surface(bvh, centre, out * math.cos(t) - up * math.sin(t))
        wave = math.sin(5 * theta + 0.7)
        h = height * (1 + ripple * wave)
        for deg, extra, half in tongues:
            d = (theta - math.radians(deg) + math.pi) % math.tau - math.pi
            if abs(d) < math.radians(half):
                lobe = 0.5 + 0.5 * math.cos(math.pi * d / math.radians(half))
                h += lobe * extra * (1 - finger_share if drops and extra >= height else 1.0)

        # A scalloped lower edge. The largest foam bubbles hang lower and push farther out.
        froths = 0.65 * math.sin(9 * theta - 0.8) + 0.35 * math.sin(14 * theta + 1.4)
        foot = thickness * (0.55 + froth * (0.45 + 0.32 * froths)) + 0.25 * bulk * h
        base = loc - out * sink + up * (height * ripple * 0.55 * math.sin(3 * theta) - 0.34 * foot * froths)
        base += out * (foot * (0.38 + 0.20 * froths))
        lip = thickness * (0.62 + foam_edge * 0.55 + 0.09 * math.cos(7 * theta))
        waist = thickness * 0.54 + bulk * h * 0.2
        crest = base + h * (up * (1 - curl) + out * (lean + flare))
        axis = (up * (1 - curl) + out * (lean + 1.5 * flare)).normalized()
        normal = Vector((out.x * axis.z, out.y * axis.z, -axis.dot(out)))
        middle = base.lerp(crest, 0.42) - out * (0.06 * h * flare)
        # Walk up the outside, over the round lip, down the inside and under the foam.
        shoulder = base.lerp(crest, foam_base * (0.85 + 0.18 * froths))
        profile = [base + out * foot,
                   shoulder + out * (0.95 * foot),
                   middle + out * waist,
                   crest + normal * (lip * 0.91) - axis * (lip * 0.54)]
        for j in range(5):
            a = j * math.pi / 4
            profile.append(crest + lip * (normal * math.cos(a) + axis * math.sin(a)))
        profile.extend([crest - normal * (lip * 0.91) - axis * (lip * 0.54),
                        middle - out * waist,
                        base - out * (0.75 * foot),
                        base - out * (0.50 * foot) - up * (0.65 * foot),
                        base + out * (0.64 * foot) - up * (0.85 * foot)])
        return profile

    # The foam fades into the water: white over the lip, clear below it and at the foot, where it runs into the skin.
    foamy = [0.16, 0.04, 0.0, 0.02, 0.25, 0.8, 1.0, 0.8, 0.25, 0.02, 0.0, 0.05, 0.12, 0.14]
    grid = [[bm.verts.new(p) for p in column(math.tau * i / samples)] for i in range(samples)]
    for i, col in enumerate(grid):
        for j, v in enumerate(col):
            broken = 0.2 * math.sin(i * 2.4 + j) + 0.12 * math.sin(i * 5.1)  # never an even piping
            colours[v] = wet(max(0.0, min(1.0, foamy[j] + (broken if 0.0 < foamy[j] < 1.0 else 0.0))), 0.35 if j in (3, 4, 8, 9) else 0.0)
    for i, a in enumerate(grid):
        b = grid[(i + 1) % samples]
        for j in range(len(a)):
            # Leave a two-by-two patch open on the roll for each finger.
            if j in (5, 6) and (i in fingers or (i + 1) % samples in fingers):
                continue
            n = (j + 1) % len(a)
            bm.faces.new((a[j], b[j], b[n], a[n]))

    for i, extra in fingers.items():
        prev, col, nxt = grid[i - 1], grid[i], grid[(i + 1) % samples]
        rim = [col[5], nxt[5], nxt[6], nxt[7], col[7], prev[7], prev[6], prev[5]]
        start = col[6].co.copy()
        del colours[col[6]]
        bm.verts.remove(col[6])
        across = (col[4].co - col[8].co).normalized()
        axis = (start - (col[4].co + col[8].co) * 0.5).normalized()
        along = axis.cross(across)
        reach = extra * finger_share
        r = min(drop_size * thickness, reach * 0.51)
        # Narrow neck and rounded bead, all part of the same surface as the lip.
        for distance, radius, foam in ((0.1 * reach, 1.04, 0.7), (0.32 * reach, 0.64, 0.3),
                                       (reach - r * 0.89, 0.75, 0.05), (reach - r * 0.35, 1.1, 0.0),
                                       (reach + r * 0.35, 1.1, 0.12), (reach + r * 0.9, 0.68, 0.4)):
            pos = start + axis * distance + across * (0.18 * distance ** 2 / reach)
            ring = [bm.verts.new(pos + r * radius * (across * math.cos(j * math.pi / 4) +
                                                     along * math.sin(j * math.pi / 4))) for j in range(8)]
            for j in range(8):
                colours[ring[j]] = wet(foam, 0.3)
                bm.faces.new((rim[j - 1], rim[j], ring[j], ring[j - 1]))
            rim = ring
        top = bm.verts.new(pos + (axis + across * 0.36) * (r * 0.35))
        colours[top] = wet(0.5)
        for j in range(0, 8, 2):
            bm.faces.new((rim[j - 2], rim[j - 1], rim[j], top))

    # One material, painted by vertex; as wet as the water it is made of.
    sheet = k.part(f"{label}Sheet", bm, k.painted_like(mats["M_Water"], "M_Splash"), colours=colours, **m)
    sheet.modifiers.new("Round the splash", "SUBSURF").levels = 1
    k.bake_modifiers(sheet)
    parts = [sheet]
    for i in range(bubbles):  # little bubbles riding in it, thicker towards the foam
        profile = column(math.tau * ((i * 0.618034) % 1.0))
        up_it = 0.16 + 0.6 * ((i * 0.754878) % 1.0)
        out = (profile[2] - profile[10]).normalized()
        at = profile[1].lerp(profile[2], up_it / 0.5) if up_it < 0.5 else profile[2].lerp(profile[3], (up_it - 0.5) / 0.5)
        r = thickness * (0.08 + 0.16 * ((i * 0.41) % 1.0) ** 2)
        parts.append(k.part(f"{label}Bubble{i}", k.ellipsoid(at - out * r * 0.35, Vector((r, r, r)), (8, 5)), mats["M_Foam"], **m))
    for j, deg in enumerate(sparkles):
        profile = column(math.radians(deg))
        out = (profile[2] - profile[10]).normalized()
        side = up.cross(out)
        c = profile[2] + out * (sparkle_size * 0.27)
        star = bmesh.new()
        points = []
        for i in range(8):
            a = math.pi * i / 4
            radius = sparkle_size * (0.4 if i % 2 else 1)
            points.append(star.verts.new(c + radius * (side * (0.82 * math.cos(a)) + up * math.sin(a))))
        front = star.verts.new(c + out * (sparkle_size * 0.3))
        back = star.verts.new(c - out * (sparkle_size * 0.7))
        for i in range(8):
            star.faces.new((front, points[i - 1], points[i]))
            star.faces.new((back, points[i], points[i - 1]))
        parts.append(k.part(f"{label}Sparkle{j}", star, mats["M_Sparkle"], **m))
    return parts


def ice_shard(base, direction, length: float, radius: float, curl: float = 0.08, sides: int = 5) -> bmesh.types.BMesh:
    """A faceted ice crystal from base along direction (titan_kit.shard: flat faces, wider a third
    of the way up, the tip curling back a little)."""
    return k.shard(Vector(base), Vector(direction), length, radius, curl=curl, sides=sides)


def ice_plate(bvh, inside, out, half, sink: float = 0.4, facets: int = 6, bulge: float = 0.35) -> bmesh.types.BMesh:
    """A flat faceted ice plate on the skin (Frostfang's armour): found by a ray from `inside`
    towards `out`, a low cut gem `half` = (across, along, thickness) lying along the skin's normal,
    sunk by `sink` of its thickness so it never floats. Flat faces read as cut ice."""
    loc, nrm = k.surface(bvh, inside, out)
    hx, hy, hz = half
    bm = bmesh.new()
    rim, top = [], []
    for i in range(facets):
        a = 2 * math.pi * (i + 0.5) / facets
        rim.append(bm.verts.new((hx * math.cos(a), hy * math.sin(a), -hz * 0.6)))
        top.append(bm.verts.new((hx * 0.62 * math.cos(a), hy * 0.62 * math.sin(a), hz * (0.6 + bulge * 0.4))))
    peak = bm.verts.new((0.0, 0.0, hz))
    low = bm.verts.new((0.0, 0.0, -hz))
    for i in range(facets):
        j = (i + 1) % facets
        bm.faces.new((rim[i], rim[j], top[j], top[i]))
        bm.faces.new((top[i], top[j], peak))
        bm.faces.new((rim[j], rim[i], low))
    m = k.frame_to(nrm, loc + nrm * hz * (0.6 - sink * 2.0))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def snowflake(bvh, inside, out, size: float, thickness: float = 0.004, arm: float = 0.11, spin: float = 0.0) -> bmesh.types.BMesh:
    """A flat six-armed snowflake (each arm with two side twigs) where a ray from `inside` towards
    `out` leaves the skin, bent onto it (each point laid on the skin by its own ray), lifted off it: `size` is the arm length, `arm` the arms'
    width as a share of it. The arms start inside a thicker hexagon at the middle and the twigs are
    thinner than the arms, so no two faces lie on each other (no z-fighting where they cross)."""
    loc, nrm = k.surface(bvh, inside, out)
    m = k.frame_to(nrm, loc + nrm * thickness * 0.8)
    bm = bmesh.new()
    w = size * arm * 0.5

    def prism(outline: list, depth: float) -> None:
        fr = [bm.verts.new(Vector((q.x, q.y, depth / 2))) for q in outline]
        bk = [bm.verts.new(Vector((q.x, q.y, -depth / 2))) for q in outline]
        bm.faces.new(fr)
        bm.faces.new(bk[::-1])
        n = len(outline)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((fr[j], fr[i], bk[i], bk[j]))

    def bar(base: Vector, a: float, length: float, width: float, depth: float, steps: int = 6) -> None:
        """A tapering bar of `steps` rings (short faces bend with the skin; no faces inside it)."""
        d = Vector((math.cos(a), math.sin(a), 0.0))
        s_ = Vector((-d.y, d.x, 0.0))
        rings = []
        for i in range(steps + 1):
            c = base + d * (length * i / steps)
            hw = width * (1.0 - 0.55 * i / steps)
            rings.append([bm.verts.new(c + s_ * x + Vector((0, 0, z))) for x, z in
                          ((-hw, -depth / 2), (hw, -depth / 2), (hw, depth / 2), (-hw, depth / 2))])
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(4):
                bm.faces.new((r0[j], r0[(j + 1) % 4], r1[(j + 1) % 4], r1[j]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    prism([Vector((math.cos(spin + math.pi * i / 3), math.sin(spin + math.pi * i / 3), 0.0)) * w * 2.2 for i in range(6)],
          thickness * 1.6)
    for i in range(6):
        a = spin + math.pi * i / 3
        d = Vector((math.cos(a), math.sin(a), 0.0))
        bar(d * w * 2.05, a, size - w * 2.05, w, thickness)  # neighbouring arms never overlap
        for side_ in (1, -1):
            across = Vector((-d.y, d.x, 0.0)) * side_ * w * 0.6  # each twig from its own side: the pair never overlap
            bar(d * size * 0.5 + across, a + side_ * math.radians(55), size * 0.3, w * 0.75, thickness * 0.5, steps=3)
    inside = Vector(inside)
    for v in bm.verts:  # bent onto the skin: a flat flake on a round head stands off it at its edges
        flat = m @ Vector((v.co.x, v.co.y, 0.0))
        hit, hn = k.surface(bvh, inside, flat - inside)
        v.co = hit + hn * (thickness * 0.8 + v.co.z)
    return bm


def gape_surface(bvh, air, direction) -> tuple:
    """Where a ray from `air` (a point in the open mouth, outside the body) meets the skin:
    (point, normal), the normal facing back along the ray. With `air` in the gape and the ray aimed
    at a jaw, that is the jaw's inner face; it does not know which surface it met, so aim it where
    nothing but the jaw is in the way (tests/titans/hard_parts.py checks each tooth sits in its
    titan's mouth box). Raises when the ray misses, or when `air` is inside the body (the ray then leaves
    the skin instead of meeting it: a tooth rooted there is buried, as a
    lower tooth cast from below the jaw would be)."""
    d = Vector(direction).normalized()
    loc, nrm = k.surface(bvh, air, d)
    if nrm.dot(d) >= 0.0:
        raise RuntimeError(f"{tuple(round(c, 3) for c in air)} is inside the body, not in the open mouth")
    return loc, nrm


def ride_together(body, parts: list, at) -> None:
    """Makes all `parts` ride the skeleton with the one set of bone weights of the body vertex
    nearest to `at` (a face's eye parts on a body that squashes: Driplet's). Each part taking the
    weights of the vertex nearest to itself (titan_kit.attach_parts "body") lets an iris and its
    pupil move apart when the body squashes, and their fronts fight (z-fighting)."""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    weights = k.weights_of(body, kd, Vector(at))
    for ob in parts:
        k.ride(ob, weights)
