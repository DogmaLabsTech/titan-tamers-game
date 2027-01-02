"""The Titan Daycare's house, as assets/story/buildings/daycare/outside.glb with its baked light: a sunny yellow cottage with a
friendly titan's face. Two round windows with sleepy lids are its eyes, the striped awning over the door is its mouth, two ears
stand on its blue roof and two big stone paws lie either side of the step.

Run from the repo root (headless Blender, or bpy as a package):
  python3 scripts/daycare/blender/build_daycare_house.py --out assets/story/buildings/daycare [--quick]

Painted as the towns' houses are (scripts/story/blender/house_kit.py). Its origin is its footprint's middle
on the ground, its door faces +z; Shellport's place.gd turns it so that the door looks at the bridge landing (STONES, the
stepping stones to the road, are laid for that spot). "Door" is a mesh along +x from its hinge, a dark hall behind it.
"""
import argparse
import math
import os
import sys

import bpy  # noqa: F401  (first: as a package it brings bmesh)
import bmesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "assets", "story", "places", "shellport", "blender"))
sys.path.insert(0, os.path.join(ROOT, "scripts", "story", "blender"))
from build_houses import cobbles, disc, face, footing  # noqa: E402
from build_hearth_houses import BRASS, lantern, pot  # noqa: E402
from house_kit import DOOR, GLOW, House, at, fresh, pane_uv, shade  # noqa: E402

FOOTPRINT = (4.2, 5.1, 5.0)         # x, height, z: building.json's
HX, BACK, FRONT, BASE = 1.8, -2.25, 1.75, 0.36
HALF = 0.55                         # the doorway's half width
LEAF = (2 * HALF - 0.044, 2.1)      # the door
DOOR_THICK, HALL = 0.075, 1.2
YELLOW, WHITE, BLUE, CORAL, PINK, STONE = "f9d071", "fdf8ec", "5b86c9", "ee6f57", "f7b7b2", "bcd2ea"
CREAM, NAVY = "fff3d6", "2f4470"
ROOF = [(0.0, 5.0), (0.9, 4.08), (1.55, 3.45), (2.08, 3.06)]
EYE_X, EYE_Y, EYE_R = 0.7, 3.42, 0.31
BUDGET = (3000, 14000)
## The stepping stones from the door to the road, [x, z, size], where the house stands in Shellport.
STONES = [(0.0, 2.95, 0.36), (-0.12, 3.62, 0.3), (-0.42, 4.25, 0.34), (-0.5, 4.95, 0.31), (-0.42, 5.66, 0.33), (-0.56, 6.34, 0.3),
          (-0.4, 7.02, 0.34), (-0.55, 7.72, 0.3), (-0.4, 8.42, 0.33)]


def paw(h: House, x: float, y: float, z: float, r: float, code: str, facing: str = "south", place: float = 0.0, lean: float = 0.0) -> None:
    """A paw print painted on a wall, or raised a hair: a pad and four toes."""
    with h._placed(x, z, facing):
        for a, u, s in ((0.0, -0.12, 0.62), (-0.62, 0.42, 0.27), (-0.23, 0.72, 0.29), (0.23, 0.72, 0.29), (0.62, 0.42, 0.27)):
            c, n = math.cos(lean), math.sin(lean)
            px, py = (a * c - u * n) * r, (a * n + u * c) * r
            pts = [(px + s * r * math.cos(math.tau * k / 12), y + py + s * r * (0.82 if s > 0.5 else 1.1) * math.sin(math.tau * k / 12)) for k in range(12)]
            h.plate(pts, place, place + 0.014, code, "plaster")


def ear(h: House, side: int) -> None:
    """One ear on the roof's front, blue as the roof, pink inside."""
    def outline(k: float) -> list:
        pts = [(-0.31, 0.13), (-0.3, 0.42), (-0.17, 0.72), (0.02, 0.86), (0.16, 0.76), (0.28, 0.42), (0.34, 0.02), (0.33, -0.46)]      # it stands on the slope
        return [(side * (0.02 + (x - 0.02) * k + 1.04), 4.2 + 0.24 + (u - 0.24) * k) for x, u in pts]
    big, small = outline(1.0), outline(0.62)
    if side < 0:
        big, small = big[::-1], small[::-1]
    h.plate(big, FRONT - 0.1, FRONT + 0.12, shade(BLUE, 1.02), "plaster", bevel=0.05, back=True)
    h.plate(small, FRONT + 0.11, FRONT + 0.135, PINK, "plaster")


def eye(h: House, side: int) -> None:
    """A round lit window under a sleepy lid."""
    x = side * EYE_X
    h.round_window(x, FRONT, EYE_Y, EYE_R, "hall", frame=WHITE, sides=20)
    h.span((x - 0.014, x + 0.014), (EYE_Y - EYE_R, EYE_Y + 0.1), (FRONT + 0.02, FRONT + 0.05), WHITE, drop="ntb")
    r, cut = EYE_R + 0.1, 0.1
    a0 = math.asin(cut / r)
    lid = [(x + r * math.cos(a), EYE_Y + r * math.sin(a)) for a in [a0 + (math.pi - 2 * a0) * k / 12 for k in range(13)]]
    h.plate(lid, FRONT + 0.05, FRONT + 0.12, BLUE, "plaster", bevel=0.02)
    h.span((x - r + 0.02, x + r - 0.02), (EYE_Y + cut - 0.03, EYE_Y + cut + 0.02), (FRONT + 0.1, FRONT + 0.135), shade(BLUE, 0.8), "plaster", bevel=0.01, drop="n")


def awning(h: House) -> None:
    """The striped awning, scalloped along its edge: the mouth."""
    w, n = 1.12, 8
    y0, y1, z0, z1 = 2.6, 2.3, FRONT - 0.01, 2.44
    for k in range(n):
        a, b = -w + 2 * w * k / n, -w + 2 * w * (k + 1) / n
        code = CORAL if k % 2 else CREAM
        h.slab([(a, y1, z1), (b, y1, z1), (b, y0, z0), (a, y0, z0)], 0.03, code, "plaster")
        m, r = (a + b) / 2, (b - a) / 2
        pts = [(a, y1 + 0.03), (a, y1 - 0.05)] + [(m - r * math.cos(math.pi * j / 6), y1 - 0.05 - r * 0.95 * math.sin(math.pi * j / 6)) for j in range(1, 6)] + [(b, y1 - 0.05), (b, y1 + 0.03)]
        h.plate(pts, z1 - 0.012, z1 + 0.012, code, "plaster", back=True)
    for s in (-1, 1):
        x = s * (w - 0.03)
        h.rod((x, y1 + 0.02, z1 - 0.03), (x, 1.98, FRONT), 0.018, NAVY, "metal", sides=5)


def house() -> House:
    h = House("Daycare", seed=1230)
    footing(h, (-HX, HX), (BACK, FRONT), BASE, (-HALF - 0.12, HALF + 0.12), code=STONE)
    top = 3.24
    west = [(-1.2, 0.8, 1.25, 2.25, "cat"), (0.55, 0.8, 1.25, 2.25, "plant")]
    east = [(-0.35, 0.9, 1.25, 2.25, "books")]
    north = [(0.0, 1.0, 1.25, 2.25, "cafe")]

    def holes(items: list) -> list:
        return [(m - w / 2, m + w / 2, lo, hi) for m, w, lo, hi, _k in items]
    h.wall((-HX, HX), (BASE, top), (FRONT, 0), YELLOW, "siding", [(-HALF - 0.04, HALF + 0.04, BASE, 2.24)])
    h.wall((-HX, HX), (BASE, top), (BACK, 0), YELLOW, "siding", holes(north), facing="north")
    h.wall((HX, 0), (BASE, top), (BACK, FRONT), YELLOW, "siding", holes(east), facing="east")
    h.wall((-HX, 0), (BASE, top), (BACK, FRONT), YELLOW, "siding", holes(west), facing="west")
    gable = [(-HX, top - 0.02), (HX, top - 0.02), (1.55, 3.45), (0.9, 4.08), (0.0, 4.97), (-0.9, 4.08), (-1.55, 3.45)]
    face(h, gable, FRONT, "south", YELLOW, "scale", top)
    face(h, gable, BACK, "north", YELLOW, "scale", top)
    for sx in (-1, 1):                                                   # corner boards
        for sz, z in ((1, FRONT), (-1, BACK)):
            h.span(tuple(sorted((sx * (HX + 0.035), sx * (HX - 0.13)))), (BASE + 0.02, top), tuple(sorted((z + sz * 0.035, z - sz * 0.13))), WHITE, bevel=0.014, drop="tb")
    h.span((-HX, HX), (top - 0.1, top), (BACK - 0.04, BACK + 0.02), WHITE, bevel=0.012, drop="s")
    # ---- the roof: thick blue shingles, a bent white board along each gable
    run = (BACK - 0.3, FRONT + 0.34)
    for s in (-1, 1):
        h.slope(run, [(s * o, u) for o, u in ROOF], BLUE, "shingle", 0.12, along="z", under="e9d2a8", sag=0.03)
    h.ridge((run[0] - 0.02, run[1] + 0.02), 0.0, ROOF[0][1] + 0.17, shade(BLUE, 0.88), along="z", sag=0.03)
    h.fascia(ROOF, 0.16, FRONT + 0.27, FRONT + 0.35, WHITE, low=0.02)
    with h.turned(180.0):
        h.fascia(ROOF, 0.16, -BACK + 0.23, -BACK + 0.31, WHITE, low=0.02)
    # ---- the face
    for s in (-1, 1):
        eye(h, s)
        ear(h, s)
    nose = [(0.15 * math.cos(a) * (1.0 + 0.25 * math.sin(a)), 3.12 + 0.105 * math.sin(a)) for a in [math.tau * k / 14 for k in range(14)]]
    h.plate(nose, FRONT, FRONT + 0.12, NAVY, "plaster", bevel=0.035)
    for s in (-1, 1):                                                    # rosy cheeks
        disc(h, s * 1.2, 3.0, FRONT - 0.005, 0.15, 0.03, PINK, sides=14)
    h.sign("Titan Daycare", (0.0, 2.78, FRONT), 2.3, 0.34, CREAM, NAVY, BLUE, deep=0.07, size=0.25)
    awning(h)
    # ---- the doorway
    for s in (-1, 1):
        h.span(tuple(sorted((s * HALF, s * (HALF + 0.13)))), (0.05, 2.3), (FRONT - 0.14, FRONT + 0.06), WHITE, bevel=0.014, drop="nt")
        lantern(h, s * 0.98, 1.72, FRONT, 1.1)
    h.span((-HALF - 0.13, HALF + 0.13), (2.16, 2.3), (FRONT - 0.14, FRONT + 0.06), WHITE, bevel=0.014, drop="n")
    h.hall(0.0, HALF, FRONT, HALL, 2.2, DOOR_THICK + 0.03)
    h.span((-0.95, 0.95), (0.0, 0.07), (FRONT - 0.02, 2.46), "e6dcc6", "plaster", bevel=0.02, drop="bn")
    h.span((-0.42, 0.42), (0.07, 0.085), (FRONT + 0.12, FRONT + 0.56), CORAL, "plaster", drop="b", bevel=0.006)
    h.words("Come in!", (0.0, 0.085, FRONT + 0.34), 0.19, CREAM, 0.72, facing="up")
    # ---- the paws either side of the step
    for s in (-1, 1):
        x = s * 1.38
        h.ball((x, 0.1, FRONT + 0.2), 0.36, shade(YELLOW, 1.0), "plaster", sides=12, squash=(1.0, 0.72, 1.2))
        for k in (-1, 0, 1):
            h.ball((x + 0.2 * k, 0.08, FRONT + 0.55 - 0.05 * abs(k)), 0.14, shade(YELLOW, 1.05), "plaster", sides=9, squash=(1.0, 0.95, 1.1))
            h.ball((x + 0.2 * k, 0.07, FRONT + 0.69 - 0.05 * abs(k)), 0.045, WHITE, "plaster", sides=6, squash=(1.0, 1.2, 1.0))
    # ---- the long side on the path: windows with flowers, paw prints walking along under them
    for m, w, lo, hi, kind in west:
        h.window(m, -HX, w, (lo, hi), kind, facing="west", frame=WHITE, head="cap", bars=(1, 1), shutters=BLUE, box="geranium", casing=0.08)
    for k, z in enumerate((-1.95, -0.33, -0.12, 1.28)):
        paw(h, z, 0.95 + 0.1 * (k % 2) if k in (0, 3) else (1.5, 2.0)[k - 1], -HX, 0.13, CORAL if k % 2 else BLUE, "west", 0.012, lean=(-0.3, 0.35, -0.25, 0.3)[k])
    for items, place, facing in ((east, HX, "east"), (north, BACK, "north")):
        for m, w, lo, hi, kind in items:
            h.window(m, place, w, (lo, hi), kind, facing=facing, frame=WHITE, head="cap", bars=(1, 1), shutters=BLUE if facing == "east" else "")
    h.round_window(0.0, BACK, 3.75, 0.28, "hall", facing="north", frame=WHITE)
    # ---- a chimney on the far side, a big ball and a ring to play with
    h.span((1.02, 1.42), (3.5, 5.0), (-1.6, -1.2), "e8a07e", "brick", bevel=0.02, drop="b")
    h.span((0.97, 1.47), (4.96, 5.08), (-1.65, -1.15), WHITE, "plaster", bevel=0.02)
    for a in (1.13, 1.31):
        h.lathe((a, 5.06, -1.4), [(0.07, 0.0), (0.06, 0.18), (0.075, 0.2)], CORAL, "plaster", sides=8)
    pot(h, -HX - 0.02 + 0.24, FRONT + 0.16, 0.0, 0.001, CORAL, "daisy") if False else None
    # ---- what grows on it
    for s in (-1, 1):
        h.tufts((BACK, FRONT - 0.1), s * (HX + 0.11), along="z", way=s * 0.4, kinds=("tuft", "daisy", "hosta", "lavender"), gap=0.22, size=(0.2, 0.32))
    h.tufts((-HX, HX), BACK - 0.11, along="x", way=-1, kinds=("tuft", "hosta", "fern"), gap=0.26, size=(0.16, 0.26))
    h.vine([(HX + 0.02, 0.1, FRONT - 0.3), (HX + 0.02, 1.2, FRONT - 0.35), (HX + 0.02, 2.4, FRONT - 0.2)], ("rose", "bush", "ivy"), (0.4, 0.22), facing=90, spread=0.12, out=0.02, gap=0.14, lift=0.01)
    cobbles(h, (BACK, FRONT - 0.2), -HX - 0.08, along="z", way=-0.4, gap=0.6)
    for x, z, r in STONES:                                               # flat on the ground: walked over
        n = 8
        pts = [(x + r * h.rng.uniform(0.85, 1.08) * math.cos(math.tau * k / n), z + 0.8 * r * h.rng.uniform(0.85, 1.08) * math.sin(math.tau * k / n)) for k in range(n)]
        bm = bmesh.new()
        low = [bm.verts.new(at(a * 1.0 + (a - x) * 0.08, 0.0, c + (c - z) * 0.08)) for a, c in pts]
        high = [bm.verts.new(at(a, 0.03, c)) for a, c in pts]
        bm.faces.new(high)
        for k in range(n):
            bm.faces.new((low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.normal_update()
        if bm.faces[:][0].normal.z < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        h.add(bm, h.rng.choice(["9ea8a6", "b0a284", "8f9ba3"]), "plaster", soft=20.0)
    # ---- the door: coral boards, a round window, a paw for a plate
    h.part = DOOR
    with h.moved(-LEAF[0] / 2, 0.005, FRONT - DOOR_THICK - 0.02):
        w, tall = LEAF
        t = DOOR_THICK
        h.span((0, w), (0, tall), (0, t - 0.02), shade(CORAL, 0.86), "trim", along=at(0, 1, 0))
        for k in range(5):
            h.span((w * k / 5 + 0.004, w * (k + 1) / 5 - 0.004), (0.0, tall), (t - 0.02, t), shade(CORAL, h.rng.uniform(0.94, 1.05)), "grain", bevel=0.006, drop="nb", along=at(0, 1, 0))
        with h.moved(w / 2, 0.0, 0.0):
            bm = bmesh.new()
            bm.faces.new([bm.verts.new(at(0.23 * math.cos(math.tau * k / 16), 1.52 + 0.23 * math.sin(math.tau * k / 16), t + 0.006)) for k in range(16)])
            bm.normal_update()
            bmesh.ops.triangulate(bm, faces=list(bm.faces))
            h.add(bm, "ffffff", slot=GLOW, uv=lambda _f, l: pane_uv("hall", 0.5 + l.vert.co.x / 0.23 * 0.4, 0.45 - (l.vert.co.z - 1.52) / 0.23 * 0.4))
            h.arch((0.0, 1.52), 0.21, 0.3, t, t + 0.03, WHITE, sides=16, start=0.0, end=2 * math.pi)
            paw(h, 0.0, 0.72, t, 0.2, CREAM)
        h.lathe((w - 0.09, 1.0, t), [(0.014, 0), (0.014, 0.03), (0.042, 0.045), (0.042, 0.065), (0.0, 0.08)], BRASS, "metal", sides=8, axis="south")
    h.part = 0
    return h


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--quick", action="store_true", help="a rough bake, to look at shapes")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    fresh()
    h = house()
    for q in h.points:
        q.z = max(q.z, -0.08)
    h.hold(FOOTPRINT[0] / 2 + 0.05, FOOTPRINT[2] / 2 + 0.05)
    lo, hi = h.bounds()
    print("HOUSE-BOUNDS daycare x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
    stray = {tuple(round(v, 2) for v in (q.x, q.z, -q.y)) for q in h.points if 0.12 < q.z < 1.7 and (abs(q.x) > FOOTPRINT[0] / 2 + 0.06 or abs(q.y) > FOOTPRINT[2] / 2 + 0.06)}
    total = h.export(a.out, "outside", (-LEAF[0] / 2, 0.005, FRONT - DOOR_THICK - 0.02), samples=8 if a.quick else 64, size=512 if a.quick else 1024)
    print("DAYCARE-HOUSE tris=%d" % total)
    if stray:
        raise SystemExit("build_daycare_house: it stands outside its footprint at %s" % sorted(stray)[:6])
    if not BUDGET[0] <= total <= BUDGET[1]:
        raise SystemExit("build_daycare_house: %d triangles, outside %s" % (total, BUDGET))


if __name__ == "__main__":
    main()
