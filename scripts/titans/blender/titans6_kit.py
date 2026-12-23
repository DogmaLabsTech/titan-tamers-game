"""Helpers for the seven titans that began as drawings: Rockcor, Diamond Head, Rock Ceen,
Cristal Lord, Dark Lord, Hacker Lord and Hackeen. Additions to titan_kit.py.
Front faces -Y, +X is the titan's own left.

- eye(...): titan_kit.cartoon_eye with fewer sides (white= adds an eye white, the iris and pupil then caps over it), for small eyes (Rockcor's and Rock Ceen's face
  buddies): at 3 cm wide the 24-sided iris is wasted triangles, and eight full eyes would take
  too much of a titan's triangle budget.
- line_on(...): a dark drawn line laid on the skin (a "v" smile, a scar, a stitch): a thin tube
  through points found by rays from inside the head.
- cross_eye(...): an "x" for a knocked-out eye (Rock Ceen's left buddy).
- moss(...): the moss paint shared by the stone titans (lumpy green domes in the normal map, lighter
  tips, darker gaps) over a region mask.
- hair_lock(...): a long tapering lock of hair or fur (Cristal Lord's wisps, Dark Lord's fur tufts):
  a flattened tube that thins to a point and can hang and curl; fullness= and wave= make a ribbon.
- open_mouth(...), on_ellipsoid(...), rotate_bm(...), spike(...), join_bms(...): an open mouth with a
  lip, a point on an ellipsoid, a turned mesh, a six-sided k.cone, several meshes in one.
- ClashGuard: keeps loose locks, spikes and blades from lying level with each other (z-fighting).
- lowest_skin(...), ground_soles(...): k.ground_soles that, when skin stays under the ground, first
  names the skin furthest under it and the bones holding it.
"""

import math
import re

import bmesh
import bpy
from mathutils import Matrix, Vector

import titan_kit as k


def eye(bvh, head, out, mats: dict, s: int, size: tuple, iris: str = "M_Iris", pupil: str = "M_Pupil",
        glint: str = "M_Glint", lid: str = "M_Dark", lid_width: float = 0.003, tag: str = "", sink: float = 0.006,
        sides: int = 12, label: str = "", group: str = "Eyes", lid_line: bool = True, white: str = "",
        iris_share: float = 0.8) -> list:
    """A small cartoon eye (iris, pupil, two catch lights, lid line) as titan_kit.cartoon_eye, with
    `sides` round the iris instead of 24. label defaults to "<Left|Right> eye". With `white` (a
    material) the eye gets a white of `size` and the iris shrinks to `iris_share` of it, standing
    1.5 mm proud of the white (a thin white rim round the iris, as Rockcor's card)."""
    loc, nrm = k.surface(bvh, head, out)
    rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    e = {"label": label or f"{k.side(s)} eye", "group": group, "smooth": True}
    sx_, sy_ = size
    lateral = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
    upward = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
    depth = sx_ * 0.45
    centre = loc - nrm * sink
    parts = []
    half = max(4, sides // 2)
    if white:
        parts.append(k.part(f"White{tag}{s}", k.ellipsoid(centre, Vector((sx_, sy_, depth)), (sides + 4, (sides + 4) // 2), rot),
                            mats[white], **e))
        wx, wy, wd, wc = sx_, sy_, depth, centre
        sx_, sy_ = sx_ * iris_share, sy_ * iris_share
        # the white's own axes (k.ellipsoid turns its x and y by `rot`), so the iris follows it exactly
        lateral, upward, nrm = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), rot @ Vector((0, 0, 1))

        def on_iris(a: float, b: float, lift: float) -> Vector:
            """On the iris: the white's surface, pushed out along its normal 1.5 mm (+ lift)."""
            u, v = a * iris_share, b * iris_share
            h = wd * math.sqrt(max(1e-4, 1.0 - u * u - v * v))
            n = (lateral * (u / wx) + upward * (v / wy) + nrm * (h / wd ** 2)).normalized()  # the ellipsoid's gradient
            return wc + lateral * (u * wx) + upward * (v * wy) + nrm * h + n * (0.0015 + lift)

        # the iris: a cap that follows the white 1.5 mm out all over, so no part of it lies within
        # 1 mm of the white (a smaller dome on a big eye crosses the white at a shallow angle: z-fighting)
        def cap(ra: float, rb: float, off_b: float, lift: float, n_sides: int, n_rings: int) -> bmesh.types.BMesh:
            bm = bmesh.new()
            pole = bm.verts.new(on_iris(0.0, off_b, lift))
            rings_ = []
            for j in range(1, n_rings + 1):
                r = j / n_rings
                rings_.append([bm.verts.new(on_iris(ra * r * math.cos(2 * math.pi * i / n_sides),
                                                    off_b + rb * r * math.sin(2 * math.pi * i / n_sides), lift))
                               for i in range(n_sides)])
            for i in range(n_sides):
                bm.faces.new((pole, rings_[0][i], rings_[0][(i + 1) % n_sides]))
            for j in range(n_rings - 1):
                r0, r1 = rings_[j], rings_[j + 1]
                for i in range(n_sides):
                    bm.faces.new((r0[i], r1[i], r1[(i + 1) % n_sides], r0[(i + 1) % n_sides]))
            return bm

        parts.append(k.part(f"Iris{tag}{s}", cap(1.0, 1.0, 0.0, 0.0, sides, half), mats[iris], **e))
        # the pupil likewise, 1.5 mm out from the iris
        parts.append(k.part(f"Pupil{tag}{s}", cap(0.56, 0.62, -0.05, 0.0015, max(8, sides - 2), max(4, half - 1)), mats[pupil], **e))
        depth = sx_ * 0.45
    else:
        def on_iris(a: float, b: float, lift: float) -> Vector:
            h = depth * math.sqrt(max(0.0, 1.0 - a * a - b * b))
            return centre + lateral * (a * sx_) + upward * (b * sy_) + nrm * (h + lift)

        parts.append(k.part(f"Iris{tag}{s}", k.ellipsoid(centre, Vector((sx_, sy_, depth)), (sides, half), rot), mats[iris], **e))
    pd = sx_ * 0.3
    if not white:
        parts.append(k.part(f"Pupil{tag}{s}", k.ellipsoid(on_iris(0.0, -0.05, 0.0018 - pd), Vector((sx_ * 0.56, sy_ * 0.62, pd)),
                                                         (max(8, sides - 2), max(4, half - 1)), rot), mats[pupil], **e))
    g1, g2 = sx_ * 0.3, sx_ * 0.14
    parts.append(k.part(f"Glint{tag}{s}", k.ellipsoid(on_iris(0.3, 0.38, 0.003 - g1 * 0.6 + (0.0015 if white else 0.0)), Vector((g1, g1, g1 * 0.6)), (8, 4), rot),
                        mats[glint], **e))
    parts.append(k.part(f"Glint2{tag}{s}", k.ellipsoid(on_iris(-0.32, -0.42, 0.003 - g2 * 0.6 + (0.0015 if white else 0.0)), Vector((g2, g2, g2 * 0.6)), (6, 3), rot),
                        mats[glint], **e))
    if lid_line:
        if white:
            sx_, sy_ = wx, wy
        line, radii = [], []
        for i in range(7):
            a = math.radians(160 - 140 * i / 6)
            outer = 0.5 + 0.5 * math.cos(a)
            r = lid_width * (0.6 + 0.8 * outer)
            hit, hn = k.surface(bvh, head, loc + (lateral * math.cos(a) * (sx_ + r * 1.6 + 0.0012) + upward * math.sin(a) * (sy_ + r * 1.6 + 0.0012)) - Vector(head))
            line.append(hit + hn * 0.001)  # about centred on the skin; 7 sides, so no facet lies level with it (z-fighting)
            radii.append(r)
        parts.append(k.part(f"Lid{tag}{s}", k.tube(line, radii, 7), mats[lid], **e))
    return parts


def line_on(bvh, inside, dirs: list, radius, mat, name: str, label: str, group: str = "", sides: int = 6) -> object:
    """A drawn line on the skin through the points where rays from `inside` along `dirs` leave it,
    centred on the skin (its sides cross it steeply: no z-fighting)."""
    pts = [k.surface(bvh, inside, d)[0] for d in dirs]
    return k.part(name, k.tube(pts, radius, sides), mat, smooth=True, label=label, group=group)


def cross_eye(bvh, inside, out, mat, size: float, radius: float, name: str, label: str, group: str = "Eyes") -> list:
    """An "x" eye: two short strokes crossing where a ray from `inside` towards `out` leaves the skin."""
    loc, nrm = k.surface(bvh, inside, out)
    lateral = (Vector((1, 0, 0)) - nrm * nrm.x).normalized()
    up = nrm.cross(lateral).normalized()
    if up.z < 0:
        up = -up
    parts = []
    for i, (a, b) in enumerate(((1, 1), (1, -1))):
        d0 = loc + (lateral * a + up * b) * size - Vector(inside)
        d1 = loc - (lateral * a + up * b) * size - Vector(inside)
        dirs = [d0.lerp(d1, t / 4) for t in range(5)]
        parts.append(line_on(bvh, inside, dirs, radius, mat, f"{name}{i}", label, group))
    return parts


def open_mouth(bvh, inside, out, mats: dict, width: float, height: float, label: str, tag: str = "",
               mouth: str = "M_Mouth", tongue_mat: str = "M_Tongue", lip: str = "M_Dark", lip_width: float = 0.0025,
               segs: int = 12, group: str = "") -> list:
    """A small open smile (titan_kit.open_smile with fewer sides, for a face buddy): a dark opening,
    a tongue standing a little proud of it in its lower half, and a lip line along the top."""
    loc, nrm = k.surface(bvh, inside, out)
    lateral = (Vector((1, 0, 0)) - nrm * nrm.x).normalized()
    up = nrm.cross(lateral).normalized()
    if up.z < 0:
        up = -up
    rot = k.frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    m = {"label": label, "group": group, "smooth": True}
    inside = Vector(inside)
    c, cn = k.surface(bvh, inside, loc - up * height * 0.35 - inside)
    parts = [k.part(f"Mouth{tag}", k.ellipsoid(c - cn * height * 0.45, Vector((width, height, height * 0.6)), (segs, segs // 2), rot),
                    mats[mouth], **m)]
    t, tn = k.surface(bvh, inside, loc - up * height * 0.75 - inside)
    parts.append(k.part(f"Tongue{tag}", k.ellipsoid(t - tn * height * 0.2, Vector((width * 0.55, height * 0.4, height * 0.45)),
                                                   (max(8, segs - 4), max(4, segs // 2 - 2)), rot), mats[tongue_mat], **m))
    line = []
    for i in range(9):
        a = -1.15 + 2.3 * i / 8
        target = loc + lateral * (a * width) + up * (height * 0.25 + 0.35 * height * max(0.0, abs(a) - 0.75) * 4)
        line.append(k.surface(bvh, inside, target - inside)[0])
    parts.append(k.part(f"Smile{tag}", k.tube(line, lip_width, 6), mats[lip], **m))
    return parts


def on_ellipsoid(centre, half, theta: float, phi: float, scale: float = 1.0) -> Vector:
    """A point on an ellipsoid: theta degrees round from the front (-Y, + towards +X), phi up."""
    t, p = math.radians(theta), math.radians(phi)
    c, h = Vector(centre), Vector(half)
    return c + Vector((h.x * math.cos(p) * math.sin(t), -h.y * math.cos(p) * math.cos(t), h.z * math.sin(p))) * scale


def moss(sh: k.Shader, mask: int, green: tuple, light: tuple, dark: tuple, size: float = 0.05, depth: float = 0.004) -> None:
    """Moss over the region of soft mask `mask`: deep green, lighter round tufts (domes of voronoi
    cells, as the card's cloud-shaped clumps), darker gaps between them, bumpy in the normal map."""
    w = sh.edge(mask, 0.12)
    sh.colour = sh.mix(sh.colour, green, w)
    sh.spots(w, size=size, radius=0.42, colour=light, amount=0.75)
    sh.scales(w, size=size * 0.9, dark=0.35, depth=depth, jitter=0.1, groove=0.16)
    sh.spots(w, size=size * 0.45, radius=0.25, colour=dark, amount=0.35, seed_scale=(1.3, 0.8, 1.1))
    sh.noise(w, size=size * 2.5, amount=0.12)


def hair_lock(root, direction, length: float, width: float, thin: float = 0.4, droop: float = 0.0,
              curl: Vector | None = None, steps: int = 7, sides: int = 6, flat: Vector | None = None,
              fullness: float = 0.0, wave: float = 0.0) -> bmesh.types.BMesh:
    """A tapering lock of hair or fur: a flattened tube from `root` along `direction`, `width` wide at
    the root (and `thin` times that across, along `flat`'s normal), ending in a point; it droops by
    `droop` of its length (towards -Z, growing with the square of the way along) and bends by `curl`
    (a vector in metres, reached at the tip). fullness 0 tapers it like a spike from the root; 1 keeps
    it wide most of the way, rounding off near the tip (a ribbon of hair, as Cristal Lord's card).
    wave (metres) ripples it sideways along its length."""
    d = Vector(direction).normalized()
    f = Vector(flat) if flat is not None else (Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0)))
    pts, radii = [], []
    for i in range(steps + 1):
        t = i / steps
        p = Vector(root) + d * (length * t) + Vector((0, 0, -droop * length * t * t))
        if curl is not None:
            p += Vector(curl) * (t ** 2)
        if wave:
            p += d.cross(f).normalized() * (wave * math.sin(t * math.pi * 2.0) * t)
        pts.append(p)
        spike = (1.0 - t) ** 0.8
        ribbon = max(0.0, 1.0 - t ** 3) ** 0.6
        radii.append(max(width * 0.5 * (spike * (1.0 - fullness) + ribbon * fullness), width * 0.02))
    bm = bmesh.new()
    rings = []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        tang = (b - a).normalized()
        side_ = tang.cross(f)
        if side_.length < 1e-4:
            side_ = tang.cross(Vector((1, 0, 0)))
        side_.normalize()
        across = tang.cross(side_).normalized()
        if i == len(pts) - 1:
            rings.append([bm.verts.new(p)])
            continue
        rings.append([bm.verts.new(p + side_ * (math.cos(2 * math.pi * j / sides) * radii[i])
                                   + across * (math.sin(2 * math.pi * j / sides) * radii[i] * thin)) for j in range(sides)])
    for i in range(len(rings) - 2):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(sides):
            bm.faces.new((r0[j], r0[(j + 1) % sides], r1[(j + 1) % sides], r1[j]))
    tip = rings[-1][0]
    for j in range(sides):
        bm.faces.new((rings[-2][j], rings[-2][(j + 1) % sides], tip))
    bm.faces.new(rings[0][::-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def rotate_bm(bm: bmesh.types.BMesh, axis: str, degrees: float, about: Vector) -> bmesh.types.BMesh:
    """Turns a bmesh about a point (in place) and returns it."""
    m = Matrix.Translation(about) @ Matrix.Rotation(math.radians(degrees), 4, axis) @ Matrix.Translation(-Vector(about))
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def spike(base, direction, length: float, radius: float, segs: int = 6) -> bmesh.types.BMesh:
    """A cone from `base` along `direction`: titan_kit.cone with six sides by default."""
    return k.cone(Vector(base), Vector(direction), length, radius, segs)


def join_bms(bms: list) -> bmesh.types.BMesh:
    """One bmesh from several (each freed)."""
    out = bmesh.new()
    for bm in bms:
        me = bpy.data.meshes.new("tmp")
        bm.to_mesh(me)
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
        bm.free()
    return out


def ground_soles(rig, body, clips: list, legs: list) -> dict:
    """k.ground_soles, and when it fails on skin under the ground, first prints lowest_skin (which bones
    hold that skin). Any other failure (a loop's legs not meeting at the seam) goes up as it is."""
    try:
        return k.ground_soles(rig, body, clips, legs)
    except RuntimeError as e:
        m = re.search(r"in '([^']+)' frame (\d+)", str(e))
        if m:
            print("LOWEST", lowest_skin(rig, body, m.group(1), int(m.group(2))))
        raise


def lowest_skin(rig, body, clip: str, frame: int, count: int = 5) -> list:
    """For tuning moves: the `count` lowest skin points of the posed body at `frame` of `clip`, each
    (posed z, rest position, its two strongest bones). Printed by a build when ground_soles fails."""
    import bpy
    rig.animation_data.action = bpy.data.actions[clip]
    bpy.context.scene.frame_set(frame)
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    posed = sorted(((body.matrix_world @ v.co).z, v.index) for v in me.vertices)[:count]
    ev.to_mesh_clear()
    names = {g.index: g.name for g in body.vertex_groups}
    out = []
    for z, i in posed:
        v = body.data.vertices[i]
        ws = sorted(((g.weight, names[g.group]) for g in v.groups), reverse=True)[:2]
        out.append((round(z, 4), tuple(round(c, 3) for c in v.co), [(n, round(w, 2)) for w, n in ws]))
    return out


class ClashGuard:
    """Keeps loose pieces (hair locks, fur, blades) from z-fighting: two overlapping
    faces closer than 1 mm and facing the same way flicker. accept(bm) says whether a new piece
    stays clear of every piece accepted before it, and remembers it if so; a caller re-rolls or drops
    a piece that clashes. It does not check pieces against the body's skin."""

    EPS = 0.001
    PARALLEL = 0.999

    def __init__(self):
        self.verts: list = []
        self.tris: list = []
        self.normals: list = []
        self.bvh = None

    @staticmethod
    def _faces(bm) -> tuple:
        bm2 = bm.copy()
        bmesh.ops.triangulate(bm2, faces=bm2.faces[:])
        verts = [v.co.copy() for v in bm2.verts]
        tris = [[v.index for v in f.verts] for f in bm2.faces]
        normals = [f.normal.copy() for f in bm2.faces]
        bm2.free()
        return verts, tris, normals

    def clashes(self, bm) -> bool:
        if self.bvh is None:
            return False
        verts, tris, normals = self._faces(bm)
        for t, n in zip(tris, normals):
            if n.length < 0.5:
                continue
            a, b, c = (verts[i] for i in t)
            cen = (a + b + c) / 3
            for p in (cen, cen.lerp(a, 0.6), cen.lerp(b, 0.6), cen.lerp(c, 0.6)):
                for _, _, j, _ in self.bvh.find_nearest_range(p, self.EPS):
                    if j is not None and abs(n.dot(self.normals[j])) >= self.PARALLEL:
                        return True
        return False

    def accept(self, bm) -> bool:
        from mathutils.bvhtree import BVHTree
        if self.clashes(bm):
            return False
        verts, tris, normals = self._faces(bm)
        base = len(self.verts)
        self.verts += verts
        self.tris += [[i + base for i in t] for t in tris]
        self.normals += normals
        self.bvh = BVHTree.FromPolygons(self.verts, self.tris, epsilon=0.0)
        return True
