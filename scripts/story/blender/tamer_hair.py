"""The tamer's hair for tamer_hero.py: separate locks laid over a plain cap.

- form() is one smooth shape round the head. Everything lies on it: the cap (CAP, a little under it, dark, seen only between
  the locks) and each lock's middle line.
- A lock (LOCKS) is a curved strip with a round back that narrows to a point. It is given by the places it passes: degrees
  round the head from the nose (positive: the kid's right, 180 the middle of the back) and height over the head's centre.
- Each point notes where it lies on its lock (ALONG, ACROSS, SEED: KidPainter paints strands, shine and edges with them) and
  which way the hair faces there (COMBED, for tamer_hero.shading_normals()).

Axes and measures as in tamer_body.py; the head still has the size of the shared measures here."""

import math

import bmesh
import bpy
from mathutils import Vector

from tamer_body import HEAD_CENTRE, ease

HX, HY, HZ = HEAD_CENTRE
MIDDLE = Vector((HX, HY - 0.018, HZ))
## The widest place's height over the head's centre, and how high the crown stands over that.
WIDEST = 0.050
CROWN = 0.119
## How much further back than sideways the hair bulges (metres), and how fast it closes in on the neck under its widest place.
BACK_OUT = 0.004
BACK_HANG = 0.16

## The bones that let the hair swing (tamer_hair.gd moves them): what each hangs on, and where on form() it turns and where its
## tip is (degrees, metres; the head still small). The back is three chains of two, the sides and the fringe single ones.
SWINGS = {
    "hair_back.R": ("cap", (133, 0.092), (142, -0.014)),
    "hair_back": ("cap", (180, 0.092), (184, -0.014)),
    "hair_back.L": ("cap", (227, 0.092), (231, -0.014)),
    "hair_nape.R": ("hair_back.R", (142, -0.014), (150, -0.104)),
    "hair_nape": ("hair_back", (184, -0.014), (189, -0.116)),
    "hair_nape.L": ("hair_back.L", (231, -0.014), (237, -0.098)),
    "hair_side.R": ("cap", (80, 0.070), (92, -0.046)),
    "hair_side.L": ("cap", (278, 0.070), (272, -0.050)),
    "hair_fringe.R": ("cap", (4, 0.085), (32, -0.006)),
    "hair_fringe.L": ("cap", (336, 0.072), (353, 0.016)),
}
## A lock goes with the chain that hangs under its tip: (degrees up to which, chain from the top down).
CHAINS = ((8, ("hair_fringe.L",)), (61, ("hair_fringe.R",)), (113, ("hair_side.R",)), (161, ("hair_back.R", "hair_nape.R")),
          (207, ("hair_back", "hair_nape")), (256, ("hair_back.L", "hair_nape.L")), (320, ("hair_side.L",)), (360, ("hair_fringe.L",)))
## A lock bends over this much of its height (metres) about each turning point; the stiffest lock goes this much of the way.
BENDS = 0.055
STIFFEST = 0.62
## The locks at the back swing freely from behind the ears on, and not at all beside them (degrees from the front, either side).
BY_EAR = (116.0, 140.0)

COMBED = "combed"
ALONG = "lock_along"
ACROSS = "lock_across"
SEED = "lock_seed"

## The cap's lower edge: (degrees, metres), the same on both sides; and how far it lies under the locks.
CAP_EDGE = [(0, 0.040), (40, 0.032), (58, 0.012), (84, 0.006), (100, 0.004), (112, -0.060), (180, -0.078)]
CAP_UNDER = 0.004
CAP_NET = (26, 6)

## A lock's cross-section: places across it (-1 to 1); its rows from root to tip (shares of its length: closer together where
## the head bends most and where the tip rounds off), and from which one on it has an underside (before that it lies on the hair
## under it); the height of its round back; how deep its underside lies in the hair.
SECTION = (-1.0, -0.55, 0.0, 0.55, 1.0)
ROWS = (0.0, 0.08, 0.20, 0.35, 0.51, 0.67, 0.81, 0.91, 0.97)
OPEN_UNTIL = 5
## The locks that start here (degrees) stand out against the sky over the parting: they have all of their underside.
SEEN_UNDER = (245, 330)
RIDGE = 0.0075
## A lock whose half width is less than this lies over others: it starts from a point.
THIN = 0.012
UNDER = 0.0050

## Every lock: the places it passes (degrees, metres), half its width, how far it lies over the form, how far its tip lifts.
LOCKS = [
    # The nape, uneven; the ends turn to the kid's left, some of them out.
    ([(112, 0.050), (116, -0.026), (125, -0.090)], 0.0190, 0.000, 0.004),
    ([(119, 0.070), (121, -0.010), (130, -0.098)], 0.0215, 0.000, 0.010),
    ([(134, 0.080), (137, -0.018), (149, -0.112)], 0.0195, 0.001, 0.006),
    ([(150, 0.080), (153, -0.022), (164, -0.122)], 0.0235, 0.000, 0.012),
    ([(168, 0.080), (171, -0.020), (184, -0.110)], 0.0205, 0.001, 0.005),
    ([(184, 0.080), (187, -0.022), (199, -0.124)], 0.0235, 0.000, 0.012),
    ([(201, 0.080), (204, -0.020), (216, -0.106)], 0.0205, 0.001, 0.006),
    ([(217, 0.080), (220, -0.020), (231, -0.112)], 0.0220, 0.000, 0.012),
    ([(232, 0.075), (234, -0.014), (243, -0.088)], 0.0200, 0.001, 0.007),
    ([(245, 0.065), (247, -0.018), (246, -0.092)], 0.0200, 0.000, 0.004),
    # From the whorl round and down over the nape: broad and narrow ones, long and short, all turning to the kid's left.
    ([(95, 0.165), (113, 0.084), (127, -0.046)], 0.0260, 0.003, 0.006),
    ([(116, 0.167), (136, 0.088), (153, -0.016)], 0.0330, 0.006, 0.008),
    ([(141, 0.168), (160, 0.076), (177, -0.070)], 0.0235, 0.003, 0.008),
    ([(166, 0.168), (184, 0.090), (202, -0.026)], 0.0340, 0.006, 0.009),
    ([(194, 0.167), (208, 0.076), (222, -0.074)], 0.0245, 0.003, 0.008),
    ([(221, 0.166), (231, 0.084), (243, -0.034)], 0.0310, 0.005, 0.007),
    # The short top layer round the whorl.
    ([(126, 0.1685), (148, 0.122), (170, 0.036)], 0.0230, 0.009, 0.006),
    ([(172, 0.1685), (194, 0.120), (214, 0.028)], 0.0250, 0.010, 0.007),
    # The kid's right side, from the parting over the top: in front of the ear and just over its top.
    ([(262, 0.163), (106, 0.108), (112, -0.020)], 0.0245, 0.002, 0.008),
    ([(276, 0.162), (88, 0.104), (103, -0.022)], 0.0225, 0.004, 0.009),
    ([(286, 0.160), (72, 0.100), (91, -0.064)], 0.0270, 0.002, 0.003),
    ([(294, 0.157), (54, 0.104), (73, -0.014)], 0.0220, 0.004, 0.003),
    # The kid's left side.
    ([(250, 0.163), (255, 0.070), (251, -0.026)], 0.0235, 0.002, 0.003),
    ([(266, 0.161), (269, 0.070), (264, -0.022)], 0.0225, 0.004, 0.003),
    ([(282, 0.155), (287, 0.060), (269, -0.070)], 0.0205, 0.002, 0.002),
    ([(298, 0.144), (299, 0.064), (284, -0.046)], 0.0200, 0.004, 0.003),
    # Left of the parting.
    ([(312, 0.128), (310, 0.062), (300, -0.036)], 0.0195, 0.003, 0.002),
    ([(320, 0.110), (318, 0.060), (315, -0.014)], 0.0180, 0.005, 0.002),
    # The fringe, from the parting across the forehead in one soft mass, each end turning along the sweep over the next
    # one's side: its edge falls to the outer corner of the right eye.
    ([(325, 0.106), (324, 0.052), (335, -0.004)], 0.0155, 0.004, 0.002),
    ([(326, 0.112), (332, 0.060), (357, 0.010)], 0.0200, 0.003, 0.001),
    ([(325, 0.123), (341, 0.062), (374, 0.005)], 0.0170, 0.005, 0.002),
    ([(323, 0.134), (349, 0.071), (377, 0.013)], 0.0225, 0.004, 0.001),
    ([(320, 0.143), (360, 0.076), (395, -0.007)], 0.0175, 0.005, 0.002),
    ([(315, 0.150), (370, 0.086), (399, -0.003)], 0.0220, 0.004, 0.001),
    ([(308, 0.155), (384, 0.092), (411, -0.022)], 0.0190, 0.005, 0.002),
    ([(301, 0.157), (399, 0.102), (418, -0.033)], 0.0215, 0.003, 0.002),
    # A few thin ones over the gaps.
    ([(330, 0.108), (333, 0.052), (345, 0.004)], 0.0095, 0.006, 0.002),
    ([(349, 0.140), (376, 0.062), (404, -0.014)], 0.0085, 0.007, 0.003),
]


def form(degrees: float, z: float, out: float = 0.0) -> Vector:
    """The point `out` metres over the smooth shape of the hair, `z` metres over the head's centre."""
    a = math.radians(degrees)
    side, face = math.sin(a), math.cos(a)
    front = ease((face - 0.38) / 0.35)
    r = 0.128 + BACK_OUT * min(0.0, face) ** 2 - 0.0085 * side ** 2 + front * (0.001 + 0.003 * ease((z - 0.025) / 0.080))
    # In against the forehead, clear of the lashes; close behind the ear lobes; hanging in towards the neck.
    r -= front * 0.011 * ease((0.033 - z) / 0.023)
    r -= 0.022 * ease((-z - 0.020) / 0.055) * math.exp(-((face + 0.21) / 0.23) ** 2)
    below = max(0.0, WIDEST - z)
    r -= BACK_HANG * below * min(0.0, face) ** 2 + (2.3 - 1.4 * min(0.0, face) ** 2) * below ** 2
    up = min(1.0, max(0.0, z - WIDEST) / CROWN)
    span = math.sqrt(1.0 - up ** 2)
    lie = Vector((side * r * span, face * r * span, z))
    way = Vector((side * span, face * span, up * r / CROWN)).normalized()
    return MIDDLE + lie + way * out


def drape(p: Vector, out: float) -> Vector:
    """The point of form() over `p`, seen from inside the head."""
    q = p - MIDDLE
    degrees, z = math.degrees(math.atan2(q.x, q.y)), q.z
    if z > WIDEST:
        wide = (form(degrees, WIDEST) - MIDDLE).xy.length
        z = WIDEST + (z - WIDEST) / math.hypot(q.xy.length / wide, (z - WIDEST) / CROWN)
    return form(degrees, min(z, WIDEST + 0.9999 * CROWN), out)


def facing(p: Vector) -> Vector:
    """Which way form() looks at `p`."""
    q = p - MIDDLE
    way = Vector((-q.y, q.x, 0.0)).normalized() * 0.004
    down = Vector((q.x, q.y, 0.0)).normalized() * 0.004 * ease((q.z - WIDEST) / 0.05) + Vector((0.0, 0.0, -0.004))
    n = (drape(p + down, 0.0) - drape(p - down, 0.0)).cross(drape(p + way, 0.0) - drape(p - way, 0.0)).normalized()
    return n if n.dot(q) > 0.0 else -n


def through(points: list[Vector], t: float) -> Vector:
    """The curve through three points."""
    a, b, c = points
    return a * (1.0 - t) * (1.0 - 2.0 * t) + b * 4.0 * t * (1.0 - t) + c * t * (2.0 * t - 1.0)


def width(t: float, root: float) -> float:
    """How wide a lock is along its length, as a share of its widest; `root`: at its root."""
    return (root + (1.0 - root) * ease(t / 0.35)) * (1.0 - max(0.0, (t - 0.42) / 0.58) ** 2.0) ** 0.75


def held_by(p: Vector, tip: float, seed: float) -> dict:
    """The bones that hold a lock's point `p`: `tip` is where its lock ends (degrees)."""
    turn = abs(math.degrees(math.atan2(p.x - HX, p.y - HY)))
    behind = ease((turn - BY_EAR[0]) / (BY_EAR[1] - BY_EAR[0]))
    chain = next(bones for upto, bones in CHAINS if tip % 360.0 <= upto)
    held = {"head": 1.0}
    loose = (STIFFEST + (1.0 - STIFFEST) * seed) * (behind if "nape" in chain[-1] else 1.0)
    above = "head"
    for bone in chain:
        share = ease((SWINGS[bone][1][1] + BENDS * 0.5 - (p.z - HZ)) / BENDS) * (loose if above == "head" else 1.0)
        held[bone] = held[above] * share
        held[above] -= held[bone]
        above = bone
    return {bone: share for bone, share in held.items() if share > 0.001}


class Hair:
    """The mesh as it grows, with the notes of each of its points."""

    def __init__(self) -> None:
        self.bm = bmesh.new()
        self.combed: list[Vector] = []
        self.lies: list[tuple[float, float, float]] = []
        self.held: list[dict] = []

    def vert(self, p: Vector, normal: Vector, along: float, across: float, seed: float, held: dict | None = None) -> bmesh.types.BMVert:
        self.combed.append(normal)
        self.lies.append((along, across, seed))
        self.held.append(held or {"head": 1.0})
        return self.bm.verts.new(p)

    def cap(self) -> None:
        around, rows = CAP_NET
        top = self.vert(form(0.0, WIDEST + CROWN, -CAP_UNDER), Vector((0, 0, 1)), 0.0, 1.0, 0.0)
        before = None
        for j in range(1, rows + 2):
            ring = []
            for k in range(around):
                degrees = 360.0 * k / around
                turn = min(degrees, 360.0 - degrees)
                edge = next(low + (high - low) * (turn - a) / (b - a) for (a, low), (b, high) in zip(CAP_EDGE, CAP_EDGE[1:]) if turn <= b)
                t = min(1.0, j / rows)
                # Even steps over the dome, then down to the edge; the last ring turns in under it.
                z = WIDEST + CROWN * math.cos(math.pi * t) if t <= 0.5 else WIDEST + (edge - WIDEST) * (2.0 * t - 1.0)
                p = form(degrees, z, -CAP_UNDER if j <= rows else -CAP_UNDER - 0.016)
                # Dark on top, where it shows in the parting; strands further down, where it shows between two locks by the ear.
                across = 1.0 if t < 0.7 else 0.6 if k % 2 else -0.6
                ring.append(self.vert(p, facing(p), t, across, 0.0))
            for k in range(around):
                if before is None:
                    self.bm.faces.new((top, ring[k], ring[(k + 1) % around]))
                else:
                    self.bm.faces.new((before[k], ring[k], ring[(k + 1) % around], before[(k + 1) % around]))
            before = ring

    def lock(self, seed: float, places: list[tuple[float, float]], half: float, over: float, lift: float) -> None:
        points = [form(*place) for place in places]
        end = places[2][0]
        whole = SEEN_UNDER[0] <= places[0][0] % 360 <= SEEN_UNDER[1]
        before = None
        for i, t in enumerate(ROWS):
            at = drape(through(points, t), 0.0)
            along = (drape(through(points, t + 0.02), 0.0) - drape(through(points, max(0.0, t - 0.02)), 0.0)).normalized()
            normal = facing(at)
            aside = along.cross(normal).normalized()
            size = half * width(t, 0.5 if half > THIN else 0.08)
            rooted = ease(t / 0.22)  # it grows out of the hair under it
            rise = over * rooted - UNDER * (1.0 - rooted) + lift * t * t
            ridge = RIDGE * min(1.0, size / 0.012) * (0.3 + 0.7 * rooted)
            ring = []
            for u in SECTION:
                p = drape(at + aside * size * u, rise + ridge * (1.0 - u * u) - 0.0015 * abs(u))
                ring.append(self.vert(p, (normal + aside * 0.75 * u).normalized(), t, u, seed, held_by(p, end, seed)))
            ring.append(self.vert(drape(at, rise - UNDER * (1.0 - 0.6 * t)), -normal, t, 1.0, seed, held_by(at, end, seed)))
            count = len(ring)
            if before is not None:
                for k in range(count if whole or i >= OPEN_UNTIL else count - 2):
                    self.bm.faces.new((before[k], before[(k + 1) % count], ring[(k + 1) % count], ring[k]))
            before = ring
        tip = self.vert(drape(points[2], over + lift), facing(points[2]), 1.0, 0.0, seed, held_by(points[2], end, seed))
        for k in range(len(before)):
            self.bm.faces.new((before[k], before[(k + 1) % len(before)], tip))


def build(colour: bpy.types.Material) -> bpy.types.Object:
    """The hair as one weighted object."""
    grown = Hair()
    grown.cap()
    for i, lock in enumerate(LOCKS):
        grown.lock((i * 0.618034) % 1.0 + 0.01, *lock)  # evenly spread numbers, no two locks alike
    bmesh.ops.recalc_face_normals(grown.bm, faces=grown.bm.faces)
    me = bpy.data.meshes.new("hair")
    grown.bm.to_mesh(me)
    grown.bm.free()
    me.materials.append(colour)
    for poly in me.polygons:
        poly.use_smooth = True
    me.attributes.new(COMBED, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [x for n in grown.combed for x in n])
    for i, name in enumerate((ALONG, ACROSS, SEED)):
        me.attributes.new(name, "FLOAT", "POINT").data.foreach_set("value", [lie[i] for lie in grown.lies])
    ob = bpy.data.objects.new("hair", me)
    bpy.context.scene.collection.objects.link(ob)
    for i, held in enumerate(grown.held):
        for bone, share in held.items():
            (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([i], share, "REPLACE")
    return ob
