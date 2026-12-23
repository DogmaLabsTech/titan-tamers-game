"""Builds Stormzilla (the storm-cloud kaiju, Voltjaw's next stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_stormzilla.py -- \
      --out assets/titans/stormzilla.glb --blend-dir <scratch folder>
The shared steps are in titan_kit.py, the storm parts in storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a huge, heavy, crouching kaiju of storm-cloud purple: its back heaped with lumpy
cloud puffs, a crown of tall jagged yellow spikes down its spine and onto its short thick tail,
lightning crackling between the spikes and running in glowing cracks over its skin; a big broad
head with glowing yellow eyes under a scowling brow and a wide toothy grin; a paler lavender belly
in plates; thick pillar legs with pale claws and yellow spikes on the forearms and shins.
About 2.44 m tall to its spike tips (Voltjaw, the stage before, is 1.61 m at rest); front faces -Y.
14936 triangles, 64 under the 15000 cap: lower TRI_BUDGET_BODY before adding parts.

Moves with weight, sampled on every frame, feet held where they stand: `idle` (3.5 s: a slow
thunderous breath, the head swaying, the tail sweeping), `attack` (1.8 s: it rears back with a
roar, then lunges and bites down, overshoots and settles), `hit` (0.9 s) and `walk` (1.2 s: a
heavy stomping trot on the spot).
"""

import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)
import storm_kit as st  # noqa: E402

TITAN_ID = "stormzilla"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((1.0, 0.6, 0.0), 0.3, 0.0, 1.2),  # the card's eyes glow (stronger washes them to white)
    "M_Pupil": ((1.0, 0.85, 0.3), 0.3, 0.0, 1.8),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.02, 0.008, 0.06), 0.6, 0.0, 0.0),
    "M_Mouth": ((0.03, 0.01, 0.08), 0.7, 0.0, 0.0),
    "M_Tooth": ((0.9, 0.88, 1.0), 0.45, 0.0, 0.0),
    "M_Claw": ((0.6, 0.55, 0.95), 0.5, 0.0, 0.0),
    "M_Spike": ((1.0, 0.72, 0.04), 0.5, 0.0, 0.6),
    "M_SpikeTip": ((1.0, 0.92, 0.45), 0.4, 0.0, 1.0),
    "M_SkinBolt": ((0.3, 0.85, 1.0), 0.3, 0.0, 1.6),
    **st.BOLT_PALETTE,
}
PURPLE = Vector((0.09, 0.07, 0.42))  # deeper than the card: the game's light lifts it
PURPLE_TOP = Vector((0.13, 0.11, 0.55))  # the cloud puffs a little lighter on top
LAVENDER = (0.36, 0.3, 0.8)

HEAD = Vector((0.0, -1.0, 1.12))  # big: the card's head is a third of its height
SNOUT = Vector((0.0, -1.32, 1.0))
FRONT = [(0.5, -0.55, 0.92), (0.58, -0.48, 0.52), (0.56, -0.62, 0.15), (0.56, -0.86, 0.04)]  # shoulder, elbow, wrist, toe (+X)
HIND = [(0.45, 0.6, 0.86), (0.5, 0.42, 0.5), (0.5, 0.7, 0.17), (0.5, 0.48, 0.04)]  # hip, knee, hock, toe
TAIL = [(0.0, 0.9, 0.86), (0.0, 1.22, 0.66), (0.0, 1.48, 0.45), (0.0, 1.68, 0.3)]
TAIL_R = (0.28, 0.2, 0.13, 0.08)
TRI_BUDGET_BODY = 7900
VOXEL = 0.011
RELAX = 6  # the cloud puffs must stay lumpy


def sx(p, s: int) -> Vector:
    return k.mirror(p, s)


# ---- 1. the soft body ------------------------------------------------------------------------
def puffs() -> list:
    """The cloud puffs heaped on its back: round lumps in three rows, bigger along the middle."""
    rnd = random.Random(5)
    out = []
    for i in range(8):
        y = -0.72 + 1.5 * i / 7
        for j, a in enumerate((0, 32, -32, 62, -62)):  # round the back from the spine down the flanks
            r = (0.17 if j == 0 else 0.15 if j < 3 else 0.13) * (0.85 + 0.3 * rnd.random())
            ang = math.radians(a + 6 * (rnd.random() - 0.5) + (12 if i % 2 else 0) * (1 if a > 0 else -1 if a < 0 else 0))
            body_r = 0.5 - 0.1 * (y / 0.9) ** 2  # the back's radius here
            d = body_r + r * 0.35  # each puff sits out of the back by two thirds of its size
            out.append(((math.sin(ang) * d * 1.05, y + 0.05 * (rnd.random() - 0.5), 0.98 + math.cos(ang) * d), (r, r, r * 0.9)))
    return out


def body_blobs() -> list:
    blobs: list = k.labelled("Chest", [((0, -0.42, 1.0), (0.56, 0.48, 0.5))])
    blobs += k.labelled("Belly", [((0, 0.1, 0.9), (0.52, 0.5, 0.46))])
    blobs += k.labelled("Rump", [((0, 0.58, 0.86), (0.46, 0.4, 0.42))])
    blobs += k.labelled("Back", puffs(), "Cloud puffs")
    blobs += k.labelled("Neck", k.chain((0, -0.6, 1.05), (0, -0.85, 1.08), 0.4, 0.36, 2))
    blobs += k.labelled("Head", [(tuple(HEAD), (0.55, 0.44, 0.39))])
    blobs += k.labelled("Snout", [(tuple(SNOUT), (0.4, 0.27, 0.23))])
    blobs += k.labelled("Jaw", [((0, -1.22, 0.82), (0.42, 0.3, 0.17))])
    blobs += k.labelled("Snout", [((0, -1.5, 1.1), (0.19, 0.09, 0.07))])  # the nostril ridge
    for c, r in (((0.0, -0.9, 1.44), 0.15), ((0.2, -0.86, 1.38), 0.13), ((-0.2, -0.86, 1.38), 0.13), ((0.0, -0.72, 1.36), 0.14)):
        blobs += k.labelled("Back", [(c, (r, r, r * 0.9))], "Cloud puffs")  # lumps on the crown
    for s in (1, -1):
        front, back = f"{k.side(s)} front leg", f"{k.side(s)} back leg"
        blobs += k.labelled(f"{k.side(s)} brow", [(tuple(sx((0.2, -1.27, 1.33), s)), (0.2, 0.12, 0.09), (0, -24 * s, 0))], "Brows")  # heavy and scowling
        blobs += k.labelled(front, [(tuple(sx((0.48, -0.52, 0.92), s)), (0.28, 0.3, 0.32))], "Legs")  # shoulder
        blobs += k.labelled(front, k.chain(sx(FRONT[0], s), sx(FRONT[1], s), 0.26, 0.22, 2), "Legs")
        blobs += k.labelled(front, k.chain(sx(FRONT[1], s), sx(FRONT[2], s), 0.22, 0.19, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} front foot", [(tuple(sx((0.56, -0.7, 0.1), s)), (0.21, 0.24, 0.11))], "Feet")
        blobs += k.labelled(back, [(tuple(sx(HIND[0], s) + Vector((0, -0.02, -0.05))), (0.27, 0.32, 0.34))], "Legs")  # thigh
        blobs += k.labelled(back, k.chain(sx(HIND[1], s), sx(HIND[2], s), 0.2, 0.17, 2), "Legs")
        blobs += k.labelled(f"{k.side(s)} back foot", [(tuple(sx((0.5, 0.58, 0.09), s)), (0.19, 0.23, 0.1))], "Feet")
    blobs += k.labelled("Tail", k.path_chain(list(zip(TAIL, TAIL_R)), steps=3))
    blobs += k.labelled("Back", limb_puffs(), "Cloud puffs")
    return blobs


def limb_puffs() -> list:
    """The card's whole hide is lumpy cloud, not only the back: puffs round the shoulders, thighs,
    upper legs and low on the flanks."""
    rnd = random.Random(9)
    out = []
    for s in (1, -1):
        for centre, r0, n in ((FRONT[0], 0.38, 5), (HIND[0], 0.38, 5), (Vector(FRONT[0]).lerp(Vector(FRONT[1]), 0.55), 0.27, 4),
                              (Vector(HIND[0]).lerp(Vector(HIND[1]), 0.55), 0.27, 4)):
            for j in range(n):
                a = math.radians(-70 + 140 * j / (n - 1))  # round the outside, from front to back
                d = Vector((math.cos(a) * 0.9 + 0.1, math.sin(a), 0.25 * (rnd.random() - 0.3))).normalized()
                r = 0.14 * (0.85 + 0.3 * rnd.random())
                out.append((tuple(sx(Vector(centre) + Vector((d.x, d.y, d.z)) * r0, s)), (r, r, r * 0.9)))
        for y in (-0.3, 0.05, 0.4):  # low on the flank
            r = 0.13 * (0.85 + 0.3 * rnd.random())
            out.append((tuple(sx((0.52, y, 0.72), s)), (r, r, r * 0.9)))
    return out


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    return tuple(PURPLE.lerp(PURPLE_TOP, k.smoothstep(1.2, 1.5, co.z) * k.smoothstep(0.2, 0.8, n.z)))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the lavender belly and throat (soft-edged oval, under the body and chin). G and B are
    unused (the lightning is real parts, st.arc, not paint)."""
    belly = k.smoothstep(-0.25, -0.7, n.z) * k.smoothstep(0.8, 0.55, co.z) * k.smoothstep(0.4, 0.25, abs(co.x))
    throat = k.smoothstep(-1.0, -1.15, co.y) * k.smoothstep(0.85, 0.75, co.z) * k.smoothstep(-0.1, -0.6, n.z)
    chest = k.smoothstep(-0.72, -0.85, co.y) * k.smoothstep(1.0, 0.8, co.z) * k.smoothstep(0.35, 0.2, abs(co.x)) * k.smoothstep(-0.2, -0.6, n.y)
    lav = max(belly, throat, chest)
    return (lav, 0.0, 0.0)


def shade(sh: k.Shader) -> None:
    sh.region(0, LAVENDER, width=0.25)
    sh.chevrons(sh.edge(0, 0.3), spacing=0.12, slope=0.0, dark=0.25, depth=0.004, z0=0.0, line=0.12)  # belly plates
    sh.noise(1.0, size=0.3, amount=0.08)
    sh.noise(1.0, size=0.06, amount=0.05, depth=0.001)


# ---- 3. hard parts ---------------------------------------------------------------------------
def merge(bms: list) -> bmesh.types.BMesh:
    out = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("m")
        b.to_mesh(me)
        b.free()
        out.from_mesh(me)
        bpy.data.meshes.remove(me)
    return out


def build_face(body, mats: dict) -> list:
    """Glowing yellow eyes under the scowling brow, nostrils, and the wide toothy grin: a dark
    mouth line along the snout's side from corner to corner with a few big triangle fangs hanging
    from it and two standing up from the jaw (few and spaced: many thin teeth read as a cage)."""
    bvh = k.body_bvh(body)
    parts = []
    for s in (1, -1):
        parts += k.cartoon_eye(bvh, HEAD + Vector((0, -0.05, 0.05)), Vector((0.45 * s, -1.0, 0.12)), mats, s, size=(0.12, 0.092),
                               lid_width=0.022, sink=0.018, slant=28)
        loc, nrm = k.surface(bvh, Vector((0.08 * s, -1.38, 1.07)), Vector((0.3 * s, -1.0, 0.4)))
        parts.append(k.part(f"Nostril{s}", k.ellipsoid(loc - nrm * 0.006, Vector((0.032, 0.022, 0.018)), (12, 6), k.frame_to(nrm, Vector()).to_3x3()),
                            mats["M_Dark"], smooth=True, label="Nostrils"))
        # a heavy scowling brow line over the eye, low at the inner corner (the card's angry look)
        brow = [Vector(((0.1 + 0.42 * t) * s, -1.0, 0.24 + 0.2 * t)) for t in (i / 8 for i in range(9))]
        parts.append(k.part(f"Brow{s}", k.tube(k.curve_on(bvh, HEAD + Vector((0, -0.05, 0.05)), brow, lift=0.004), 0.016, 6), mats["M_Dark"],
                            smooth=True, label="Brows"))
    # the grin: a line round the snout, z rising to the corners, found on the skin by rays
    line = []
    for i in range(25):
        a = -1.0 + 2.0 * i / 24
        ang = math.radians(78 * a)
        target = Vector((math.sin(ang) * 0.48, -1.0 * math.cos(ang) * 0.36 - 1.15, 0.92 + 0.08 * abs(a) ** 2))
        hit, hn = k.surface(bvh, Vector((0, -1.15, 0.92)), target - Vector((0, -1.15, 0.92)))
        line.append((hit, hn))
    parts.append(k.part("MouthLine", k.tube([p for p, _ in line], 0.016, 8), mats["M_Mouth"], smooth=True, label="Mouth"))
    fangs = []
    for i, length in ((4, 0.12), (7, 0.17), (10, 0.11), (14, 0.11), (17, 0.17), (20, 0.12)):  # upper fangs, down from the line
        p, hn = line[i]
        fangs.append(k.fang(p - hn * 0.012, (Vector((0, 0, -1)) + hn * 0.3).normalized(), Vector((1, 0, 0)), length, 0.045, flat=0.6))
    for i in (8, 16):  # two lower fangs standing up
        p, hn = line[i]
        fangs.append(k.fang(p - hn * 0.012 - Vector((0, 0, 0.012)), (Vector((0, 0, 1)) + hn * 0.35).normalized(), Vector((1, 0, 0)), 0.1, 0.042, flat=0.6))
    parts.append(k.part("Teeth", merge(fangs), mats["M_Tooth"], label="Mouth"))
    return parts


def spike(bvh, inside, aim, length: float, radius: float, lean: Vector, seed: int, mats: dict, name: str, label: str,
          group: str) -> tuple:
    """A tall jagged yellow spike standing on the skin: a crystal-flat shard (k.shard) with a few
    jags cut into its sides (a second, shorter shard off its flank), its root sunk into the skin.
    Returns (parts, tip point)."""
    loc, nrm = k.surface(bvh, inside, aim)
    d = (nrm + lean).normalized()
    rnd = random.Random(seed)
    main = k.shard(loc - d * radius * 0.8, d, length, radius, curl=0.12, sides=5)
    side_dir = (d + Vector((rnd.choice((-1, 1)) * 0.6, 0.3, 0.17))).normalized()  # never parallel to a face of the main shard
    jag = k.shard(loc - d * radius * 0.5 + d * length * 0.25, side_dir, length * 0.45, radius * 0.55, curl=0.1, sides=5)
    return [k.part(f"{name}", main, mats["M_Spike"], label=label, group=group),
            k.part(f"{name}j", jag, mats["M_SpikeTip"], label=label, group=group)], loc + d * length * 0.55


def build_spikes(body, mats: dict) -> dict:
    """The crown of jagged spikes: a tall middle row down the spine, shorter rows either side, a row
    down the tail, and small ones on the forearms and shins; lightning crackling between the tops."""
    bvh = k.body_bvh(body)
    out: dict = {}
    tops = []
    for i in range(8):
        y = -0.7 + 1.5 * i / 7
        h = 0.85 - 0.45 * abs((y - 0.0) / 0.85) ** 1.5
        bone = "chest" if y < -0.3 else ("spine" if y < 0.1 else "hips")  # each arc's two spikes on one bone (it rides one)
        parts, top = spike(bvh, Vector((0, y, 1.0)), Vector((0, 0.15, 1.0)), h, 0.13, Vector((0, 0.25, 0)), i, mats, f"Spike{i}", "Back spikes", "Spikes")
        out.setdefault(bone, []).extend(parts)
        tops.append((bone, top))
        for s in (1, -1):
            if i % 2 == 0 and 0 < i < 7:
                out.setdefault(bone, []).extend(spike(bvh, Vector((0.25 * s, y, 1.0)), Vector((0.5 * s, 0.1, 1.0)), h * 0.6, 0.095,
                                                      Vector((0.25 * s, 0.25, 0)), 10 + i + s, mats, f"SideSpike{i}{s}", "Back spikes", "Spikes")[0])
    for i, (bone, t) in enumerate((("tail.1", 0.3), ("tail.2", 0.3), ("tail.2", 0.85), ("tail.3", 0.5))):
        seg = int(bone[-1]) - 1
        p = Vector(TAIL[seg]).lerp(Vector(TAIL[seg + 1]), t)
        out.setdefault(bone, []).extend(spike(bvh, p, Vector((0, 0.4, 1.0)), 0.38 - 0.06 * i, 0.085, Vector((0, 0.4, 0)), 30 + i, mats,
                                              f"TailSpike{i}", "Tail spikes", "Spikes")[0])
    for s, side in ((1, "L"), (-1, "R")):
        for j, (bone, at, aim) in enumerate(((f"forearm.{side}", sx(FRONT[1], s).lerp(sx(FRONT[2], s), 0.35), Vector((s, 0.3, 0.2))),
                                             (f"forearm.{side}", sx(FRONT[1], s).lerp(sx(FRONT[2], s), 0.6), Vector((s, 0.5, 0.0))),
                                             (f"shin.{side}", sx(HIND[1], s).lerp(sx(HIND[2], s), 0.4), Vector((s, 0.4, 0.2))))):
            out.setdefault(bone, []).extend(spike(bvh, at, aim, 0.2, 0.06, Vector((0, 0.5, 0.3)), 50 + j * 2 + s, mats,
                                                  f"LegSpike{side}{j}", f"{k.side(s)} leg spikes", "Spikes")[0])
        # three thick pale claws on each foot
        for foot, centre, bone in (("front", sx((0.56, -0.7, 0.1), s), f"frontpaw.{side}"), ("back", sx((0.5, 0.58, 0.09), s), f"hindpaw.{side}")):
            for j, dx in enumerate((-0.13, 0.0, 0.13)):
                d = Vector((dx * s * 0.5, -1.0, 0.1))
                loc, _ = k.surface(bvh, centre + Vector((dx * s, 0, 0.0)), d)
                claw = k.claw(loc - d.normalized() * 0.05, d, 0.15, 0.06, curl=0.5, rings=6)
                out.setdefault(bone, []).append(k.part(f"Claw{foot}{side}{j}", claw, mats["M_Claw"], smooth=True,
                                                       label=f"{k.side(s)} {foot} claws", group="Claws"))
    # lightning between the spike tops: arcs from one tip to the next, their ends inside the spikes
    for i in range(0, len(tops) - 1, 2):
        (b0, a), (b1, b) = tops[i], tops[i + 1]
        if b0 != b1:
            raise RuntimeError(f"spike arc {i} joins spikes on {b0} and {b1}: it rides one bone, so its far end would leave its spike")
        pts = st.arc_points(a, b, kinks=6, jitter=0.1, bulge=Vector((0.12 * (1 if i % 4 == 0 else -1), 0, 0.12)), seed=60 + i)
        out.setdefault(b0, []).append(st.arc(pts, 0.012, mats["M_Arc"], f"SpikeArc{i}", "Back lightning", "Spikes"))
    return out


def forward(pts: list, floor: float = 0.2) -> list:
    """Drops the points of a jagged path that step back along it (over the lumps a ray can land
    behind the last point, and the tube would fold onto itself) and those under `floor` (above the
    ankles: lower, a thick bolt cuts the ground as the foot rolls)."""
    pts = [p for p in pts if p.z > floor]
    if len(pts) < 2 or (pts[-1] - pts[0]).length < 1e-4:
        return []  # nothing left above the floor: the caller skips this bolt
    way = (pts[-1] - pts[0]).normalized()
    kept = [pts[0]]
    for p in pts[1:-1]:
        step = p - kept[-1]
        if step.length > 1e-4 and step.normalized().dot(way) > 0.35:  # clearly onwards (within about 70 degrees)
            kept.append(p)
    return kept + [pts[-1]]


def build_skin_lightning(body, mats: dict) -> list:
    """Lightning running over the skin, as on the card: jagged glowing lines laid on the back, flanks
    and legs (every point found on the skin by a ray, a little above it), bending with the skin.
    A painted noise pattern reads as marble or a map; these read as forked bolts."""
    bvh = k.body_bvh(body)
    rnd = random.Random(9)
    centre = Vector((0, 0.0, 0.95))
    parts = []
    runs = [  # from, to: directions from the body's middle (a run is laid between them)
        ((0.6, -0.6, 0.6), (0.9, -0.1, 0.1)), ((0.7, 0.1, 0.6), (0.9, 0.5, -0.1)), ((0.5, 0.6, 0.5), (0.7, 0.9, -0.2)),
        ((0.9, -0.7, -0.1), (0.8, -0.6, -0.6)), ((0.35, -0.3, 0.9), (0.75, 0.2, 0.55)),
    ]
    for i, (a, b) in enumerate(runs):
        for s in (1, -1):
            da, db = Vector((a[0] * s, a[1], a[2])), Vector((b[0] * s, b[1], b[2]))
            pts = []
            n = 9
            for j in range(n + 1):
                t = j / n
                d = da.lerp(db, t).normalized()
                if 0 < j < n:
                    d = (d + Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 0.06).normalized()
                hit, hn = k.surface(bvh, centre, d)
                pts.append(hit + hn * (0.004 + 0.004 * i))  # each run at its own height: two crossing at one z-fight
            pts = forward(pts)
            if not pts:
                continue
            n = len(pts) - 1
            parts.append(st.arc(pts, 0.026, mats["M_SkinBolt"], f"SkinBolt{i}{s}", "Skin lightning", "Lightning", sides=4))
            # a fork off its middle
            m = pts[n // 2]
            fd = (m - centre).normalized().lerp(Vector((0, 0, -1)), 0.25).normalized()
            fork = [m]
            for j in range(1, 4):
                d = ((m - centre).normalized() + (fd - (m - centre).normalized()) * j * 0.6 + Vector((0, 0.08 * j * s, -0.05 * j))).normalized()
                hit, hn = k.surface(bvh, centre, d)
                fork.append(hit + hn * (0.008 + 0.004 * i))  # a little over the bolt it forks from: at one height they z-fight
            fork = forward(fork)
            if fork:
                parts.append(st.arc(fork, 0.02, mats["M_SkinBolt"], f"SkinFork{i}{s}", "Skin lightning", "Lightning", sides=4))
    return parts


# ---- 4. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.62, 0.9), (0, 0.1, 0.95), (0, -0.42, 1.02), (0, -0.7, 1.06), (0, -0.92, 1.08), (0, -1.45, 1.0)]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, TAIL)
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.08
FLOOR = 0.04


# ---- 5. clips --------------------------------------------------------------------------------
IDLE_FRAMES = 105  # 3.5 s


def idle_pose(t: float) -> tuple:
    """A slow, thunderous breath (the chest swelling), the head swaying, the tail sweeping."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.0 * math.sin(w + 0.4), 0),
        "spine": (1.0 * b, 0, 0),
        "chest": (-1.6 * b, -0.8 * math.sin(w + 0.4), 0),
        "neck": (1.8 * math.sin(w + 0.8), 0, 3.0 * math.sin(w - 0.3)),
        "head": (-2.0 * math.sin(w + 1.3), 1.5 * math.sin(w), 4.0 * math.sin(w - 0.5)),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (2.0 * math.sin(w - 0.6 * i), 0, 8 * math.sin(w - 0.7 * i))
    loc = {"hips": (0, 0, -0.008 * (1 - math.cos(2 * w)) / 2)}
    scale = {"chest": 1.0 + 0.012 * (1 - math.cos(w)) / 2}
    return rot, loc, scale


ATTACK_FRAMES = 54
ATTACK_KEYS = [
    (0, {}, {}, {}),
    # anticipation: it rears back, chest up, head thrown up in a roar
    (16, {"hips": (-4, 0, 0), "chest": (-6, 0, 0), "neck": (-12, 0, 0), "head": (-14, 0, 0)},
     {"hips": (0, 0.05, -0.02)}, {"chest": 1.03}),
    (20, {"hips": (-4, 0, 0), "chest": (-6, 0, 0), "neck": (-14, 0, 0), "head": (-16, 0, 0)},
     {"hips": (0, 0.05, -0.02)}, {"chest": 1.035}),
    # the lunge: head and chest slam forward and down, biting
    (26, {"hips": (5, 0, 0), "chest": (6, 0, 0), "neck": (14, 0, 0), "head": (12, 0, 0)},
     {"hips": (0, -0.08, -0.03)}, {}),
    (29, {"hips": (6, 0, 0), "chest": (8, 0, 0), "neck": (17, 0, 0), "head": (14, 0, 0)},
     {"hips": (0, -0.09, -0.045)}, {}),
    (36, {"hips": (2, 0, 0), "chest": (2, 0, 0), "neck": (5, 0, 3), "head": (3, 0, -4)}, {"hips": (0, -0.05, -0.02)}, {}),
    (45, {"neck": (-1, 0, 0), "head": (-1, 0, 0)}, {"hips": (0, -0.005, 0.004)}, {}),
    (54, {}, {}, {}),
]
TAIL_FOLLOW = {"tail.1": (3.0, -0.8, 0.0), "tail.2": (5.0, -0.9, 0.0), "tail.3": (7.0, -1.0, 0.0)}


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return k.follow(rot, ATTACK_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


HIT_FRAMES = 27
HIT_KEYS = [
    (0, {}, {}, {}),
    (4, {"hips": (-2, 0, 2), "chest": (-5, 0, 4), "neck": (-9, 0, 5), "head": (-10, 0, -7)}, {"hips": (0, 0.05, -0.03)}, {}),
    (11, {"hips": (-2, 0, 0), "chest": (-3, 0, 1), "neck": (-3, 0, 2), "head": (-2, 0, -2)}, {"hips": (0, 0.035, -0.02)}, {}),
    (18, {"chest": (1.5, 0, 0), "neck": (1.5, 0, 0), "head": (1, 0, 0)}, {"hips": (0, 0.005, 0)}, {}),
    (27, {}, {}, {}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return k.follow(rot, HIT_KEYS, frame, "hips", TAIL_FOLLOW), loc, scale


WALK_FRAMES = 36


def walk_pose(t: float) -> tuple:
    """A heavy stomping trot on the spot: short steps, a big body roll and bob."""
    rot, loc, scale = k.quad_walk(t, swing=14, fold=24, bob=0.02, sink=0.02, tail=TAIL_BONES, tail_swing=7, roll=4)
    return rot, loc, scale


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=6))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Stormzilla", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.65, ao=0.6, top=0.1)
    face = build_face(body, mats)
    spikes = build_spikes(body, mats)
    bolts = build_skin_lightning(body, mats)
    rig = k.build_rig("Stormzilla", SPECS)
    k.skin_body(body, rig)
    k.attach_parts(body, {"head": face, "skin": bolts, **spikes})
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, face + bolts + [p for ps in spikes.values() for p in ps])


main()
