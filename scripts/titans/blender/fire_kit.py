"""Fire that burns out of a titan (docs/titan-bar.md): one mass of licks fused into a single skin, never separate petals.

The game draws the burning itself (assets/titans/look/look_toon_flame.gdshader, by the material's name M_BurningFire...): rising
noise cuts the edges into moving tongues, a pale heart, the paint's own colour, a deep rim, and at the root the coat's
colour, eaten into by the same noise, so there is no line where fur ends and fire begins.

    licks = [fk.Lick(root, way, 0.2, 0.09, bend=0.5, wave=0.15), ...]
    fire = fk.flame_mass("TailFire", licks, "Tail flame", 1500, heart=(end, (0.05, 0.05, 0.05), 0.0), coat=EMBER)
    fk.sink_under(body, fire)         # before bake_body: skin and fire never share a place
    k.flame_licks(sh, 2, ...)         # in shade(): the coat round the root already burns, in the same colours
"""

import math

import bmesh
import bpy
import titan_kit as k
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

FIRE = "M_BurningFire"  # the start of every fire's material name: LookToon gives it the flame shader
ORANGE = (0.95, 0.25, 0.006)
DEEP = (0.5, 0.03, 0.002)
HEART = (1.0, 0.62, 0.1)


class Lick:
    """One tongue of a fire, a flame's own shape: it swells low, draws in to a long point and snakes as it goes. From `root`
    out along `way`, climbing towards `rise` (`bend` of its length), swaying `wave` of its length to the side of its broad face."""

    def __init__(self, root, way, length: float, width: float, *, rise=(0, 0, 1), bend: float = 0.5, wave: float = 0.1, thick: float = 0.55, face=(0, -1, 0)):
        root, way, rise, face = Vector(root), Vector(way).normalized(), Vector(rise).normalized(), Vector(face).normalized()
        if way.cross(face).length < 0.2:  # it points along its own flat axis: lay it flat across the way it climbs
            face = rise if way.cross(rise).length > 0.2 else Vector((1, 0, 0))
        side = way.cross(face).normalized()
        steps = 18
        self.t = [i / steps for i in range(steps + 1)]
        self.at = [root + way * (length * t * (1.0 - 0.4 * bend * t)) + rise * (length * bend * t * t)
                   + side * (length * wave * math.sin(1.9 * math.pi * t) * (0.45 + 0.55 * t)) for t in self.t]
        self.r = [0.5 * width * 1.62 * (t + 0.16) ** 0.45 * (1.0 - t) ** 1.12 + 0.0024 for t in self.t]
        self.thick, self.face = thick, face

    def mesh(self, bm) -> None:
        """A closed tube, flattened across `face`."""
        rings = []
        for i, (p, r) in enumerate(zip(self.at, self.r)):
            along = (self.at[min(i + 1, len(self.at) - 1)] - self.at[max(i - 1, 0)]).normalized()
            thin = (self.face - along * self.face.dot(along)).normalized()
            wide = along.cross(thin)
            rings.append([bm.verts.new(p + wide * (math.cos(a) * r) + thin * (math.sin(a) * r * (self.thick + (1.0 - self.thick) * self.t[i])))
                          for a in (2 * math.pi * j / 12 for j in range(12))])
        for r0, r1 in zip(rings, rings[1:]):
            for j in range(12):
                bm.faces.new((r0[j], r0[(j + 1) % 12], r1[(j + 1) % 12], r1[j]))
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])

    def near(self, co: Vector) -> tuple:
        """(distance to its core over its radius there, how far up it: a little under 0 below its root) for a point."""
        best = (9.0, 0.0)
        for i in range(len(self.at) - 1):
            a, b = self.at[i], self.at[i + 1]
            u = (co - a).dot(b - a) / max((b - a).length_squared, 1e-9)
            u = min(1.6 if i == len(self.at) - 2 else 1.0, max(-6.0 if i == 0 else 0.0, u))
            d = (co - a.lerp(b, min(1.0, max(u, 0.0)))).length / max(self.r[i] + (self.r[i + 1] - self.r[i]) * min(1.0, max(u, 0.0)), 0.004)
            if d < best[0]:
                best = (d, self.t[i] + (self.t[i + 1] - self.t[i]) * u)
        return best


def drop_crumbs(bm) -> None:
    """Keeps only the biggest piece of a mesh: thinning out can break a crumb off a point."""
    left, pieces = set(bm.verts), []
    while left:
        piece, edge = set(), [left.pop()]
        while edge:
            v = edge.pop()
            piece.add(v)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w in left:
                    left.discard(w)
                    edge.append(w)
        pieces.append(piece)
    pieces.sort(key=len)
    if len(pieces) > 1 and len(pieces[-2]) > 12:
        raise RuntimeError(f"flame_mass: a lick of {len(pieces[-2])} points stands clear of its fire: move its root into the heart")
    bmesh.ops.delete(bm, geom=[v for piece in pieces[:-1] for v in piece], context="VERTS")


def flame_mass(name: str, licks: list, label: str, tris: int, heart: tuple, *, coat: tuple, fire: tuple = ORANGE,
               deep: tuple = DEEP, hot: tuple = HEART, kind: str = "", voxel: float = 0.0, group: str = "Flames") -> list:
    """One fire: its licks fused into a single skin, lapping out of one round body with deep notches between them.
    `heart`: (centre, half sizes, turn about z in degrees) of that body, which swallows the end of the ear, tail or
    mane it burns on. `coat` is the fur's colour there (linear), `fire` the flames', `deep` what lies between two licks and
    `hot` the pale middle; a second colour of fire on one titan needs a `kind` ("Blue") of its own. `voxel` is how fine
    it is fused (m; 0.07 of the narrowest lick when 0). At 1,200 to 1,800 `tris` a fire has room for 5 to 9 licks. Returns [the part]."""
    bm = k.ellipsoid(Vector(heart[0]), Vector(heart[1]), (24, 14), Matrix.Rotation(math.radians(heart[2]), 3, "Z"))
    for lick in licks:
        lick.mesh(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name + "Sculpt")
    bm.to_mesh(me)
    bm.free()
    ob = k.link(name + "Sculpt", me)
    widths = sorted(max(lick.r) * 2.0 for lick in licks)
    rm = ob.modifiers.new("Remesh", "REMESH")
    rm.mode, rm.voxel_size = "VOXEL", voxel or widths[0] * 0.07
    sm = ob.modifiers.new("Smooth", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 3
    k.bake_modifiers(ob)
    k.decimate(ob, tris)
    k.iron_folds(ob, limit=-0.1)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    sculpt = ob.data
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(sculpt)
    drop_crumbs(bm)
    wide = widths[len(widths) // 2]
    coat, fire, deep = Vector(coat), Vector(fire), Vector(deep)
    colours, uvs = {}, {}
    low, high = (pick(v.co.z for v in bm.verts) for pick in (min, max))
    for v in bm.verts:
        near = sorted((lick.near(v.co) for lick in licks), key=lambda got: got[0])
        weights = [math.exp(-5.0 * (d - near[0][0])) for d, _ in near]
        t = sum(w * got[1] for w, got in zip(weights, near)) / sum(weights)
        notch = weights[1] ** 1.5 if len(near) > 1 else 0.0
        c = coat.lerp(fire, k.smoothstep(-0.05, 0.22, t))
        colours[v] = tuple(c.lerp(deep, notch * k.smoothstep(0.05, 0.25, t) * 0.75))
        off = v.co - Vector(heart[0])
        round_ = 0.05 + 0.9 * (0.5 + math.atan2(off.y, off.x) / (2.0 * math.pi))
        # For the shader: u's whole part is how wide a lick is, in half centimetres (the rest only gives the faces room), v how far up it
        # this is (and a little of the height, or every face of the round body would lie on one line).
        uvs[v] = (max(1, round(wide * 200.0)) + round_,
                  0.96 * min(1.0, max(0.0, 0.12 + 0.88 * t)) + 0.04 * (v.co.z - low) / max(high - low, 1e-6))
    return [k.part(name, bm, k._made_material(FIRE + kind, (tuple(hot), 0.7, 0.0, 1.0)), smooth=True, label=label, group=group,
                  colours=colours, uvs=uvs)]


def sink_under(body: bpy.types.Object, flames: list) -> None:
    """Draws the skin in where a flame lies on it, so the two never share a place (they would flicker, or cut each other in shards). Keep the
    relief (its `where`) at 0 under a fire, or it lifts the skin back up."""
    fires = []
    for part in flames:
        bm = bmesh.new()
        bm.from_mesh(part.data)
        fires.append(BVHTree.FromBMesh(bm))
        bm.free()
    moves = {}
    for v in body.data.vertices:
        for fire in fires:
            hit, _, _, far = fire.ray_cast(v.co - v.normal * 0.016, v.normal, 0.032)
            if hit is not None:  # the fire's skin is up to 16 mm over the vertex, or up to 16 mm under it
                moves[v.index] = max(moves.get(v.index, 0.0), min(0.021, 0.032 - far) * k.smoothstep(0.0, 0.004, far))
    for _ in range(2):  # and the skin round it goes along, or the triangle between a sunk point and one that stayed cuts through the fire
        wider = dict(moves)
        for edge in body.data.edges:
            for a, b in (edge.vertices, reversed(edge.vertices)):
                wider[b] = max(wider.get(b, 0.0), 0.7 * moves.get(a, 0.0))
        moves = wider
    normals = {index: body.data.vertices[index].normal.copy() for index in moves}
    for index, move in moves.items():
        body.data.vertices[index].co -= normals[index] * move
    body.data.update()
