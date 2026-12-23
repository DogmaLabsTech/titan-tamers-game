"""Builds Diamondknite (the crystal-spiked knight with a sword and a shield) in headless Blender and
exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_diamondknite.py -- \
      --out assets/titans/diamondknite.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out diamondknite.parts.json]
The .blend is also saved as <blend-dir>/diamondknite.blend, to open and look over in Blender.
The shared steps are in titan_kit.py; the recipe is docs/titan-bar.md.

The card's painted detail is baked into a colour texture and a normal map (scales on
the back and sides, chevron plates on the belly with a dark outline); chunky shoulders and arms with
elbows, three-claw hands, helmet trim (rivets, visor frame, eye slits, a ridge over the top).
The look follows docs/art-style.md: a smooth skin (the blob lumps relaxed away), soft
painted scales with shade baked into the creases, crystal-shard spikes, the shield held on a grip in the
card-left fist, and moves with weight: idle, attack (anticipation, a fast slash, overshoot, the tail whipping
after), hit and walk.

Front faces -Y in Blender (+Z in Godot), feet on z = 0, about 1.8 m to the crest. Card-left (the
shield) is -X, card-right (the sword and the tail curl) is +X.
"""

import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import titan_kit as k  # noqa: E402  (found next to this script)

TITAN_ID = "diamondknite"
## Shape knobs (titan_kit, "Shape knobs"): each default is the number the committed model is built with;
## only a rebuild with --overrides looks different.
KNOBS = [
    k.knob("belly_size", "Belly size", "Belly", 1.0, 0.9, 1.12, "x"),
    k.knob("tail_length", "Tail length", "Tail", 1.0, 0.8, 1.2, "x"),
    k.knob("back_spike_length", "Back spike length", "Back spikes", 1.0, 0.6, 1.4, "x"),
    k.knob("helmet_spike_length", "Helmet spike length", "Helmet spikes", 0.15, 0.08, 0.22, "m"),
    k.knob("crest_height", "Crest height", "Crest", 0.16, 0.10, 0.24, "m"),
    k.knob("sword_length", "Sword length", "Sword", 0.9, 0.65, 1.1, "m"),
]
K = k.knob_values(TITAN_ID, KNOBS)

# ---- palette (linear RGB), picked from the card art: name: (colour, roughness, metallic, emission)
PALETTE = {
    "M_Helmet": ((0.04, 0.38, 0.46), 0.3, 0.35, 0.0),
    "M_HelmetDark": ((0.018, 0.2, 0.26), 0.35, 0.35, 0.0),
    "M_Visor": ((0.012, 0.05, 0.09), 0.12, 0.2, 0.0),
    "M_Eye": ((0.1, 0.8, 1.0), 0.2, 0.0, 2.5),
    "M_Gold": ((0.80, 0.50, 0.08), 0.3, 1.0, 0.0),
    "M_Spike": ((0.03, 0.035, 0.05), 0.3, 0.1, 0.0),
    "M_Fin": ((0.36, 0.01, 0.008), 0.6, 0.0, 0.0),
    "M_Crest": ((0.03, 0.14, 0.75), 0.25, 0.1, 0.4),
    "M_Blade": ((0.3, 0.75, 0.9), 0.08, 0.0, 0.35),
    "M_Shield": ((0.04, 0.17, 0.62), 0.35, 0.2, 0.0),
    "M_Steel": ((0.55, 0.58, 0.62), 0.3, 1.0, 0.0),
    "M_Glow": ((0.55, 0.85, 1.0), 0.3, 0.0, 1.5),
    "M_Gem": ((0.75, 0.04, 0.05), 0.15, 0.0, 0.6),
}
BODY_TEAL = Vector((0.02, 0.29, 0.30))
BODY_BACK = Vector((0.006, 0.10, 0.14))
BELLY = (0.50, 0.75, 0.62)
TAIL_TIP = Vector((0.03, 0.035, 0.05))

# ---- key positions (metres) -----------------------------------------------------------------
HEAD_C = Vector((0.0, -0.02, 1.30))  # helmet centre
HEAD_R = Vector((0.29, 0.27, 0.27))  # helmet half-sizes
SHOULDER = (0.31, 0.0, 1.0)
ELBOW = (0.50, 0.04, 0.77)  # set back from the shoulder-hand line, so the arm bends
HAND_L = Vector((0.57, -0.16, 0.56))  # sword hand (+X, card-right)
HAND_R = Vector((-0.57, -0.16, 0.56))  # shield hand (-X, card-left)
TAIL = [  # tail centre line from the rump to the tip, with blob radius
    ((0.0, 0.26, 0.48), 0.20), ((0.06, 0.42, 0.40), 0.17), ((0.18, 0.56, 0.38), 0.15),
    ((0.34, 0.64, 0.42), 0.13), ((0.50, 0.66, 0.52), 0.11), ((0.62, 0.62, 0.68), 0.095),
    ((0.68, 0.56, 0.86), 0.08), ((0.68, 0.50, 1.02), 0.065), ((0.62, 0.46, 1.14), 0.05),
]
TAIL = [(k.stretched(TAIL[0][0], p, K["tail_length"]), r) for p, r in TAIL]  # the knob stretches it from its root
TRI_BUDGET_BODY = 7400
VOXEL = 0.01
## Rounds of volume-keeping smoothing on the sculpt (titan_kit.remesh_and_sole).
RELAX = 14


def side_pt(p: tuple, s: int) -> Vector:
    return Vector((p[0] * s, p[1], p[2]))


def hand(s: int) -> Vector:
    return HAND_L if s > 0 else HAND_R


def finger_tips(s: int) -> list:
    """Where the three fingers of a hand end (curled forward and down round the grip)."""
    h = hand(s)
    return [h + Vector((dx * s, -0.085, -0.035 + dz)) for dx, dz in ((0.035, 0.03), (0.0, 0.0), (-0.035, -0.03))]


# ---- 1. the soft body ------------------------------------------------------------------------
def body_blobs() -> list:
    """(centre, half-sizes) of every blob in the body sculpt."""
    belly = K["belly_size"]
    blobs: list = k.labelled("Belly", [((0, -0.01, 0.61), (0.38 * belly, 0.32 * belly, 0.33))])
    blobs += [((0, 0.12, 0.56), (0.31, 0.27, 0.25))]  # rump
    blobs += k.labelled("Chest", [((0, 0.0, 0.92), (0.30, 0.24, 0.25))])
    blobs += k.labelled("Neck", [((0, 0.02, 1.10), (0.18, 0.17, 0.12))])
    blobs += k.labelled("Jaw", [((0, -0.13, 1.16), (0.16, 0.12, 0.08))])  # under the helmet
    for s in (1, -1):
        h = hand(s)
        leg, arm, hand_part = f"{k.side(s)} leg", f"{k.side(s)} arm", f"{k.side(s)} hand"
        blobs += k.labelled(leg, [((0.24 * s, -0.02, 0.40), (0.17, 0.18, 0.19))], "Legs")  # thigh
        blobs += k.labelled(leg, [((0.27 * s, -0.04, 0.19), (0.12, 0.12, 0.13))], "Legs")  # shin
        blobs += k.labelled(f"{k.side(s)} foot", [((0.28 * s, -0.10, 0.055), (0.13, 0.18, 0.07))], "Feet")
        blobs += k.labelled(arm, [(tuple(side_pt(SHOULDER, s)), (0.155, 0.15, 0.15))], "Arms")  # chunky shoulder
        blobs += k.labelled(arm, [(tuple(side_pt((0.51, 0.07, 0.78), s)), (0.085, 0.08, 0.08))], "Arms")  # elbow knob
        blobs += k.labelled(hand_part, [(tuple(h + Vector((0, -0.01, 0.0))), (0.085, 0.08, 0.075))], "Hands")  # palm
        blobs += k.labelled(arm, k.chain(side_pt(SHOULDER, s), side_pt(ELBOW, s), 0.13, 0.10, 4), "Arms")
        blobs += k.labelled(arm, k.chain(side_pt(ELBOW, s), h + Vector((0, 0.02, 0.05)), 0.10, 0.09, 3), "Arms")  # forearm, thick at the wrist
        for tip in finger_tips(s):
            blobs += k.labelled(hand_part, k.chain(h + (tip - h) * 0.35, tip, 0.04, 0.032, 2), "Hands")
    blobs += k.labelled("Tail", k.path_chain(TAIL))
    return blobs


# ---- 2. paint --------------------------------------------------------------------------------
def base_colour(co: Vector, n: Vector) -> tuple:
    """Teal, darker on the back and low down, a dark tail tip (the belly is a mask)."""
    col = BODY_TEAL.lerp(BODY_BACK, k.smoothstep(-0.15, 0.75, n.y) * 0.85 + k.smoothstep(0.5, 0.1, co.z) * 0.15)
    tip = (co - Vector(TAIL[-1][0])).length
    return tuple(col.lerp(TAIL_TIP, k.smoothstep(0.2, 0.1, tip)))


def masks(co: Vector, n: Vector) -> tuple:
    """R: the belly (an oval on the front by position only: normals are noisy on the remesh)."""
    f = (co.x / 0.30) ** 2 + ((co.z - 0.72) / 0.42) ** 2
    front = k.smoothstep(-0.02, -0.16, co.y)
    belly = min(1.0, max(0.0, 0.5 + (1.0 - f) * 1.4)) * front
    return (belly, 0.0, 0.0)


def shade(sh: k.Shader) -> None:
    """Soft painted scales: gentle grooves, each scale its own shade, a broad mottling on top."""
    sh.region(0, BELLY, line_dark=0.35, line_width=0.06)
    belly = sh.edge(0)
    skin = sh.math("SUBTRACT", 1.0, belly)
    sh.scales(skin, size=0.06, dark=0.3, depth=0.0025, jitter=0.14, groove=0.08, stretch=(1.0, 1.0, 1.3))
    sh.chevrons(belly, spacing=0.085, slope=0.6, dark=0.24, depth=0.003, z0=0.36)
    sh.noise(1.0, size=0.3, amount=0.1)
    sh.noise(1.0, size=0.06, amount=0.04)


# ---- 3. spikes, gems and claws placed on the skin --------------------------------------------
def spike_specs() -> list:
    """(inside point, out direction, length, radius, part) for every dark crystal spike."""
    specs = []
    back = K["back_spike_length"]
    spine = [((0, 0.02, 1.04), 0.22), ((0, 0.06, 0.92), 0.21), ((0, 0.10, 0.80), 0.2),
             ((0, 0.14, 0.68), 0.18), ((0, 0.18, 0.57), 0.15)]
    for s in (1, -1):
        arm, leg = f"{k.side(s)} arm spikes", f"{k.side(s)} leg spikes"
        for i, (p, ln) in enumerate(spine):
            ln *= back
            specs.append((Vector(p), Vector((0.95 * s, 0.45, 0.3)), ln, 0.06, "Back spikes"))  # outer back row
            if i % 2 == 0:
                specs.append((Vector(p), Vector((0.3 * s, 0.7, 0.75)), ln * 0.8, 0.05, "Back spikes"))  # inner back row, tilted up
        specs.append((side_pt(SHOULDER, s), Vector((0.6 * s, 0.3, 0.75)), 0.22, 0.075, arm))  # shoulder
        specs.append((side_pt(SHOULDER, s), Vector((0.9 * s, 0.5, 0.2)), 0.16, 0.06, arm))
        specs.append((side_pt(SHOULDER, s).lerp(side_pt(ELBOW, s), 0.6), Vector((1.0 * s, 0.5, 0.25)), 0.13, 0.045, arm))
        for t in (0.3, 0.65):
            specs.append((side_pt(ELBOW, s).lerp(hand(s), t), Vector((1.0 * s, 0.6, 0.1)), 0.11, 0.04, arm))  # forearm
        for z in (0.33, 0.5):
            specs.append((Vector((0.24 * s, 0.0, z)), Vector((1.0 * s, 0.35, 0.15)), 0.13, 0.05, leg))  # thigh
        for z in (0.14, 0.24):
            specs.append((Vector((0.27 * s, -0.02, z)), Vector((0.8 * s, 0.7, 0.0)), 0.1, 0.04, leg))  # shin
    for i in range(1, len(TAIL) - 1):
        a, b = Vector(TAIL[i - 1][0]), Vector(TAIL[i + 1][0])
        tan = (b - a).normalized()
        for side in (Vector((-0.6, 0.8, 0.0)), Vector((0.3, 0.2, 1.0))):
            d = (side - tan * side.dot(tan)).normalized()
            specs.append((Vector(TAIL[i][0]), d, 0.15 - 0.01 * i, 0.05 - 0.003 * i, "Tail spikes"))
    specs.append((Vector(TAIL[-2][0]), Vector((-0.7, 0.2, 0.6)), 0.2, 0.055, "Tail spikes"))  # the hook at the tail tip
    return specs


def gem_specs() -> list:
    out = []
    for s in (1, -1):
        for p in ((0, 0.08, 0.86), (0, 0.16, 0.62)):
            out.append((Vector(p), Vector((0.95 * s, 0.35, 0.1))))
        out.append((side_pt(ELBOW, s).lerp(hand(s), 0.45), Vector((0.3 * s, -1.0, 0.2))))
    return out


def build_skin_parts(body, mats: dict) -> list:
    bvh = k.body_bvh(body)
    parts = []
    for i, (inside, out, length, radius, label) in enumerate(spike_specs()):
        loc, nrm = k.surface(bvh, inside, out)
        d = (nrm * 0.6 + out.normalized()).normalized()
        group = "Back spikes" if label == "Back spikes" else "Tail spikes" if label == "Tail spikes" else \
            "Arm spikes" if "arm" in label else "Leg spikes"
        parts.append(k.part(f"Spike{i}", k.shard(loc - d * 0.025, d, length + 0.025, radius), mats["M_Spike"], label=label, group=group))
    for i, (inside, out) in enumerate(gem_specs()):
        loc, nrm = k.surface(bvh, inside, out)
        parts.append(k.part(f"Gem{i}", k.gem(loc, Vector((0.022, 0.034, 0.016)), nrm), mats["M_Gem"], label="Gems"))
    for s in (1, -1):  # three toe claws per foot
        foot = Vector((0.28 * s, -0.10, 0.05))
        for j, dx in enumerate((-0.45, 0.0, 0.45)):
            loc, nrm = k.surface(bvh, foot, Vector((dx, -1.0, -0.05)))
            d = Vector((dx * 0.8, -1.0, -0.02)).normalized()
            parts.append(k.part(f"Toe{s}_{j}", k.claw(loc - d * 0.02, d, 0.1, 0.03), mats["M_Spike"], label=f"{k.side(s)} toe claws",
                                group="Claws"))
    return parts


def build_hand_claws(body, mats: dict) -> dict:
    """Three claws at the sword hand's finger tips (they ride its hand bone). The shield hand has
    none: they would poke through the shield's back."""
    bvh = k.body_bvh(body)
    out = {}
    for s in (1,):
        h = hand(s)
        parts = []
        for j, tip in enumerate(finger_tips(s)):
            d = (tip - h).normalized()
            loc, _ = k.surface(bvh, h + (tip - h) * 0.6, d)
            parts.append(k.part(f"HandClaw{s}_{j}", k.claw(loc - d * 0.015, d, 0.07, 0.022, 0.5), mats["M_Spike"],
                                label=f"{k.side(s)} hand claws", group="Claws"))
        out["hand.L" if s > 0 else "hand.R"] = parts
    return out


# ---- 4. helmet, sword, shield ----------------------------------------------------------------
def on_helmet(theta: float, phi: float, scale: float) -> Vector:
    """A point on the helmet: theta degrees round from the front (+ towards +X), phi up from the middle."""
    t, p = math.radians(theta), math.radians(phi)
    return HEAD_C + Vector((HEAD_R.x * math.cos(p) * math.sin(t), -HEAD_R.y * math.cos(p) * math.cos(t),
                            HEAD_R.z * math.sin(p))) * scale


def band(th: tuple, ph: tuple, s_out: float, s_in: float, steps: tuple, wrap: bool = False) -> bmesh.types.BMesh:
    """A curved slab lying on the helmet (visor, gold band, ridge): a closed solid between two shells."""
    bm = bmesh.new()
    nt, nph = steps
    cols = nt if wrap else nt + 1
    shells = []
    for s in (s_out, s_in):
        grid = [[bm.verts.new(on_helmet(th[0] + (th[1] - th[0]) * i / nt, ph[0] + (ph[1] - ph[0]) * j / nph, s))
                 for j in range(nph + 1)] for i in range(cols)]
        shells.append(grid)
    o, n = shells
    for i in range(nt):
        a = (i + 1) % cols
        for j in range(nph):
            bm.faces.new((o[i][j], o[a][j], o[a][j + 1], o[i][j + 1]))
            bm.faces.new((n[i][j + 1], n[a][j + 1], n[a][j], n[i][j]))
        bm.faces.new((o[i][0], n[i][0], n[a][0], o[a][0]))
        bm.faces.new((o[a][nph], n[a][nph], n[i][nph], o[i][nph]))
    if not wrap:
        for i in (0, nt):
            for j in range(nph):
                bm.faces.new((o[i][j], o[i][j + 1], n[i][j + 1], n[i][j]))
    return bm


def fin_blades(side: int) -> list:
    """One red frill fin on the side of the helmet: four flat blades fanning out and up."""
    root = on_helmet(100 * side, 4, 0.9)
    u = Vector((side, 0.45, 0.2)).normalized()
    v = Vector((0, 0.3, 1.0))
    v = (v - u * v.dot(u)).normalized()
    n = u.cross(v)
    out = []
    for i, (angle, length) in enumerate(((-30, 0.27), (0, 0.33), (30, 0.31), (60, 0.25))):
        a = math.radians(angle)
        d = (u * math.cos(a) + v * math.sin(a) - n * 0.25).normalized()
        # each blade sits 7 mm off the last so their flat faces never lie in one plane (z-fighting)
        out.append(k.blade(root + n * (0.007 * (i - 1.5)), d, n, length, 0.06, 0.018))
    return out


def build_helmet(mats: dict) -> list:
    helm = {"label": "Helmet", "smooth": True}
    parts = [
        k.part("Helmet", k.ellipsoid(HEAD_C, HEAD_R), mats["M_Helmet"], **helm),
        k.part("Visor", band((-64, 64), (-3, 15), 1.045, 0.96, (24, 3)), mats["M_Visor"], **helm),
        k.part("VisorTop", band((-66, 66), (15, 17.5), 1.06, 0.97, (24, 1)), mats["M_Gold"], **helm),
        k.part("VisorLow", band((-66, 66), (-5.5, -3), 1.06, 0.97, (24, 1)), mats["M_Gold"], **helm),
        k.part("GoldBand", band((0, 360), (19, 25), 1.035, 0.96, (48, 1), wrap=True), mats["M_Gold"], **helm),
        k.part("GoldChin", band((-58, 58), (-9, -6.5), 1.03, 0.96, (20, 1)), mats["M_Gold"], **helm),
        k.part("RidgeFront", band((-6, 6), (26, 88), 1.03, 0.97, (2, 10)), mats["M_HelmetDark"], **helm),
        k.part("RidgeBack", band((174, 186), (-10, 88), 1.03, 0.97, (2, 14)), mats["M_HelmetDark"], **helm),
    ]
    for s in (1, -1):
        centre = on_helmet(21 * s, 6, 1.05)
        eye = k.ellipsoid(centre, Vector((0.05, 0.012, 0.018)), (12, 6),
                          Matrix.Rotation(math.radians(21 * s), 3, "Z") @ Matrix.Rotation(math.radians(-8 * s), 3, "Y"))
        parts.append(k.part(f"Eye{s}", eye, mats["M_Eye"], smooth=True, label=f"{k.side(s)} eye", group="Eyes"))
        for i, ray in enumerate(fin_blades(s)):
            parts.append(k.part(f"Fin{s}_{i}", ray, mats["M_Fin"], label=f"{k.side(s)} helmet fin", group="Helmet fins"))
        n = (on_helmet(36 * s, 22, 1.0) - HEAD_C).normalized()
        parts.append(k.part(f"BandGem{s}", k.gem(on_helmet(36 * s, 22, 1.04), Vector((0.02, 0.026, 0.012)), n), mats["M_Gem"],
                            label="Helmet"))
        for i, theta in enumerate((60, 84, 108, 132, 156)):
            parts.append(k.part(f"Rivet{s}_{i}", k.ellipsoid(on_helmet(theta * s, 22, 1.04), Vector((0.012,) * 3), (8, 4)),
                                mats["M_Steel"], **helm))
        for i, (th, ph) in enumerate(((150, 60), (120, 40), (165, 30))):
            base = on_helmet(th * s, ph, 0.95)
            d = (base - HEAD_C).normalized() + Vector((0, 0.5, 0.4))
            parts.append(k.part(f"HelmSpike{s}_{i}", k.cone(base, d, K["helmet_spike_length"], 0.04), mats["M_Spike"],
                                label="Helmet spikes"))
    smile = [on_helmet(t, -36 + 7 * (t / 26) ** 2, 1.0) for t in range(-26, 27, 4)]
    parts.append(k.part("Smile", k.tube(smile, 0.009, 6), mats["M_Visor"], smooth=True, label="Mouth"))
    top = on_helmet(0, 90, 0.92)
    crest = K["crest_height"]  # its half-height: a taller crest rises from the same base
    parts.append(k.part("Crest", k.gem(top + Vector((0, 0.03, 0.14 + (crest - 0.16))), Vector((0.02, 0.07, crest)), Vector((0, 0.3, 1.0))),
                        mats["M_Crest"], label="Crest"))
    return parts


def build_sword(mats: dict) -> list:
    axis = Vector((0.42, -0.12, 0.9)).normalized()
    m = k.frame_to(axis, HAND_L, Vector((0, -1, 0)))
    w, t, length = 0.065, 0.018, K["sword_length"]
    bm = bmesh.new()

    def ring(z: float) -> list:
        return [bm.verts.new(m @ Vector((x, y, z))) for x, y in ((w, 0), (0, t), (-w, 0), (0, -t))]

    r0, r1 = ring(0.10), ring(0.10 + length * 0.86)
    tip = bm.verts.new(m @ Vector((0, 0, 0.10 + length)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
        bm.faces.new((r1[i], r1[j], tip))
    bm.faces.new(r0[::-1])
    guard = bmesh.new()
    bmesh.ops.create_cube(guard, size=1.0)
    bmesh.ops.scale(guard, vec=(0.22, 0.045, 0.04), verts=guard.verts)
    bmesh.ops.transform(guard, matrix=m @ Matrix.Translation((0, 0, 0.09)), verts=guard.verts)
    grip = bmesh.new()
    bmesh.ops.create_cone(grip, cap_ends=True, segments=8, radius1=0.022, radius2=0.022, depth=0.2)
    bmesh.ops.transform(grip, matrix=m, verts=grip.verts)
    sword = {"label": "Sword"}
    return [
        k.part("Blade", bm, mats["M_Blade"], **sword),
        k.part("Guard", guard, mats["M_Gold"], **sword),
        k.part("Grip", grip, mats["M_Visor"], smooth=True, **sword),
        k.part("Pommel", k.gem(m @ Vector((0, 0, -0.11)), Vector((0.025, 0.025, 0.03)), axis), mats["M_Gold"], **sword),
        k.part("BladeGem", k.gem(m @ Vector((0, 0, 0.2)), Vector((0.016, 0.026, 0.02)), m.to_3x3() @ Vector((0, 1, 0))),
               mats["M_Crest"], **sword),
    ]


## How far in front of the card-left hand's middle the shield's middle is: its back clears the
## fist and fingers, and a grip runs from inside the fist to the shield's back.
SHIELD_OUT = 0.155


def build_shield(mats: dict) -> list:
    """The round shield held by a grip in the card-left fist (it rides the hand bone): the grip
    starts inside the fist and ends inside the shield, so the shield never floats."""
    normal = Vector((-0.5, -0.86, 0.06)).normalized()
    centre = HAND_R + normal * SHIELD_OUT
    m = k.frame_to(normal, centre)
    boss = bmesh.new()
    bmesh.ops.create_cone(boss, cap_ends=True, segments=10, radius1=0.04, radius2=0.032, depth=SHIELD_OUT)
    bmesh.ops.transform(boss, matrix=k.frame_to(normal, HAND_R + normal * (SHIELD_OUT / 2)), verts=boss.verts)
    radius = 0.28
    disk = bmesh.new()
    bmesh.ops.create_cone(disk, cap_ends=True, cap_tris=True, segments=32, radius1=radius, radius2=radius * 0.9, depth=0.05)
    bmesh.ops.transform(disk, matrix=m, verts=disk.verts)
    rim = [m @ Vector((radius * math.cos(a), radius * math.sin(a), -0.002))
           for a in (2 * math.pi * i / 40 for i in range(40))]
    spiral = []
    for i in range(40):
        a = 3.2 * math.pi * i / 39
        r = 0.035 + 0.15 * i / 39
        spiral.append(m @ Vector((r * math.cos(a), r * math.sin(a), 0.026)))
    shield = {"label": "Shield"}
    rivets = [k.part(f"ShieldRivet{i}", k.ellipsoid(m @ Vector((0.215 * math.cos(a), 0.215 * math.sin(a), 0.016)),
                                                      Vector((0.013,) * 3), (8, 4)), mats["M_Steel"], smooth=True, **shield)
              for i, a in enumerate(2 * math.pi * (j + 0.5) / 8 for j in range(8))]
    return [
        k.part("Shield", disk, mats["M_Shield"], **shield),
        k.part("ShieldBoss", boss, mats["M_Steel"], smooth=True, **shield),
        k.part("ShieldRim", k.tube(rim, 0.022, 8, closed=True), mats["M_Steel"], smooth=True, **shield),
        k.part("ShieldSpiral", k.tube(spiral, 0.011, 6), mats["M_Glow"], smooth=True, **shield),
        k.part("ShieldGem", k.gem(m @ Vector((0, 0, 0.03)), Vector((0.035, 0.05, 0.022)), normal), mats["M_Blade"], **shield),
    ] + rivets


# ---- 5. skeleton -----------------------------------------------------------------------------
def bone_specs() -> list:
    """(name, head, tail, parent) of every bone. .L is +X (the sword side)."""
    specs = [
        ("root", (0, 0, 0), (0, 0.25, 0), None),
        ("hips", (0, 0.04, 0.50), (0, 0.02, 0.75), "root"),
        ("spine", (0, 0.02, 0.75), (0, 0.01, 0.95), "hips"),
        ("chest", (0, 0.01, 0.95), (0, 0.01, 1.08), "spine"),
        ("neck", (0, 0.01, 1.08), (0, 0.0, 1.17), "chest"),
        ("head", (0, 0.0, 1.17), (0, 0.0, 1.50), "neck"),
    ]
    for s, side in ((1, "L"), (-1, "R")):
        h = hand(s)
        wrist = side_pt(ELBOW, s).lerp(h, 0.75)
        specs += [
            (f"upperarm.{side}", tuple(side_pt((0.26, 0.0, 1.0), s)), tuple(side_pt(ELBOW, s)), "chest"),
            (f"forearm.{side}", tuple(side_pt(ELBOW, s)), tuple(wrist), f"upperarm.{side}"),
            (f"hand.{side}", tuple(wrist), tuple(h + (h - wrist) * 0.8), f"forearm.{side}"),
            (f"thigh.{side}", (0.22 * s, 0.0, 0.52), (0.27 * s, -0.04, 0.24), "hips"),
            (f"shin.{side}", (0.27 * s, -0.04, 0.24), (0.28 * s, -0.05, 0.08), f"thigh.{side}"),
            (f"foot.{side}", (0.28 * s, -0.05, 0.08), (0.28 * s, -0.24, 0.03), f"shin.{side}"),
        ]
    parent = "hips"
    for i in range(len(TAIL) - 1):
        specs.append((f"tail.{i + 1}", TAIL[i][0], TAIL[i + 1][0], parent))
        parent = f"tail.{i + 1}"
    return specs


# ---- 6. clips --------------------------------------------------------------------------------
# Moves with weight (docs/art-style.md): poses are keys on a smooth spline (no stops at the keys),
# the body leads and the tail follows a beat later, each tail bone later than the one before it.
TAIL_BONES = [f"tail.{i}" for i in range(1, len(TAIL))]


def idle_pose(t: float) -> tuple:
    """Breathing that lifts the chest, the weight drifting from foot to foot, the shield and sword
    drifting with it, a slow wave down the tail; t from 0 to 1 loops."""
    w = 2 * math.pi * t
    b = math.sin(w)
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 2.0 * math.sin(w + 0.3)),
        "spine": (1.4 * b, 0, 0),
        "chest": (-3.0 * b, 1.2 * math.sin(w + 0.6), 0),
        "neck": (1.5 * math.sin(w + 1.0), 0, 0),
        "head": (-2.0 * math.sin(w + 1.3), 0, 2.5 * math.sin(w + 0.8)),
        "upperarm.L": (2.5 * math.sin(w + 0.4), -3.0 * b, 0),
        "upperarm.R": (-2.5 * math.sin(w + 0.9), 3.0 * b, 0),
        "forearm.L": (-2.5 * math.sin(w + 1.2), 0, 0),
        "forearm.R": (-2.5 * math.sin(w + 1.5), 0, 0),
        "hand.L": (0, 0, 3.0 * math.sin(w + 1.8)),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (1.5 * math.sin(w - 0.6 * i + 1.0), 0, 4.0 * math.sin(w - 0.6 * i))
    loc = {"hips": (0.008 * math.sin(w + 0.4), 0, -0.01 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc


def spline(keys: list, frame: float, bone: str, kind: int, axis: int) -> float:
    """One channel through key poses (frame, rot, loc): a smooth curve through every key with no
    stop at the middle keys (finite-difference tangents), resting at the first and last."""
    times = [key[0] for key in keys]
    values = [key[1 + kind].get(bone, (0.0, 0.0, 0.0))[axis] for key in keys]
    if frame <= times[0]:
        return values[0]
    if frame >= times[-1]:
        return values[-1]
    i = max(j for j in range(len(times) - 1) if times[j] <= frame)
    t0, t1, v0, v1 = times[i], times[i + 1], values[i], values[i + 1]

    def tangent(j: int) -> float:
        if j == 0 or j == len(times) - 1:
            return 0.0
        return (values[j + 1] - values[j - 1]) / (times[j + 1] - times[j - 1])

    h = t1 - t0
    u = (frame - t0) / h
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * v0 + (u ** 3 - 2 * u ** 2 + u) * h * tangent(i)
            + (-2 * u ** 3 + 3 * u ** 2) * v1 + (u ** 3 - u ** 2) * h * tangent(i + 1))


def keyed(keys: list, frame: float, tail_lag: float, tail_follow: float) -> tuple:
    """The pose at `frame`: every keyed bone on its spline; each tail bone swings against the
    chest's twist `tail_lag` frames later than the one before it (follow-through)."""
    bones = {b for key in keys for b in key[1]} | {b for key in keys for b in key[2]}
    rot = {b: tuple(spline(keys, frame, b, 0, a) for a in range(3)) for b in bones}
    loc = {b: tuple(spline(keys, frame, b, 1, a) for a in range(3)) for b in bones if any(b in key[2] for key in keys)}
    for i, bone in enumerate(TAIL_BONES, start=1):
        late = frame - tail_lag * i
        twist = spline(keys, late, "chest", 0, 2)
        lean = spline(keys, late, "chest", 0, 0)
        rot[bone] = (-0.25 * lean * (1 + 0.1 * i), 0.0, -tail_follow * twist * (0.6 + 0.12 * i))
    return rot, loc


def sampled(pose_fn, frames: int, loop: bool = False) -> list:
    """Key poses on every frame (the importer keeps every key)."""
    return [(f, *pose_fn((f % frames) / frames if loop else f / frames)) for f in range(frames + 1)]


ATTACK_FRAMES = 36
ATTACK_KEYS = [  # frame, rotations, locations: a sword slash
    (0, {}, {}),
    # anticipation: weight back and down, the body coils, the sword arm draws back
    (4, {"chest": (2, 0, 6), "spine": (0, 0, 2)}, {"hips": (0, 0.01, -0.015)}),
    (10, {"spine": (-3, 0, 10), "chest": (-6, 0, 24), "neck": (0, 0, -6), "head": (4, 0, -14),
          "upperarm.L": (30, -80, 12), "forearm.L": (-45, 0, 0), "hand.L": (0, 0, -15),
          "upperarm.R": (-15, 12, 0), "forearm.R": (-20, 0, 0), "thigh.L": (6, 0, 0), "thigh.R": (-4, 0, 0)},
     {"hips": (0, 0.03, -0.045)}),
    # the strike: fast, the weight thrown onto the front foot
    (14, {"spine": (6, 0, -12), "chest": (12, 0, -28), "head": (-6, 0, 12), "upperarm.L": (-55, 12, -12),
          "forearm.L": (-8, 0, 0), "hand.L": (0, 0, 10), "upperarm.R": (-28, -6, 0), "forearm.R": (-25, 0, 0),
          "thigh.L": (-12, 0, 0), "thigh.R": (9, 0, 0)},
     {"hips": (0, -0.06, -0.03)}),
    # overshoot past the line of the cut
    (17, {"spine": (8, 0, -15), "chest": (15, 0, -34), "head": (-8, 0, 14), "upperarm.L": (-62, 24, -16),
          "forearm.L": (-5, 0, 0), "hand.L": (0, 0, 16), "upperarm.R": (-28, -6, 0), "forearm.R": (-25, 0, 0),
          "thigh.L": (-12, 0, 0), "thigh.R": (9, 0, 0)},
     {"hips": (0, -0.075, -0.035)}),
    # recovery, easing out, a small settle past rest
    (24, {"spine": (3, 0, -6), "chest": (5, 0, -12), "head": (-3, 0, 5), "upperarm.L": (-25, 8, -6),
          "forearm.L": (-10, 0, 0), "upperarm.R": (-10, 0, 0), "thigh.L": (-6, 0, 0), "thigh.R": (4, 0, 0)},
     {"hips": (0, -0.04, -0.02)}),
    (30, {"chest": (-2, 0, 3), "head": (1, 0, -2), "upperarm.L": (4, 0, 0)}, {"hips": (0, 0.005, -0.008)}),
    (36, {}, {}),
]


def attack_pose(t: float) -> tuple:
    return keyed(ATTACK_KEYS, t * ATTACK_FRAMES, 1.6, 0.7)


HIT_FRAMES = 18
HIT_KEYS = [  # struck from the front: snapped back, arms thrown out, then a recovery past rest
    (0, {}, {}),
    (3, {"spine": (8, 0, 0), "chest": (16, 0, 4), "neck": (6, 0, 0), "head": (20, 0, -6),
         "upperarm.L": (0, -20, 0), "upperarm.R": (0, 20, 0), "forearm.L": (-20, 0, 0), "forearm.R": (-20, 0, 0),
         "thigh.L": (-8, 0, 0), "thigh.R": (6, 0, 0)},
     {"hips": (0, 0.05, -0.01)}),
    (7, {"spine": (5, 0, 0), "chest": (10, 0, 2), "head": (12, 0, -3), "upperarm.L": (0, -10, 0),
         "upperarm.R": (0, 10, 0), "forearm.L": (-12, 0, 0), "forearm.R": (-12, 0, 0)},
     {"hips": (0, 0.06, -0.03)}),
    (12, {"spine": (-2, 0, 0), "chest": (-5, 0, -1), "head": (-6, 0, 1)}, {"hips": (0, -0.01, -0.01)}),
    (18, {}, {}),
]


def hit_pose(t: float) -> tuple:
    rot, loc = keyed(HIT_KEYS, t * HIT_FRAMES, 1.2, 0.0)
    for i, bone in enumerate(TAIL_BONES, start=1):  # the tail flicks up and back after the blow
        rot[bone] = (spline(HIT_KEYS, t * HIT_FRAMES - 1.2 * i, "chest", 0, 0) * (0.3 + 0.08 * i), 0.0, 0.0)
    return rot, loc


WALK_FRAMES = 30


def walk_pose(t: float) -> tuple:
    """A heavy waddle on the spot (one loop, two steps): the legs swing with the knee bending as the
    foot comes through, the body rides lowest as each foot lands and sways over the standing leg,
    the chest turns against the hips, the arms swing a little and a wave runs down the tail."""
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    rot = {
        "thigh.L": (-22 * s, 0, 0), "thigh.R": (22 * s, 0, 0),
        "shin.L": (30 * max(0.0, c) ** 2, 0, 0), "shin.R": (30 * max(0.0, -c) ** 2, 0, 0),
        "foot.L": (22 * s - 30 * max(0.0, c) ** 2, 0, 0), "foot.R": (-22 * s - 30 * max(0.0, -c) ** 2, 0, 0),
        "hips": (0, 4 * c, 6 * s),
        "spine": (2, 0, -3 * s),
        "chest": (2 + 1.5 * math.cos(2 * w), 0, -6 * s),
        "head": (-1.5 * math.cos(2 * w), 0, 3 * s),
        "upperarm.L": (10 * s, 0, 0), "upperarm.R": (-10 * s, 0, 0),
        "forearm.L": (-6 - 4 * s, 0, 0), "forearm.R": (-6 + 4 * s, 0, 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (1.5 * math.sin(2 * w - 0.7 * i), 0, 8 * math.sin(w - 0.5 - 0.45 * i))
    loc = {"hips": (-0.025 * c, 0, 0.012 * math.cos(2 * w) - 0.022)}
    return rot, loc


def main() -> None:
    a = k.args()
    k.bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = k.soft_body("Diamondknite", body_blobs(), VOXEL, TRI_BUDGET_BODY, relax=RELAX)
    k.paint_fields(body, base_colour, masks)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, ao=0.5, top=0.08)
    skin_parts = build_skin_parts(body, mats)
    claws = build_hand_claws(body, mats)
    helmet = build_helmet(mats)
    sword = build_sword(mats)
    shield = build_shield(mats)
    rig = k.build_rig("Diamondknite", bone_specs())
    k.skin_body(body, rig)
    k.attach_parts(body, {"body": skin_parts, "head": helmet, "hand.L": sword + claws["hand.L"],
                          "hand.R": shield})
    k.build_clips(rig, idle_pose, sampled(attack_pose, ATTACK_FRAMES), idle_step=2,
                  extra={"hit": sampled(hit_pose, HIT_FRAMES), "walk": sampled(walk_pose, WALK_FRAMES, loop=True)})
    k.finish(TITAN_ID, a, body, rig, skin_parts + claws["hand.L"] + helmet + sword + shield)


main()
