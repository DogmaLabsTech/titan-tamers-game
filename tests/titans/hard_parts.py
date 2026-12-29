"""Checks that a titan's teeth and claws show, not buried in its skin: a tooth rooted on the wrong side
of a jaw stands inside it, a claw set too deep hides in its paw. Reads the GLB only (python3's
standard library: no Blender, no Godot).

  python3 tests/titans/hard_parts.py [<id> ...] [--dir <folder>]
      (default: every titan in CHECKS, from assets/titans/; --dir reads <folder>/<id>.glb instead)

A hard part is one connected piece of a material's mesh, in the rest pose (teeth and claws ride
their bones with the skin). The body skin is the closed M_Body mesh. Two rules, by how the part is
built:
  stands  a fang or a claw that sticks out of the skin: the farthest any of its corners and face
          centres lies outside the skin is at least STAND_OUT of the part's length (its longest
          corner-to-corner distance). One rooted on the wrong side of a jaw leaves only its base out.
  lies    a flat tooth laid on the face like a decal (Splashfin's grin, k.laughing_mouth): at least
          LIE_OUT of its surface (sampled evenly, weighted by area) is outside the skin.
Every part also touches the skin (its nearest corner within TOUCH of it, or inside: none floats);
where CHECKS gives a mouth box, every tooth's centre lies in it (a fang on top of the head stands
out of the skin, but not in the mouth); and the titan has exactly
the count of pieces CHECKS gives (a lost tooth, or an armour plate low enough to pass for a claw,
fails).
Prints an `ok` or `FAIL` line per part, then PASS or FAILED (exit 1). A usage error (an unknown
titan or flag, `--dir` with no folder) prints the usage and exits 2.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glb_stats  # noqa: E402  (found next to this script)

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STAND_OUT = 0.4  # buried teeth and claws measure 10 to 37 %; the committed ones 47 % (Tsunamaw's corner teeth) and up
LIE_OUT = 0.2  # Splashfin's grin teeth: 32 to 48 %
USAGE = "usage: python3 tests/titans/hard_parts.py [<id> ...] [--dir <folder>]"
TOUCH = 0.003  # m: the farthest a part's nearest corner may be from the skin
STEPS = 4  # each face is sampled on a grid of STEPS rows (the lies rule)
CELL = 0.03  # m: the grid the body's triangles are sorted into
# titan: [(what, material, rule, how many, the highest a piece may sit (glTF y, m) to count or None,
#          the mouth box (lowest and highest corner, glTF axes, m) its pieces' centres lie in or None)]
CHECKS = {
    "frostfang": [("tooth", "M_Tooth", "stands", 20, None, ((-0.17, 0.55, 0.52), (0.17, 0.80, 0.80))),
                  ("claw", "M_Ice", "stands", 12, 0.1, None)],  # M_Ice higher up is armour
    "tsunamaw": [("tooth", "M_Tooth", "stands", 18, None, ((-0.5, 1.4, 0.8), (0.5, 2.2, 1.45)))],  # teeth 1.5-2.0 high; the head's top is above 2.3
    "diamondknite": [("claw", "M_Claw", "stands", 12, 1.0, None)],  # higher up M_Claw is the visor's slot and the feather's edge
    "magmaw": [("tooth", "M_Fang", "stands", 9, None, ((-0.27, 1.02, 0.35), (0.27, 1.45, 0.72)))],
    "boulderback": [("nail", "M_Nail", "stands", 6, None, None)],
    "splashfin": [("tooth", "M_Tooth", "lies", 10, None, ((-0.1, 1.27, 0.36), (0.1, 1.42, 0.5)))],
    "voltjaw": [("tooth", "M_Tooth", "stands", 22, None, ((-0.28, 0.42, 0.72), (0.28, 0.86, 1.12))),
                ("claw", "M_Claw", "stands", 12, None, None)],
    "stormzilla": [("tooth", "M_Tooth", "stands", 10, None, ((-0.42, 0.82, 1.30), (0.42, 1.08, 1.60))),
                   ("claw", "M_Claw", "stands", 12, None, None)],
    "gnashor": [("tooth", "M_Tooth", "stands", 34, None, ((-0.3, 1.6, 0.2), (0.3, 2.45, 1.0))),
                ("claw", "M_Claw", "stands", 16, None, None)],
    "skarn": [("claw", "M_Claw", "stands", 8, None, None)],
    "crownadon": [("claw", "M_Claw", "stands", 14, None, None)],
    "drageen": [("claw", "M_Claw", "stands", 4, None, None)],
    "hackerlord": [("claw", "M_Black", "stands", 12, 0.1, None)],  # M_Black higher up is its spikes and whiskers
}
NUDGE = (0.0, 1.37e-6, 2.71e-6)  # m: rays start this far off a point, so none runs exactly along the mirror seam (x = 0)


def mesh_by_material(path: str) -> dict:
    """{material name: (positions [(x, y, z)], triangles [(i, j, k)])}, all primitives of a name merged."""
    doc, blob = glb_stats.read(path)
    out: dict = {}
    for mesh in doc.get("meshes", []):
        for prim in mesh["primitives"]:
            name = doc["materials"][prim["material"]]["name"] if "material" in prim else ""
            v = glb_stats.accessor(doc, blob, prim["attributes"]["POSITION"])
            idx = glb_stats.accessor(doc, blob, prim["indices"])
            pos, tris = out.setdefault(name, ([], []))
            base = len(pos)
            pos += [tuple(v[i:i + 3]) for i in range(0, len(v), 3)]
            tris += [(base + idx[i], base + idx[i + 1], base + idx[i + 2]) for i in range(0, len(idx), 3)]
    return out


def pieces(pos: list, tris: list) -> list:
    """The connected pieces of a mesh, corners welded by position (a flat-shaded part splits its
    corners per face): [(corners [(x, y, z)], triangles [((x, y, z) * 3)])]."""
    key = [tuple(round(c * 1e5) for c in p) for p in pos]
    parent: dict = {k: k for k in key}

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for t in tris:
        a = root(key[t[0]])
        for i in t[1:]:
            b = root(key[i])
            if a != b:
                parent[b] = a
    groups: dict = {}
    for t in tris:
        corners, faces = groups.setdefault(root(key[t[0]]), ({}, []))
        for i in t:
            corners[key[i]] = pos[i]
        faces.append(tuple(pos[i] for i in t))
    return [(list(c.values()), f) for c, f in groups.values()]


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def closest_on_triangle(p, a, b, c):
    """The point of triangle abc nearest p (Ericson, Real-Time Collision Detection 5.1.5)."""
    ab, ac, ap = sub(b, a), sub(c, a), sub(p, a)
    d1, d2 = dot(ab, ap), dot(ac, ap)
    if d1 <= 0 and d2 <= 0:
        return a
    bp = sub(p, b)
    d3, d4 = dot(ab, bp), dot(ac, bp)
    if d3 >= 0 and d4 <= d3:
        return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3)
        return (a[0] + ab[0] * v, a[1] + ab[1] * v, a[2] + ab[2] * v)
    cp = sub(p, c)
    d5, d6 = dot(ab, cp), dot(ac, cp)
    if d6 >= 0 and d5 <= d6:
        return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6)
        return (a[0] + ac[0] * w, a[1] + ac[1] * w, a[2] + ac[2] * w)
    va = d3 * d6 - d5 * d4
    if va <= 0 and d4 - d3 >= 0 and d5 - d6 >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        return (b[0] + (c[0] - b[0]) * w, b[1] + (c[1] - b[1]) * w, b[2] + (c[2] - b[2]) * w)
    denom = 1.0 / (va + vb + vc)
    v, w = vb * denom, vc * denom
    return (a[0] + ab[0] * v + ac[0] * w, a[1] + ab[1] * v + ac[1] * w, a[2] + ab[2] * v + ac[2] * w)


class Body:
    """The closed body skin, its triangles sorted into a grid for inside tests."""

    def __init__(self, pos: list, tris: list):
        self.tris = [(pos[a], pos[b], pos[c]) for a, b, c in tris]
        self.grid: dict = {}
        for n, t in enumerate(self.tris):
            lo = [math.floor(min(v[i] for v in t) / CELL) for i in range(3)]
            hi = [math.floor(max(v[i] for v in t) / CELL) for i in range(3)]
            for x in range(lo[0], hi[0] + 1):
                for y in range(lo[1], hi[1] + 1):
                    for z in range(lo[2], hi[2] + 1):
                        self.grid.setdefault((x, y, z), []).append(n)
        cells = list(self.grid)
        self.lo = [min(c[i] for c in cells) for i in range(3)]
        self.hi = [max(c[i] for c in cells) for i in range(3)]

    def _crossings(self, p, axis: int) -> int:
        """How many times a ray from p along +axis crosses the skin."""
        cell = [math.floor(p[i] / CELL) for i in range(3)]
        seen, hits = set(), 0
        d = [0.0, 0.0, 0.0]
        d[axis] = 1.0
        for step in range(cell[axis], self.hi[axis] + 1):
            cell[axis] = step
            for n in self.grid.get(tuple(cell), ()):
                if n in seen:
                    continue
                seen.add(n)
                a, b, c = self.tris[n]
                e1, e2 = sub(b, a), sub(c, a)
                h = cross(d, e2)
                det = dot(e1, h)
                if abs(det) < 1e-12:
                    continue
                s = sub(p, a)
                u = dot(s, h) / det
                if u < 0 or u > 1:
                    continue
                q = cross(s, e1)
                v = dot(d, q) / det
                if v < 0 or u + v > 1:
                    continue
                if dot(e2, q) / det > 0:
                    hits += 1
        return hits

    def inside(self, p) -> bool:
        """Inside the skin: most of three rays (along +x, +y, +z, from just off p: NUDGE) cross it
        an odd number of times."""
        votes = 0
        for axis in range(3):
            q = tuple(p[i] + NUDGE[(i - axis) % 3] for i in range(3))  # off p across the ray, never along it
            votes += self._crossings(q, axis) % 2
        return votes >= 2

    def distance(self, p) -> float:
        """The distance from p to the skin (searched outwards ring by ring of grid cells)."""
        cell = [math.floor(p[i] / CELL) for i in range(3)]
        best, ring, seen = math.inf, 0, set()
        reach = max(max(cell[i] - self.lo[i], self.hi[i] - cell[i]) for i in range(3))
        while ring <= reach and best > (ring - 1) * CELL:
            for x in range(cell[0] - ring, cell[0] + ring + 1):
                for y in range(cell[1] - ring, cell[1] + ring + 1):
                    for z in range(cell[2] - ring, cell[2] + ring + 1):
                        if max(abs(x - cell[0]), abs(y - cell[1]), abs(z - cell[2])) != ring:
                            continue
                        for n in self.grid.get((x, y, z), ()):
                            if n not in seen:
                                seen.add(n)
                                best = min(best, math.dist(p, closest_on_triangle(p, *self.tris[n])))
            ring += 1
        return best


def surface_points(f) -> list:
    """Points spread evenly over triangle f (a barycentric grid of STEPS rows, corners included)."""
    pts = []
    for i in range(STEPS + 1):
        for j in range(STEPS + 1 - i):
            u, v = i / STEPS, j / STEPS
            pts.append(tuple(f[0][c] * (1 - u - v) + f[1][c] * u + f[2][c] * v for c in range(3)))
    return pts


def stands(body: Body, corners: list, faces: list) -> tuple:
    """(share, words) of the stands rule: how far out of the skin, as a share of the part's length."""
    length = max(math.dist(a, b) for a in corners for b in corners)
    samples = corners + [tuple(sum(v[i] for v in f) / 3 for i in range(3)) for f in faces]
    out_by = max([body.distance(p) for p in samples if not body.inside(p)], default=0.0)
    share = out_by / length if length > 0 else 0.0
    return share, f"stands {out_by * 1000:.0f} mm out of the skin, {share:.0%} of its {length * 1000:.0f} mm (at least {STAND_OUT:.0%})"


def lies(body: Body, corners: list, faces: list) -> tuple:
    """(share, words) of the lies rule: the share of the part's surface outside the skin."""
    total = outside = 0.0
    for f in faces:
        area = math.dist((0, 0, 0), cross(sub(f[1], f[0]), sub(f[2], f[0]))) / 2
        points = surface_points(f)
        total += area
        outside += area * sum(not body.inside(p) for p in points) / len(points)
    share = outside / total if total > 0 else 0.0
    return share, f"{share:.0%} of its surface is outside the skin (at least {LIE_OUT:.0%})"


RULES = {"stands": (stands, STAND_OUT), "lies": (lies, LIE_OUT)}


def check_titan(tid: str, folder: str) -> list:
    """(ok, line) per hard part of one titan."""
    path = os.path.join(folder, f"{tid}.glb")
    if not os.path.exists(path):
        return [(False, f"{tid}: no {path}")]
    meshes = mesh_by_material(path)
    if "M_Body" not in meshes:
        return [(False, f"{tid}: no M_Body mesh in {path}")]
    body = Body(*meshes["M_Body"])
    out = []
    for what, material, rule, count, top, mouth in CHECKS[tid]:
        if material not in meshes:
            out.append((False, f"{tid}: no {material} mesh (its {what}s)"))
            continue
        found = [pc for pc in pieces(*meshes[material]) if top is None or max(v[1] for v in pc[0]) <= top]
        out.append((len(found) == count, f"{tid}: {len(found)} {what} pieces in {material} (want {count})"))
        measure, least = RULES[rule]
        for n, (corners, faces) in enumerate(sorted(found, key=lambda pc: tuple(round(c, 3) for c in min(pc[0])))):
            share, words = measure(body, corners, faces)
            centre = tuple(round(sum(v[i] for v in corners) / len(corners), 3) for i in range(3))
            gap = min(0.0 if body.inside(c) else body.distance(c) for c in corners)
            ok = share >= least and gap <= TOUCH
            if gap > TOUCH:
                words += f"; floats {gap * 1000:.0f} mm off the skin (at most {TOUCH * 1000:.0f})"
            if mouth is not None and not all(mouth[0][i] <= centre[i] <= mouth[1][i] for i in range(3)):
                ok = False
                words += f"; outside the mouth box {mouth}"
            out.append((ok, f"{tid} {what} {n} at {centre}: {words}"))
    return out


def main(argv: list) -> int:
    folder = os.path.join(REPO, "assets", "titans")
    if "--dir" in argv:
        at = argv.index("--dir")
        if at + 1 >= len(argv):
            print(USAGE)
            return 2
        folder = argv[at + 1]
        argv = argv[:at] + argv[at + 2:]
    flags = [x for x in argv if x.startswith("-")]
    if flags:
        print(f"unknown {' '.join(flags)}\n{USAGE}")
        return 2
    ids = argv
    bad = [i for i in ids if i not in CHECKS]
    if bad:
        print(f"no hard parts listed for {bad} (CHECKS: {sorted(CHECKS)})\n{USAGE}")
        return 2
    fails = 0
    for tid in ids or sorted(CHECKS):
        for ok, line in check_titan(tid, folder):
            print(("ok   " if ok else "FAIL ") + line)
            fails += not ok
    print("PASS" if fails == 0 else f"FAILED ({fails})")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
