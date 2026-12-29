"""Builds two of Shellport's landmarks out of house_kit's painted parts, as its houses are (build_houses.py): the covered
bridge over the Tide River (its lower half and its roof apart, so the roof can fade) and the bandstand, into
assets/story/places/shellport/landmarks/, each with its baked shade and lamplight (-light.png, -night.png).

Run from the repo root (headless Blender, or bpy as a package):
  python3 assets/story/places/shellport/blender/build_house_marks.py --out assets/story/places/shellport/landmarks [--only bandstand] [--quick]

Sizes and spots are place.gd's (its landmarks' boxes) and tests/story/test_place_shellport.gd's (the bridge's four lanterns).
A landmark casts its shadow from one coarse copy, "<name>ShadowCaster" (shell_kit.shadow_caster; house_import.gd reads it).
"""

import argparse
import math
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402  (first: it brings bmesh and mathutils)
import bmesh  # noqa: E402
import build_houses as town  # noqa: E402
import shell_kit  # noqa: E402
import numpy as np  # noqa: E402
from build_houses import BLUE, BRASS, BRIDGE_RED, CEDAR, CEDAR_DARK, CREAM, IRON, SILVER, STONE, STONE_CAP, TEAL, cobbles, face, limb  # noqa: E402
from build_hearth_houses import bracket  # noqa: E402
from house_kit import GLOW, House, at, fresh, pane_uv, shade  # noqa: E402
from mathutils import Vector  # noqa: E402

## The bridge is cut here (m up): what is higher fades over the tamer (ROOF_AT in place.gd).
SPLIT = 2.6
LOW, HIGH, LAMP = 0, 20, 30          # parts of the bridge: its lower half, its upper half, its four lanterns


# ===================================================================== the covered bridge
def covered_bridge() -> tuple:
    """14 m long along z, its deck 0.7 m up: red boards on a timber frame one sees through both mouths, a red cedar roof with a silver
    ridge, stone abutments, a name board at each end; chalk on the floor, and the lemonade counter that closes the town's mouth."""
    h = House("CoveredBridge", seed=1882)
    long, wide, deck, eave = 7.0, 2.2, 0.7, 3.62
    mouth, crown = 1.6, 3.76
    red, red_dark, red_roof = "c4523a", "9c3f2c", "b5563f"

    def cut(x: tuple, y: tuple, z: tuple, code: str, paint: str = "trim", drop: str = "", **how) -> None:
        """A box, what is above SPLIT in the upper half."""
        if y[0] < SPLIT:
            h.part = LOW
            h.span(x, (y[0], min(y[1], SPLIT)), z, code, paint, drop=drop + ("t" if y[1] > SPLIT else ""), **how)
        if y[1] > SPLIT:
            h.part = HIGH
            h.span(x, (max(y[0], SPLIT), y[1]), z, code, paint, drop=drop + ("b" if y[0] < SPLIT else ""), **how)
        h.part = LOW
    # ---- abutments of river stone, a kerb of big round stones on each
    for end in (-1, 1):
        z0, z1 = sorted((end * (long - 1.15), end * (long + 0.85)))
        w = wide + 0.5
        h.wall((-w, w), (-0.75, deck - 0.02), (z1, 0), STONE, "stone", facing="south", origin=-0.75)
        h.wall((-w, w), (-0.75, deck - 0.02), (z0, 0), STONE, "stone", facing="north", origin=-0.75)
        for s, facing in ((1, "east"), (-1, "west")):
            h.wall((s * w, 0), (-0.75, deck - 0.02), (z0, z1), STONE, "stone", facing=facing, origin=-0.75)
        h.span((-w - 0.06, w + 0.06), (deck - 0.1, deck + 0.02), (z0 - 0.06, z1 + 0.06), STONE_CAP, "plaster", bevel=0.04, drop="b")
        for s in (-1, 1):
            for k in range(3):
                h.ball((s * (w - 0.1 - 0.03 * k), deck + 0.03, end * (long + 0.18 + 0.27 * k)), 0.17 - 0.015 * k, ["9fb0bd", "c9bfa8", "8f9fac"][(k + s + end) % 3], "plaster", sides=8, squash=(1.0, 0.8, 1.0))
            h.span(tuple(sorted((s * (wide + 0.16), s * (wide + 0.44)))), (deck, deck + 0.52), tuple(sorted((end * (long + 0.08), end * (long + 0.4)))), STONE, "stone", bevel=0.03, drop="b")
            h.span(tuple(sorted((s * (wide + 0.12), s * (wide + 0.48)))), (deck + 0.52, deck + 0.6), tuple(sorted((end * (long + 0.04), end * (long + 0.44)))), STONE_CAP, "plaster", bevel=0.025)
    # ---- what carries the deck, the floor
    for x in (-1.9, -0.65, 0.65, 1.9):
        h.span((x - 0.13, x + 0.13), (deck - 0.62, deck - 0.12), (-long + 1.0, long - 1.0), CEDAR_DARK, "grain", drop="tns", along=at(0, 0, 1))
    for k in range(9):
        z = -5.2 + 1.3 * k
        h.span((-wide - 0.22, wide + 0.22), (deck - 0.24, deck - 0.05), (z - 0.1, z + 0.1), CEDAR_DARK, "grain", drop="t")
    for k in range(34):
        z = -long + 14.0 * k / 34
        h.span((-wide + 0.06, wide - 0.06), (deck - 0.05, deck), (z + 0.008, z + 14.0 / 34 - 0.008), shade("b98f64", h.rng.uniform(0.88, 1.08)), "grain", drop="ewb" if 0 < k < 33 else "ewb")
    # ---- the walls: red boards outside, bare timber inside, a row of openings one sees the river through
    slits = [(-4.8 + 2.4 * k - 0.42, -4.8 + 2.4 * k + 0.42, 1.95, 2.45) for k in range(5)]
    for s, facing, inside in ((1, "east", "west"), (-1, "west", "east")):
        for part, lo, hi, gaps in ((LOW, deck - 0.1, SPLIT, slits), (HIGH, SPLIT, eave, [])):
            h.part = part
            h.wall((s * wide, 0), (lo, hi), (-long, long), red, "batten", gaps, facing=facing, origin=deck - 0.1, reveal=0.0)
            h.wall((s * (wide - 0.1), 0), (lo, hi), (-long, long), "a87850", "batten", gaps, facing=inside, origin=deck - 0.1, reveal=0.0)
        h.part = LOW
        for z0, z1, y0, y1 in slits:
            with h._placed((z0 + z1) / 2, s * wide, facing):
                w = (z1 - z0) / 2
                for sx in (-1, 1):
                    h.span(tuple(sorted((sx * w, sx * (w + 0.08)))), (y0 - 0.02, y1), (-0.12, 0.05), CREAM, drop="n")
                h.span((-w - 0.1, w + 0.1), (y1, y1 + 0.09), (-0.12, 0.06), CREAM, bevel=0.012, drop="n")
                h.span((-w - 0.14, w + 0.14), (y0 - 0.08, y0), (-0.12, 0.1), CREAM, bevel=0.012, drop="n")
        h.span(tuple(sorted((s * (wide - 0.02), s * (wide + 0.07)))), (deck - 0.14, deck + 0.1), (-long, long), CEDAR_DARK, "grain", drop="w" if s > 0 else "e", along=at(0, 0, 1))
        h.part = HIGH
        h.span(tuple(sorted((s * (wide - 0.02), s * (wide + 0.06)))), (eave - 0.2, eave), (-long, long), CREAM, drop="tns" + ("w" if s > 0 else "e"), along=at(0, 0, 1))
        h.span(tuple(sorted((s * (wide - 0.02), s * (wide + 0.045)))), (SPLIT, SPLIT + 0.1), (-long, long), red_dark, drop="ns" + ("w" if s > 0 else "e"), along=at(0, 0, 1))
        # The frame inside: posts, a rail, crossed braces.
        x = s * (wide - 0.17)
        for k in range(7):
            z = -6.0 + 2.0 * k
            cut((x - 0.08, x + 0.08), (deck, eave), (z - 0.09, z + 0.09), CEDAR, "grain", along=at(0, 1, 0))
            if k < 6:
                for a, b, lift in ((z + 0.1, z + 1.9, 0.0), (z + 1.9, z + 0.1, 0.03)):
                    h.part = LOW
                    h.rod((x - s * lift, deck + 0.05, a), (x - s * lift, 1.9, b), 0.045, shade(CEDAR, 0.9), "grain", square=True, wide=0.03)
        h.part = LOW
        h.span((x - 0.06, x + 0.06), (1.82, 1.92), (-long + 0.1, long - 0.1), CEDAR, "grain", drop="ns", along=at(0, 0, 1))
        h.part = HIGH
        h.span((x - 0.1, x + 0.1), (eave - 0.22, eave - 0.02), (-long, long), CEDAR, "grain", drop="ns", along=at(0, 0, 1))
    h.part = HIGH
    for k in range(7):                                                   # tie beams and rafters under the roof
        z = -6.0 + 2.0 * k
        h.span((-wide + 0.1, wide - 0.1), (eave - 0.04, eave + 0.12), (z - 0.08, z + 0.08), CEDAR, "grain", drop="ew")
        h.rod((0.0, eave + 0.1, z), (0.0, 5.3, z), 0.06, CEDAR, "grain", square=True)
        for s in (-1, 1):
            h.rod((s * 1.5, eave + 0.1, z), (s * 0.1, 4.85, z), 0.05, CEDAR, "grain", square=True)
    # ---- the roof: split cedar painted red, kicked out at the eaves, a silver ridge
    line = [(0.0, 5.5), (1.5, 4.28), (2.25, 3.66), (2.72, 3.4)]
    run = (-long - 0.62, long + 0.62)
    for s in (-1, 1):
        h.slope(run, [(s * o, u) for o, u in line], red_roof, "shingle", 0.12, along="z", under="9c7048", sag=0.06, edge=red_dark, steps=6)
        for k in range(15):
            z = -6.65 + 0.95 * k
            h.rod((s * 2.15, 3.66, z), (s * 2.62, 3.37, z), 0.045, CREAM, "trim", square=True, wide=0.035)
        for a, b in ((run[0] - 0.03, 0.0), (0.0, run[1] + 0.03)):
            ua, ub = 5.72 - (0.06 if a == 0.0 else 0.0), 5.72 - (0.06 if b == 0.0 else 0.0)
            h.slab([(0.0, ua, a), (0.0, ub, b), (s * 0.2, ub - 0.15, b), (s * 0.2, ua - 0.15, a)], 0.035, SILVER, "grain", along=at(0, 0, 1))
    # ---- the two mouths: a cut-cornered opening in cream, boards round it, a gable with the town's name
    for end, facing in ((-1, "north"), (1, "south")):
        with h._placed(0.0, end * long, facing):
            corner = 0.45
            for s in (-1, 1):                                            # boards beside the mouth, a belt where the halves meet
                for part, lo, hi in ((LOW, deck - 0.1, SPLIT), (HIGH, SPLIT, crown - corner)):
                    h.part = part
                    face(h, [(s * mouth, lo), (s * wide, lo), (s * wide, hi), (s * mouth, hi)], 0.0, "south", red, "batten", deck - 0.1)
                h.span(tuple(sorted((s * (mouth + 0.1), s * (wide - 0.08)))), (SPLIT, SPLIT + 0.1), (0.0, 0.04), red_dark, drop="new")
            h.part = HIGH
            peak = 5.44
            for s in (-1, 1):
                face(h, [(s * mouth, crown - corner), (s * wide, crown - corner), (s * 2.2, 3.70), (s * 1.5, 4.26), (s * (mouth - corner), 4.26 + (1.5 - mouth + corner) * 0.787), (s * (mouth - corner), crown)], 0.0, "south", red, "batten",
                     deck - 0.1)
                face(h, [(0.0, crown), (s * (mouth - corner), crown), (s * (mouth - corner), 4.26 + (1.5 - mouth + corner) * 0.787), (0.0, peak)], 0.0, "south", red, "batten", deck - 0.1)
            # The trim round the mouth.
            for s in (-1, 1):
                for part, lo, hi in ((LOW, deck, SPLIT), (HIGH, SPLIT, crown - corner + 0.02)):
                    h.part = part
                    h.span(tuple(sorted((s * (mouth - 0.03), s * (mouth + 0.13)))), (lo, hi), (-0.12, 0.06), CREAM, drop="t" if part == LOW else "b")
                    h.span(tuple(sorted((s * (wide + 0.05), s * (wide - 0.1)))), (lo, min(hi, 3.6)), (-0.1, 0.05), CREAM, drop="t" if part == LOW else "b")
                h.part = HIGH
                h.rod((s * (mouth + 0.05), crown - corner - 0.01, -0.03), (s * (mouth - corner + 0.03), crown + 0.05, -0.03), 0.08, CREAM, "trim", square=True, wide=0.09)
                for x, u in ((mouth + 0.05, crown - corner + 0.02), (mouth - corner + 0.02, crown + 0.05)):      # blocks where the trim bends
                    h.span((s * x - 0.11, s * x + 0.11), (u - 0.11, u + 0.11), (-0.13, 0.085), CREAM, bevel=0.02)
            h.span((-mouth + corner - 0.04, mouth - corner + 0.04), (crown - 0.03, crown + 0.13), (-0.12, 0.06), CREAM, drop="ew")
            h.fascia(line, 0.13, 0.58, 0.65, CREAM, low=0.09)            # bargeboards under the roof's end
            h.plate([(-0.2, 5.46), (0.0, 5.2), (0.2, 5.46), (0.0, 5.7)], 0.65, 0.68, CREAM, bevel=0.01)
            h.rod((-1.05, 4.62, 0.6), (1.05, 4.62, 0.6), 0.045, CREAM, "trim", square=True, wide=0.03)
            for s in (-0.72, -0.36, 0.0, 0.36, 0.72):
                h.rod((s * 0.35, 4.66, 0.6), (s, 5.48 - abs(s) * 0.813, 0.6), 0.024, CREAM, "trim", square=True)
            # The name board.
            h.span((-1.3, 1.3), (3.93, 4.4), (0.0, 0.07), "6a3322", bevel=0.018, drop="n")
            h.span((-1.25, 1.25), (3.98, 4.35), (0.064, 0.078), "fff3d8", "grain", drop="newtb")
            h.words("Shellport", (0.0, 4.15, 0.078), 0.34, "7a2f20", 2.35)
            h.part = LOW
            for k, s in enumerate((-1, 1)):                              # the lanterns: each its own surface, so each has its pool of light
                x, z = s * 1.95, 0.26
                h.part = LOW
                h.span((x - 0.05, x + 0.05), (1.86, 2.14), (0.0, 0.03), IRON, "metal", drop="n")
                h.rod((x, 2.08, 0.02), (x, 2.08, z), 0.016, IRON, "metal")
                h.lathe((x, 1.86, z), [(0.15, 0.0), (0.05, 0.12), (0.03, 0.2), (0.0, 0.23)], IRON, "metal", sides=6, soft=20)
                h.lathe((x, 1.53, z), [(0.05, 0.0), (0.1, 0.04)], IRON, "metal", sides=6, soft=20)
                h.lamp(x, 1.72, z + 0.05, 1.7)
                h.part = LAMP + (0 if end < 0 else 2) + k
                h.lathe((x, 1.57, z), [(0.075, 0.0), (0.115, 0.29)], "ffffff", slot=GLOW, sides=6, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
            h.part = LOW
    # ---- swallows' nests under the eaves
    h.part = HIGH
    for s in (-1, 1):
        for z in (-5.1, -1.0, 3.6):
            h.ball((s * (wide + 0.12), 3.42, z), 0.13, "9a7a58", "plaster", sides=7, squash=(0.9, 0.7, 1.2))
    h.part = LOW
    # ---- chalk on the floor: a sun, a flower, a hopscotch court

    def chalk(points: list, code: str, closed: bool = True) -> None:
        bm = bmesh.new()
        for (ax, az), (bx, bz) in zip(points, points[1:] + points[:1] if closed else points[1:]):
            n = math.dist((ax, az), (bx, bz)) or 1.0
            ox, oz = -(bz - az) / n * 0.022, (bx - ax) / n * 0.022
            f = bm.faces.new([bm.verts.new(at(x, deck + 0.006, z)) for x, z in ((ax - ox, az - oz), (bx - ox, bz - oz), (bx + ox, bz + oz), (ax + ox, az + oz))])
            f.normal_update()
            if f.normal.z < 0:
                f.normal_flip()
        h.add(bm, code, "plain")
    chalk([(-0.95 + 0.24 * math.cos(k / 10 * math.tau), -5.1 + 0.24 * math.sin(k / 10 * math.tau)) for k in range(10)], "fff0a0")
    for k in range(8):
        a = k / 8 * math.tau
        chalk([(-0.95 + 0.32 * math.cos(a), -5.1 + 0.32 * math.sin(a)), (-0.95 + 0.45 * math.cos(a), -5.1 + 0.45 * math.sin(a))], "fff0a0", False)
    for k in range(5):
        a = k / 5 * math.tau
        chalk([(0.95 + 0.16 * math.cos(a) + 0.1 * math.cos(b), -5.2 + 0.16 * math.sin(a) + 0.1 * math.sin(b)) for b in (j / 6 * math.tau for j in range(6))], "ffc4dc")
    for x, z in ((-0.55, -2.4), (-0.75, -2.8), (-0.35, -2.8), (-0.55, -3.2), (-0.75, -3.6), (-0.35, -3.6)):
        chalk([(x - 0.18, z - 0.18), (x + 0.18, z - 0.18), (x + 0.18, z + 0.18), (x - 0.18, z + 0.18)], "ffffff")
    h.words("hi!", (0.7, deck + 0.002, -3.6), 0.34, "ffffff", facing="up")
    # ---- the lemonade counter that closes the town's mouth: a striped cloth, jugs, cups, a basket of apples
    cz, w = -long + 0.05, mouth - 0.06
    n = 12
    for k in range(n):
        a, b = -w + 2 * w * k / n, -w + 2 * w * (k + 1) / n
        code = "fff6e6" if k % 2 else "ef8fb2"
        h.span((a, b), (deck + 0.02, 1.44), (cz - 0.6, cz + 0.6), code, "plaster", drop="tbew")
    for s in (-1, 1):
        h.span(tuple(sorted((s * w, s * (w - 0.01)))), (deck + 0.02, 1.44), (cz - 0.6, cz + 0.6), "fff6e6", "plaster", drop="tb")
    h.span((-w - 0.02, w + 0.02), (1.42, 1.49), (cz - 0.68, cz + 0.68), "c08a54", "grain", bevel=0.015)
    for dz in (-1, 1):
        for k in range(16):                                              # a scalloped edge
            x = -w + 2 * w * (k + 0.5) / 16
            h.plate([(x - 0.1, 1.42), (x + 0.1, 1.42), (x + 0.07, 1.33), (x, 1.29), (x - 0.07, 1.33)], cz + dz * 0.605, cz + dz * 0.625, "fff6e6", "plaster")
    for x, z in ((-0.95, cz + 0.2), (-1.2, cz - 0.15)):
        h.lathe((x, 1.49, z), [(0.1, 0.0), (0.125, 0.05), (0.12, 0.2), (0.07, 0.28), (0.085, 0.33), (0.0, 0.31)], "ffe27a", "plaster", sides=10, soft=60)
        limb(h, [(x + 0.11, 1.73, z), (x + 0.19, 1.67, z), (x + 0.12, 1.57, z)], 0.014, "fff6e6", 5)
    for k in range(5):
        h.lathe((-0.6 + k * 0.17, 1.49, cz + 0.3 - 0.1 * (k % 2)), [(0.035, 0.0), (0.05, 0.12), (0.0, 0.1)], ["fff6e6", "8fd0d4", "ffc4dc"][k % 3], "plaster", sides=8)
    h.lathe((0.85, 1.49, cz), [(0.2, 0.0), (0.27, 0.16), (0.27, 0.2), (0.22, 0.2), (0.22, 0.14)], "b98a52", "louvre", sides=12, soft=40)
    for k in range(7):
        a = k * math.tau / 6
        r = 0.13 if k < 6 else 0.0
        h.ball((0.85 + r * math.cos(a), 1.7 + (0.06 if k == 6 else 0.0), cz + r * math.sin(a)), 0.08, "d8402f" if k % 3 else "e8b83a", "plaster", sides=7)
    for end in (-1, 1):
        with h._placed(0.0, cz + end * 0.62, "south" if end > 0 else "north"):
            h.span((-0.82, 0.82), (0.86, 1.22), (0.0, 0.035), "f7d765", "grain", bevel=0.012, drop="n")
            h.words("Bridge Days!", (0.0, 1.035, 0.035), 0.27, "a8402c", 1.5)
    # ---- the foot: loose stones, ivy up the town's side
    for end in (-1, 1):
        cobbles(h, (-2.6, 2.6), end * (long + 0.9), gap=0.6, size=(0.1, 0.2))
    parts = {"covered-bridge": [(LOW, "CoveredBridge"), *[(LAMP + k, "MouthLantern%d" % (k + 1)) for k in range(4)]], "covered-bridge-roof": [(HIGH, "CoveredBridgeRoof")]}
    return h, parts


# ===================================================================== the bandstand
def bandstand() -> tuple:
    """An octagon for the town's band: a river-stone foot, white turned posts with sawn brackets, a green roof like a bell with a little
    lantern on top; bunting and roses, a fiddle and a banjo left on a chair, two music stands, the "Bridge Days" board."""
    h = House("Bandstand", seed=1999)
    n = 8
    spots = [(math.cos((k + 0.5) / n * math.tau), math.sin((k + 0.5) / n * math.tau)) for k in range(n)]
    turn = [90.0 - math.degrees((k + 1) / n * math.tau) for k in range(n)]                      # which way each side faces
    white = "fdfbf4"

    def ring(profile: list, code: str, paint: str, origin: float = 0.0, inward: bool = False, **how) -> None:
        """Eight flat sides swept along `profile` [(radius to a corner, up)...]."""
        for (r0, u0), (r1, u1) in zip(profile, profile[1:]):
            for k in range(n):
                (c, s), (c2, s2) = spots[k], spots[(k + 1) % n]
                bm = bmesh.new()
                corners = [(c * r0, u0, s * r0), (c2 * r0, u0, s2 * r0), (c2 * r1, u1, s2 * r1), (c * r1, u1, s * r1)]
                if r1 < 1e-4:
                    corners = corners[:3]
                f = bm.faces.new([bm.verts.new(at(*p)) for p in corners])
                f.normal_update()
                out = Vector((c + c2, -(s + s2), 0.35 if u1 != u0 and not inward else 0.0))
                if abs(f.normal.z) > 0.98:
                    out = Vector((0, 0, -1.0 if inward else 1.0))
                if (f.normal.dot(out) < 0) != (inward and abs(f.normal.z) <= 0.98):
                    f.normal_flip()
                h.add(bm, code, paint, origin=origin, soft=10.0, **how)
    # ---- the foot, the floor, the steps
    ring([(1.62, -0.05), (1.6, 0.42)], STONE, "stone", -0.05)
    ring([(1.68, 0.4), (1.7, 0.44), (1.7, 0.5), (1.66, 0.52)], STONE_CAP, "plaster")
    for k in range(16):
        z, w = -1.42 + 2.84 * k / 16, 2.84 / 16
        reach = min(1.42, 2.0 - max(abs(z), abs(z + w)))
        h.span((-reach, reach), (0.44, 0.505), (z + 0.006, z + w - 0.006), shade("c79c70", h.rng.uniform(0.9, 1.07)), "grain", drop="b")
    ring([(1.52, 0.5), (0.0, 0.5)], "8a6a4c", "grain")
    for k, (a, b) in enumerate(((1.82, 1.99), (1.65, 1.82), (1.36, 1.65))):
        h.span((a, b), (0.0, 0.14 * (k + 1)), (-0.6, 0.6), "d2d9d8", "plaster", bevel=0.02, drop="bw")
    # ---- posts, rails, brackets, a fretwork band
    post, top = 1.42, 2.82
    for k, (c, s) in enumerate(spots):
        x, z = c * post, s * post
        h.lathe((x, 0.5, z), [(0.09, 0.0), (0.09, 0.3), (0.06, 0.34), (0.055, 0.42), (0.072, 0.9), (0.055, 1.6), (0.045, 1.7), (0.075, 1.76), (0.045, 1.82), (0.07, 1.9), (0.07, top - 0.5)], white, sides=8, soft=60)
        c2, s2 = spots[(k + 1) % n]
        x2, z2 = c2 * post, s2 * post
        side = math.hypot(x2 - x, z2 - z) / 2
        with h.turned(turn[k]), h.moved(0.0, 0.0, post * math.cos(math.pi / n)):
            if k != 7:
                h.span((-side, side), (1.36, 1.43), (-0.045, 0.045), white, bevel=0.014, drop="ew")
                h.span((-side, side), (0.6, 0.65), (-0.03, 0.03), white, drop="ewb")
                for j in range(6):
                    a = -side + 2 * side * (j + 1) / 7
                    h.span((a - 0.02, a + 0.02), (0.65, 1.36), (-0.02, 0.02), white, drop="tb")
                h.plate([(-0.15, 1.0), (0.0, 0.8), (0.15, 1.0), (0.0, 1.2)], 0.02, 0.035, TEAL if k % 2 else BRIDGE_RED, "trim")
            h.span((-side, side), (top, top + 0.13), (-0.07, 0.07), white, bevel=0.014, drop="ew")
            for way in (-1, 1):
                bracket(h, -way * (side - 0.05), top + 0.01, 0.0, way, 0.27, white)
            # Bunting from post to post, a flag every hand.
            flags = 7
            line = []
            for j in range(flags + 1):
                t = j / flags
                line.append((-side + 2 * side * t, top - 0.05 - 0.2 * 4 * t * (1 - t)))
            for j, ((xa, ya), (xb, yb)) in enumerate(zip(line, line[1:])):
                h.plate([(xa + 0.01, ya), (xb - 0.01, yb), ((xa + xb) / 2, (ya + yb) / 2 - 0.16)], 0.085, 0.09, ["e2524f", "fff3d8", "3c9aa6", "f3cf55", "f08cb4"][(j + k * 2) % 5], "plaster", back=True)
    # ---- the roof: a bell of round shingles, white under it, a little lantern on top
    bell = [(2.06, 2.93), (1.72, 3.05), (1.32, 3.28), (0.95, 3.6), (0.62, 3.95), (0.4, 4.16)]
    for a, b in zip(bell, bell[1:]):
        ring([a, b], "4f9272", "scale", 2.9)
    ring([(2.06, 2.84), (2.09, 2.86), (2.09, 2.95), (2.04, 2.96)], CREAM, "trim")
    ring([(0.34, 4.0), (1.0, 3.45), (2.04, 2.85)], "bfe0da", "grain", inward=True)
    for k, (c, s) in enumerate(spots):
        for (r0, u0), (r1, u1) in zip(bell, bell[1:]):
            h.rod((c * r0, u0 + 0.02, s * r0), (c * r1, u1 + 0.02, s * r1), 0.03, "3d7a5e", "metal", square=True, wide=0.045)
    ring([(0.46, 4.13), (0.46, 4.2), (0.4, 4.22)], CREAM, "trim")
    for c, s in spots:
        h.span((c * 0.3 - 0.022, c * 0.3 + 0.022), (4.2, 4.46), (s * 0.3 - 0.022, s * 0.3 + 0.022), white, drop="tb")
    h.lathe((0.0, 4.2, 0.0), [(0.25, 0.0), (0.25, 0.26)], "ffffff", slot=GLOW, sides=8, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.lamp(0.0, 2.5, 0.0, 1.3)
    ring([(0.42, 4.45), (0.42, 4.5), (0.3, 4.6), (0.16, 4.74), (0.0, 4.9)], "4f9272", "metal")
    h.lathe((0.0, 4.86, 0.0), [(0.03, 0.0), (0.075, 0.07), (0.03, 0.14), (0.05, 0.18), (0.0, 0.32)], BRASS, "metal", sides=8)
    h.rod((0.0, 3.6, 0.0), (0.0, 2.72, 0.0), 0.01, IRON, "metal", sides=4)       # a lamp hangs under it
    h.lathe((0.0, 2.44, 0.0), [(0.05, 0.0), (0.1, 0.24)], "ffffff", slot=GLOW, sides=6, uv=lambda _f, _l: pane_uv("hall", 0.5, 0.34))
    h.lathe((0.0, 2.68, 0.0), [(0.14, 0.0), (0.03, 0.12), (0.0, 0.14)], IRON, "metal", sides=6, soft=20)
    # ---- what the band left: a chair with a fiddle and a banjo, two music stands
    fl = 0.505
    h.span((-0.03, 0.43), (fl + 0.4, fl + 0.45), (-0.53, -0.07), CEDAR, "grain", bevel=0.012)
    for sx in (0.02, 0.38):
        for sz in (-0.48, -0.12):
            h.rod((sx, fl, sz), (sx, fl + (0.98 if sz < -0.3 else 0.4), sz - (0.06 if sz < -0.3 else 0.0)), 0.02, CEDAR_DARK, "grain", square=True)
    for u in (0.6, 0.76, 0.92):
        h.span((0.0, 0.4), (fl + u - 0.05, fl + u + 0.04), (-0.55, -0.52), CEDAR, "grain")
    with h.moved(0.14, fl + 0.46, -0.3), h.turned(20):                   # the fiddle
        h.ball((0.0, 0.035, 0.09), 0.095, "b8602f", "trim", sides=8, squash=(1.0, 0.36, 1.0))
        h.ball((0.0, 0.035, -0.04), 0.075, "b8602f", "trim", sides=8, squash=(1.0, 0.4, 1.0))
        h.rod((0.0, 0.055, -0.08), (0.0, 0.07, -0.32), 0.014, "2f241e", "grain", square=True)
    with h.moved(0.55, fl + 0.02, -0.16), h.tilted(12, (0, 0, 0)), h.tilted(10, (0, 0, 0), "z"):     # the banjo, against the chair
        h.lathe((0.0, 0.17, 0.0), [(0.17, 0.0), (0.17, 0.05), (0.15, 0.055), (0.0, 0.055)], "fff6e2", "plaster", sides=14, axis="south", soft=30)
        h.rod((0.0, 0.32, 0.03), (0.0, 0.92, 0.03), 0.02, CEDAR_DARK, "grain", square=True)
    for sx in (-0.62, 0.72):
        h.rod((sx, fl, 0.5), (sx, fl + 0.95, 0.5), 0.013, IRON, "metal", sides=5)
        for a in range(3):
            h.rod((sx, fl + 0.16, 0.5), (sx + 0.17 * math.cos(a * 2.1 + 0.5), fl + 0.01, 0.5 + 0.17 * math.sin(a * 2.1 + 0.5)), 0.01, IRON, "metal", sides=4)
        with h.moved(sx, fl + 0.95, 0.5), h.tilted(22, (0, 0, 0)):
            h.span((-0.21, 0.21), (0.0, 0.3), (-0.012, 0.0), IRON, "metal")
            h.span((-0.18, -0.005), (0.03, 0.27), (0.0, 0.006), "fffaf0", "plain", drop="n")
            h.span((0.005, 0.18), (0.03, 0.27), (0.0, 0.006), "fffaf0", "plain", drop="n")
    # ---- the hand-painted board by the steps
    with h.moved(1.88, 0.0, 0.92), h.turned(30.0):
        for sx in (-0.42, 0.42):
            h.span((sx - 0.035, sx + 0.035), (0.0, 1.12), (-0.05, 0.0), CEDAR_DARK, "grain", bevel=0.01, drop="b")
        h.span((-0.54, 0.54), (0.5, 1.06), (0.0, 0.05), "f7d765", "grain", bevel=0.014)
        h.words("Bridge", (0.0, 0.9, 0.05), 0.24, "a8402c", 0.9)
        h.words("Days", (0.0, 0.66, 0.05), 0.24, "2f6796", 0.9)
    # ---- roses up two posts, flowers round the foot
    for k in (2, 4):
        c, s = spots[k]
        x, z = c * (post + 0.06), s * (post + 0.06)
        facing = 90.0 - math.degrees(math.atan2(s, c))
        h.vine([(x, 0.5, z), (x, 1.2, z), (x, 2.0, z), (x * 0.99, 2.75, z * 0.99)], ("rose", "bush", "rose", "ivy"), (0.36, 0.2), facing=facing, spread=0.08, out=0.03, gap=0.13)
    for k in range(n):
        if k == 7:
            continue
        with h.turned(turn[k]), h.moved(0.0, 0.0, 1.62 * math.cos(math.pi / n)):
            h.tufts((-0.5, 0.55), 0.06, along="x", way=1, kinds=("tuft", "lavender", "hosta", "daisy"), gap=0.24, size=(0.2, 0.34))
    return h, {"bandstand": [(0, "Bandstand")]}


BUILDERS = {"covered-bridge": covered_bridge, "bandstand": bandstand}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    for name, build in BUILDERS.items():
        if a.only and name not in a.only.split(","):
            continue
        fresh()
        h, files = build()
        first = os.path.join(a.out, next(iter(files)))
        light = h._bake(first + "-light.png", first + "-night.png", 8 if a.quick else 64, 512 if a.quick else 1024, True, True)
        owners = np.array(h.owners)
        for file, parts in files.items():
            path = os.path.join(a.out, file)
            if path != first:                                            # two halves of one thing share one bake
                for kind in ("-light.png", "-night.png"):
                    shutil.copyfile(first + kind, path + kind)
            obs = [h._mesh(title, owners == part, Vector(), light) for part, title in parts]
            drawn = sum(sum(len(f.vertices) - 2 for f in ob.data.polygons) for ob in obs)
            caster = shell_kit.shadow_caster(obs[0], 0.18 if drawn > 6000 else 0.24)
            bpy.ops.object.select_all(action="DESELECT")
            for ob in (*obs, caster):
                ob.select_set(True)
            bpy.context.view_layer.objects.active = obs[0]
            bpy.ops.export_scene.gltf(filepath=path + ".glb", export_format="GLB", use_selection=True, export_apply=True, export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                                      export_texcoords=True, export_normals=True)
            print("MARK %s tris=%d (shadow %d)" % (file, drawn, sum(len(f.vertices) - 2 for f in caster.data.polygons)))


if __name__ == "__main__":
    main()
