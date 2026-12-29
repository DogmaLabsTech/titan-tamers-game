"""Builds Diamondknite in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_diamondknite.py -- \
      --out assets/titans/diamondknite.glb --blend-dir <scratch folder> [--overrides knobs.json] [--parts-out diamondknite.parts.json]
Then: python3 tests/titans/import_titan.py diamondknite

Its shape is in diamondknite_shape.py: the soft body on the kit's limbs, and every plate, claw, helmet part, the sword and the
shield. This file paints it, presses the scales, the belly plates and the muscles into its skin (relief_kit), says how each
part takes the light, rigs it and moves it.

Front faces -Y in Blender (+Z in Godot), feet on z = 0, 1.84 m to the crest. The sword and the tail are on its own left (+X), the
shield on its right (-X).
"""

import math
import os
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import nature_kit as nk
import relief_kit as rk
import titan_kit as k

TITAN_ID = "diamondknite"
KNOBS = [
    k.knob("belly_size", "Belly size", "Belly", 1.0, 0.9, 1.1, "x"),
    k.knob("tail_length", "Tail length", "Tail", 1.0, 0.85, 1.12, "x"),
    k.knob("back_spike_length", "Back spike length", "Back spikes", 1.0, 0.6, 1.4, "x"),
    k.knob("helmet_spike_length", "Helmet spike length", "Helmet spikes", 1.0, 0.6, 1.4, "x"),
    k.knob("crest_height", "Crest height", "Crest", 1.0, 0.7, 1.4, "x"),
    k.knob("sword_length", "Sword length", "Sword", 1.0, 0.75, 1.15, "x"),
]
K = k.knob_values(TITAN_ID, KNOBS)

import diamondknite_shape as shape  # noqa: E402  (after the knobs: a bad one stops the build before anything is made)

# ---- palette (linear RGB), picked from the card ---------------------------------------------------
# What the shape file paints with, and the material that draws it: name -> (material, colour). Parts that take the light alike share
# one material and carry their colour by vertex: fewer things for the iPad to draw.
PAINTS = {
    "M_Helmet": ("M_Helmet", (0.024, 0.30, 0.36)), "M_HelmetDark": ("M_Helmet", (0.010, 0.13, 0.19)),
    "M_Gold": ("M_Metal", (0.86, 0.50, 0.07)), "M_Steel": ("M_Metal", (0.22, 0.31, 0.41)),
    "M_Spike": ("M_Stone", (0.021, 0.023, 0.040)), "M_Leather": ("M_Plate", (0.13, 0.05, 0.022)), "M_Fin": ("M_Plate", (0.54, 0.012, 0.018)),
    "M_Crest": ("M_Crystal", (0.035, 0.14, 0.74)), "M_Gem": ("M_Crystal", (0.72, 0.02, 0.025)),
    "M_Shield": ("M_Shield", (0.03, 0.16, 0.68)), "M_Glow": ("M_Shield", (0.55, 0.80, 0.95)),
    "M_Visor": ("M_Visor", (0.008, 0.07, 0.12)), "M_Blade": ("M_Blade", (1.0, 1.0, 1.0)), "M_Claw": ("M_Claw", (0.026, 0.026, 0.042)),
    "M_Eye": ("M_Eye", (1.0, 1.0, 1.0)), "M_Mouth": ("M_Plate", (0.010, 0.055, 0.07)),
}
## material: (roughness, metallic, glow)
FINISH = {"M_Helmet": (0.18, 0.5, 0.0), "M_Metal": (0.2, 1.0, 0.0), "M_Plate": (0.48, 0.0, 0.0), "M_Stone": (0.34, 0.15, 0.0), "M_Crystal": (0.22, 0.25, 0.0),
          "M_Shield": (0.35, 0.0, 0.0), "M_Visor": (0.12, 0.0, 0.0), "M_Blade": (0.16, 0.3, 0.09), "M_Claw": (0.35, 0.0, 0.0), "M_Eye": (0.2, 0.0, 1.4)}
EYE_LIGHT = (0.66, 0.97, 1.0)  # what the eyes glow with
BLADE = (0.20, 0.63, 0.82)  # the blade's brightest colour, which it also shines with: faint by day, a shimmer by night
TEAL = (0.014, 0.285, 0.32)
TEAL_BACK = (0.010, 0.22, 0.27)
TEAL_LIGHT = (0.035, 0.42, 0.42)
CREAM = (0.30, 0.52, 0.37)
CREAM_LINE = (0.10, 0.34, 0.30)

# ---- 1. where things lie on the skin (arrays: n points at a time) ---------------------------------------
ARM, LEG = shape.ARM, shape.LEG
TAIL = [Vector(p) for p, _ in shape.tail_path(K)]
TAIL_R = [r for _, r in shape.tail_path(K)]
## The belly's plates: their spacing up the middle, how fast each rises to its sides, where the lowest one starts.
PLATE, RISE, PLATE_0 = 0.165, 0.85, 0.24
POINT = 0.03  # how wide the plates' point in the middle is rounded (metres); the paint and the relief share it
## Half the belly's width as an angle round the trunk (degrees), by height.
BELLY_WIDE = [(0.24, 16.0), (0.38, 32.0), (0.60, 46.0), (0.85, 49.0), (1.02, 43.0), (1.14, 40.0), (1.20, 60.0)]
ease = rk.ease


class Line:
    """A limb's middle line with a thickness at each point. of(co) says where points lie round it: how far off as a share of the
    thickness, how far along it (`along`, 0 to 1), the way out from it, and (u, v) to lay scales by: u once round is 1, v grows with
    the length, faster where the limb is thin, so scales shrink with it."""

    def __init__(self, points: list, thick: list, zero: tuple):
        self.p, self.r = np.array([tuple(p) for p in points], dtype=float), np.array(thick, dtype=float)
        step = np.diff(self.p, axis=0)
        self.long = np.linalg.norm(step, axis=1)
        self.way = step / self.long[:, None]
        self.v = np.concatenate([[0.0], np.cumsum(self.long / ((self.r[:-1] + self.r[1:]) / 2))])
        side = np.array(zero, dtype=float)
        self.side = []
        for way in self.way:  # the way u starts from, carried along the bends without a twist
            side = side - way * (side @ way)
            side = side / np.linalg.norm(side)
            self.side.append(side)

    def of(self, co: np.ndarray) -> tuple:
        n = len(co)
        share, along, u, v, out = np.full(n, 9.0), np.zeros(n), np.zeros(n), np.zeros(n), np.zeros((n, 3))
        for i, way in enumerate(self.way):
            off = co - self.p[i]
            t = np.clip(off @ way / self.long[i], 0.0, 1.0)
            off = off - (t * self.long[i])[:, None] * way
            d = np.linalg.norm(off, axis=1)
            now = d / (self.r[i] + (self.r[i + 1] - self.r[i]) * t)
            near = now < share
            share[near], along[near] = now[near], (i + t[near]) / len(self.way)
            out[near] = off[near] / np.maximum(d[near], 1e-6)[:, None]
            v[near] = self.v[i] + (self.v[i + 1] - self.v[i]) * t[near]
            u[near] = (np.arctan2(off @ np.cross(way, self.side[i]), off @ self.side[i]) / (2 * math.pi))[near]
        return share, along, out, u, v


ARM_LINE = Line(ARM[:3], (0.13, 0.12, 0.09), (0.3, 0.0, 1.0))
FIST_LINE = Line(ARM[1:], (0.12, 0.10, 0.12), (0.3, 0.0, 1.0))
THIGH_LINE = Line([Vector(LEG[0]) + Vector((0, 0, 0.12)), LEG[0], LEG[1]], (0.19, 0.21, 0.165), (1.0, 0.0, 0.0))
SHIN_LINE = Line(LEG[1:3], (0.12, 0.11), (1.0, 0.0, 0.0))
TAIL_LINE = Line(TAIL, TAIL_R, (0.0, 0.0, 1.0))


def one_side(co: np.ndarray) -> np.ndarray:
    return np.column_stack([np.abs(co[:, 0]), co[:, 1], co[:, 2]])


def tail_share(co: np.ndarray) -> np.ndarray:
    """1 on the tail, 0 on the trunk."""
    share, along, *_ = TAIL_LINE.of(co)
    return ease(1.5, 1.2, share) * ease(0.06, 0.16, along)


def belly_share(co: np.ndarray) -> np.ndarray:
    """The pale front: over 0.5 inside, under it outside, falling evenly across its edge (shade() cuts the plates' points out of it)."""
    p = one_side(co)
    wide = np.interp(co[:, 2], [z for z, _ in BELLY_WIDE], [w for _, w in BELLY_WIDE])
    round_ = np.degrees(np.arctan2(p[:, 0], -(co[:, 1] - 0.06)))
    leg = np.maximum(ease(1.45, 0.9, THIGH_LINE.of(p)[0]) * ease(0.75, 0.6, co[:, 2]), ease(1.5, 1.2, SHIN_LINE.of(p)[0]))
    arm = np.maximum(ease(1.5, 1.2, FIST_LINE.of(p)[0]), ease(0.30, 0.34, p[:, 0]) * ease(0.72, 0.86, co[:, 2]))
    there = (co[:, 2] > 0.2) & (co[:, 2] < BELLY_WIDE[-1][0])
    return np.clip(0.5 + (wide - round_) / 40.0, 0.0, 1.0) * (1.0 - np.maximum(leg, arm)) * there


def muzzle_share(co: np.ndarray) -> np.ndarray:
    return ease(1.36, 1.31, co[:, 2]) * ease(1.15, 1.19, co[:, 2]) * ease(-0.02, -0.12, co[:, 1])


def tail_belly(co: np.ndarray) -> np.ndarray:
    """The pale underside of the tail, out to a third of its length."""
    _, along, out, *_ = TAIL_LINE.of(co)
    way = np.array([0.35, -0.35, -0.87])
    return tail_share(co) * ease(0.45, 0.8, out @ way) * ease(0.55, 0.36, along)


def scale_rows(u: np.ndarray, v: np.ndarray, around: int, long: float) -> np.ndarray:
    """Overlapping rounded scales in staggered rows, their tips pointing along v: `around` of them once round, a new row every `long`
    of v. 0 at the bottom of the gaps, 1 on a scale's tip; each lies over the row after it like a roof tile."""
    row, height, room = np.floor(v / long), np.zeros(len(u)), np.ones(len(u))
    for up in (1, 0):  # the row before reaches over this one
        r = row - up
        down = (v / long - r) / 1.72  # 0 at the scale's root, 1 at its tip
        x = u * around + 0.5 * np.mod(r, 2)
        x = (x - np.floor(x) - 0.5) * 2.0
        edge = 1.0 - np.hypot(x, np.maximum(down - 0.42, 0.0) / 0.58)  # over 0 on the scale: straight sides, a round tip
        height = np.maximum(height, room * ease(0.0, 0.26, edge) * (0.42 + 0.58 * down) * (1.0 - 0.22 * x * x))
        room = room * ease(0.0, 0.22, -edge)  # the scale below dips before it goes under this one: no step in the skin
    return height


def scale_patches(co: np.ndarray, n: np.ndarray) -> list:
    """[(how much of it is here, its height)] of each patch of scales: the shoulders and the outside of the arms, the thighs, the
    tail, the back. Smooth skin lies between them, as on the card."""
    p, m = one_side(co), np.column_stack([n[:, 0] * np.sign(co[:, 0]), n[:, 1], n[:, 2]])
    tail, bare = tail_share(co), np.maximum(ease(0.40, 0.52, belly_share(co)), ease(1.17, 1.22, co[:, 2]) * ease(0.5, 0.4, p[:, 0]))
    out = []
    share, along, _, u, v = ARM_LINE.of(p)
    arm = ease(1.28, 1.08, share)  # not on the flank beside it
    elbow = 1.0 - 0.8 * np.exp(-((along - 0.52) / 0.07) ** 2)
    out.append((arm * elbow * ease(-0.45, 0.0, m[:, 0] + 0.4 * m[:, 2] - 0.25 * m[:, 1]) * ease(0.98, 0.86, along) * ease(0.0, 0.06, along) * ease(0.27, 0.32, p[:, 0]), 1.35 * scale_rows(u, v, 9, 0.68)))
    # The thigh's are laid out flat too, seen from its side: round the bend of the hip they would smear.
    thigh = ease(1.4, 1.15, THIGH_LINE.of(p)[0])
    u, v = p[:, 1] / 0.082, (0.66 - p[:, 2]) / 0.30
    out.append((thigh * ease(0.30, 0.62, m[:, 0]) * ease(0.60, 0.52, p[:, 2]) * ease(0.25, 0.32, p[:, 2]) * (1.0 - tail) * (1.0 - arm), 0.9 * scale_rows(u, v, 1, 0.27)))
    share, along, _, u, v = SHIN_LINE.of(p)  # fewer and fainter down the shin, so the leg does not end bare under the thigh
    out.append((ease(1.45, 1.2, share) * ease(0.02, 0.2, along) * ease(1.0, 0.7, along) * 0.75 * (1.0 - thigh) * (1.0 - tail) * ease(-0.5, 0.0, m[:, 0]), 1.1 * scale_rows(u, v, 9, 0.56)))
    _, along, _, u, v = TAIL_LINE.of(co)
    out.append((tail * (1.0 - tail_belly(co)) * ease(0.97, 0.9, along), scale_rows(u, v, 11, 0.56)))
    # The back is laid out flat, seen from behind: across is x, down is the way over the rump. Round it, the scales would smear.
    u, v = co[:, 0] / 0.092, (1.3 - co[:, 2] + np.maximum(co[:, 1] - 0.1, 0.0)) / 0.32
    out.append((ease(0.25, 0.6, m[:, 1] + 0.5 * m[:, 2]) * ease(-0.05, 0.1, m[:, 1]) * ease(0.72, 0.45, np.abs(m[:, 0])) * (1.0 - tail) * ease(1.05, 1.28, ARM_LINE.of(p)[0]) * (1.0 - thigh), 0.5 * scale_rows(u, v, 1, 0.27)))
    return [(np.clip(share * (1.0 - bare), 0.0, 1.0), height) for share, height in out]


def paint_body(body) -> None:
    """The body's own colour and the masks its shader reads: teal, deeper on the back, lighter where it looks up, the tail dark at its tip.
    R: the belly, G: the muzzle and the tail's pale side, B: where scales lie."""
    co = np.array([v.co for v in body.data.vertices])
    n = np.array([v.normal for v in body.data.vertices])
    teal, back, light, tip = (np.array(c) for c in (TEAL, TEAL_BACK, TEAL_LIGHT, (0.045, 0.05, 0.075)))

    def towards(now, to, share):
        return now + (to - now) * share[:, None]
    col = towards(np.tile(teal, (len(co), 1)), back, ease(-0.1, 0.8, n[:, 1]) * 0.8)
    col = towards(col, light, 0.4 * ease(0.1, 0.9, n[:, 2]) * ease(0.3, -0.4, n[:, 1]))
    col = towards(col, tip, tail_share(co) * ease(0.84, 0.93, TAIL_LINE.of(co)[1]))
    col = towards(col, back * 0.6, 0.8 * np.array([shape.between_fingers(v.co) for v in body.data.vertices]))
    scaly = np.max([share for share, _ in scale_patches(co, n)], axis=0)
    marks = np.column_stack([belly_share(co), np.maximum(muzzle_share(co), tail_belly(co)), scaly])
    at = {v.co.to_tuple(): i for i, v in enumerate(body.data.vertices)}
    k.paint_fields(body, lambda p, _: tuple(col[at[p.to_tuple()]]), lambda p, _: tuple(marks[at[p.to_tuple()]]))


# ---- 2. relief: scales, belly plates, muscles -------------------------------------------------------
def scales(depth: float):
    def relief(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        return sum(share * (height - 0.62) for share, height in scale_patches(co, n)) * depth
    return relief


def belly_plates(depth: float):
    """Broad plates across the belly, each a wide V with its point down in the middle, its lower edge lying over the next one like a
    roof tile, a soft seam down the middle."""
    def relief(co: np.ndarray, n: np.ndarray) -> np.ndarray:
        share = ease(0.40, 0.56, belly_share(co))
        side = np.sqrt(co[:, 0] ** 2 + POINT ** 2) - POINT
        v = (co[:, 2] - RISE * side - PLATE_0) / PLATE
        f = v - np.floor(v)
        lip = ease(0.0, 0.17, f) * ease(1.0, 0.86, f)  # a groove on both sides, wide enough for the picture to draw it clean
        top = 1.0 - 0.6 * ease(0.1, 1.0, f)  # thick at its lower edge, thin where it goes under the plate above
        seam = np.exp(-(co[:, 0] / 0.012) ** 2) * ease(1.08, 1.0, co[:, 2])
        return (lip * top - 0.30 * seam - 0.45) * depth * share
    return relief


def muscles() -> list:
    out = []
    for s in (1, -1):
        shoulder, elbow, wrist = (k.mirror(p, s) for p in ARM[:3])
        hip, knee, ankle = (k.mirror(p, s) for p in LEG[:3])
        out += [(shoulder.lerp(elbow, 0.35) + Vector((0.07 * s, -0.02, 0.03)), (0.11, 0.12, 0.13)),
                (elbow.lerp(wrist, 0.35) + Vector((0.05 * s, 0, 0)), (0.095, 0.10, 0.10)),
                (hip.lerp(knee, 0.35) + Vector((0.09 * s, -0.09, 0.02)), (0.13, 0.15, 0.16)),
                (knee + Vector((0, -0.11, 0.0)), (0.07, 0.06, 0.06)),
                (knee.lerp(ankle, 0.45) + Vector((0, 0.08, 0)), (0.08, 0.07, 0.09))]
    return out


def relief():
    return rk.together(rk.muscle(muscles(), depth=0.008), scales(0.012), belly_plates(0.006))


def shade(sh: k.Shader) -> None:
    """The belly's plates end in points: the pale runs furthest out at each plate's lower edge. Then how each kind of skin takes the light."""
    x = sh.math("SUBTRACT", sh.math("SQRT", sh.math("ADD", sh.math("MULTIPLY", sh.comp(0), sh.comp(0)), POINT ** 2)), POINT)
    v = sh.math("DIVIDE", sh.math("SUBTRACT", sh.math("SUBTRACT", sh.comp(2), PLATE_0), sh.math("MULTIPLY", x, RISE)), PLATE)
    f = sh.math("FRACT", v)
    points = sh.math("ADD", sh.masks[0], sh.math("MULTIPLY", sh.math("SUBTRACT", 0.45, f), 0.26))
    belly = sh.ramp(points, 0.45, 0.57)  # soft: the teal runs in between the points, as on the card
    line = sh.math("MULTIPLY", sh.ramp(sh.math("ABSOLUTE", sh.math("SUBTRACT", points, 0.5)), 0.015, 0.05, 1.0, 0.0), 0.2)
    sh.tint(belly, CREAM)
    sh.tint(sh.math("MULTIPLY", belly, sh.ramp(f, 0.70, 1.0)), CREAM_LINE, 0.62)  # each plate dips into the shade of the one above it
    sh.tint(line, TEAL_BACK)
    pale = sh.ramp(sh.masks[1], 0.1, 0.9)
    sh.tint(pale, (0.36, 0.62, 0.48), 0.85)
    sh.noise(sh.masks[2], size=0.16, amount=0.14)
    sh.rough(1.0, 0.56)
    sh.rough(sh.masks[2], 0.52)  # scales: a touch of satin (under 0.5 is wet plastic)
    sh.rough(sh.math("MAXIMUM", belly, pale), 0.66)


# ---- 3. hard parts ----------------------------------------------------------------------------------
def palette_materials() -> tuple:
    """(what the shape file paints with, the materials that ship)."""
    paints = k.materials({name: (colour, 0.5, 0.0, 0.0) for name, (_, colour) in PAINTS.items()})
    ship = k.materials({f"{name}_": ({"M_Eye": EYE_LIGHT, "M_Blade": BLADE}.get(name, (1.0, 1.0, 1.0)), *FINISH[name]) for name in FINISH})
    return paints, ship


def settle_paint(body, parts: list, ship: dict) -> None:
    """Gives every hard part the material it shares (PAINTS) and its own colour by vertex: its paint, or the kit's soft shade where it
    meets the skin, times its colour."""
    k.contact_shade(body, parts)
    for ob in parts:
        me = ob.data
        paint = me.color_attributes[k.PART_PAINT]
        used = [PAINTS[m.name] for m in me.materials]
        if len({material for material, _ in used}) != 1:
            raise RuntimeError(f"{ob.name}: its paints need one material, not {used}")
        colour_of = {}
        for face in me.polygons:
            for i in face.vertices:
                colour_of[i] = used[face.material_index][1]
        for i, colour in colour_of.items():
            now = paint.data[i].color
            paint.data[i].color = (*(now[a] * colour[a] for a in range(3)), 1.0)
        me.materials.clear()
        me.materials.append(ship[used[0][0] + "_"])


# ---- 4. skeleton ------------------------------------------------------------------------------------
def extra_bones() -> list:
    """The fins and the feather swing on their own, and the face plays: each eye, the screwed-up pair, the smile, the struck mouth."""
    out = []
    for s, side in ((1, "L"), (-1, "R")):
        root, eye = k.mirror(shape.FIN_ROOT, s), k.mirror(shape.EYE_AT, s)
        out += [(f"fin.{side}", tuple(root), tuple(root + Vector((0.16 * s, 0.04, 0.06))), "head"),
                (f"glow.{side}", tuple(eye), tuple(eye + Vector((0, 0, 0.05))), "head")]
    root = Vector(shape.PLUME_ROOT)
    out.append(("plume", tuple(root), tuple(root + Vector((-0.09, 0.0, 0.14))), "head"))
    return out + [(bone, tuple(shape.MOUTH_AT), tuple(shape.MOUTH_AT + Vector((0, 0, 0.05))), "head") for bone in ("smile", "oof")] + [
        ("squint", (0, shape.EYE_AT.y, shape.EYE_AT.z), (0, shape.EYE_AT.y, shape.EYE_AT.z + 0.05), "head")]


TAIL_JOINTS = (0, 2, 4, 5, 6, 8, 10, 12, 14)  # the points of its middle line the tail bends at: eight bones
SPECS, LEGS = k.biped_bones(shape.SPINE, ARM, LEG, [tuple(TAIL[i]) for i in TAIL_JOINTS], extra_bones())
TAIL_BONES = k.tail_bones(SPECS)

# ---- 5. moves with weight ---------------------------------------------------------------------------
# A pose is (turns, places, sizes). Three of the sizes are no bones: "tall" squashes and stretches the body, keeping its volume;
# "eyes" is how far open the eyes are; "slant" tips them (degrees: + is brave, their inner ends low; - is hurt, their inner ends high).
IDLE_FRAMES = 90


def idle_pose(t: float) -> tuple:
    """A big belly breathing slowly, the weight going from foot to foot, the sword and the shield settling a beat late, the fins
    and the feather trailing, a slow wave down the tail, the light in its eyes swelling with the breath: it never blinks (TitanLids.NEVER)."""
    w = 2 * math.pi * t
    b = math.sin(2 * w)  # two breaths, one sway
    rot = {
        "hips": (0, 2.6 * math.sin(w), 2.4 * math.sin(w - 0.2)),
        "spine": (1.2 * b, -1.4 * math.sin(w), 0),
        "chest": (-3.0 * math.sin(2 * w - 0.3), -1.4 * math.sin(w - 0.2), -2.0 * math.sin(w - 0.4)),
        "neck": (1.2 * math.sin(2 * w - 0.7), 0, 0),
        "head": (2.2 * math.sin(2 * w - 1.0), -2.4 * math.sin(w - 0.6), 5.0 * math.sin(w - 0.7)),
        "upperarm.L": (3.0 * math.sin(2 * w - 0.6), -4.0 * math.sin(2 * w - 0.4), 0),
        "upperarm.R": (2.6 * math.sin(2 * w - 0.8), 4.0 * math.sin(2 * w - 0.4), 0),
        "forearm.L": (-4.0 * math.sin(2 * w - 1.0), 0, 0),
        "forearm.R": (-3.4 * math.sin(2 * w - 1.2), 0, 0),
        "hand.L": (4.0 * math.sin(2 * w - 1.6), 0, 0),
        "hand.R": (2.4 * math.sin(2 * w - 1.7), 0, 0),
        "fin.L": (0, 0, 9.0 * math.sin(2 * w - 1.8)), "fin.R": (0, 0, -9.0 * math.sin(2 * w - 1.8)),
        "plume": (9.0 * math.sin(2 * w - 2.0), 5.0 * math.sin(w - 1.2), 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (1.4 * math.sin(2 * w - 0.45 * i), 0, 4.6 * math.sin(w - 0.5 * i))
    loc = {"hips": (0.022 * math.sin(w), 0, -0.010 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {"tall": 1.0 + 0.028 * b, "eyes": 1.0 + 0.03 * b, "slant": 0.0}


# One clip tells all three of its moves (the fight plays this one for each): it ducks behind its shield (deflect), throws itself forward
# with the sword (rush) and drives its visor at the foe, eyes wide (beam). The blade is furthest forward at frame 9 (0.30 s), when the fight's
# hit lands. After that nothing stands still: it is carried past, bounces back, shows its shield and sinks into its feet.
ATTACK_FRAMES = 34
ATTACK_KEYS = [
    (0, {}, {}, {"tall": 1.0, "eyes": 1.0, "slant": 0}),
    (5, {"hips": (4, 0, 8), "spine": (6, 0, 9), "chest": (8, 0, 14), "neck": (4, 0, -10), "head": (8, 0, -20),
         "upperarm.L": (-60, -20, 5), "forearm.L": (-35, 0, 0), "hand.L": (40, 0, 0),
         "upperarm.R": (-38, 6, 20), "forearm.R": (-28, 0, 14), "hand.R": (32, 0, -36)},
     {"hips": (0, 0.055, -0.085)}, {"tall": 0.87, "eyes": 0.9, "slant": 16}),
    (7, {"hips": (6.5, 0, -2), "spine": (8, 0, 3), "chest": (10.5, 0, 4), "neck": (-1, 0, -1), "head": (-4, 0, -3),
         "upperarm.L": (-47, 1, -3), "forearm.L": (-52, 0, 3), "hand.L": (82, 0, 35),
         "upperarm.R": (-23, 9, 8), "forearm.R": (-29, 0, 9), "hand.R": (27, 0, -15)},
     {"hips": (0, -0.05, -0.068)}, {"tall": 1.0, "eyes": 1.0, "slant": 15}),
    (9, {"hips": (9, 0, -12), "spine": (10, 0, -4), "chest": (13, 0, -7), "neck": (-5, 0, 8), "head": (-15, 0, 14),
         "upperarm.L": (-49, -30, -43), "forearm.L": (-32, 0, -4), "hand.L": (89, 0, 64),
         "upperarm.R": (-8, 25, -4), "forearm.R": (-30, 0, 4), "hand.R": (22, 0, 6)},
     {"hips": (0, -0.185, -0.060)}, {"tall": 1.13, "eyes": 1.08, "slant": 14}),
    (13, {"hips": (11, 0, -15), "spine": (10, 0, -5), "chest": (14, 0, -8), "neck": (-4, 0, 9), "head": (-12, 0, 18),
          "upperarm.L": (-2, -14, -18), "forearm.L": (-52, 0, -25), "hand.L": (66, 0, -20),
          "upperarm.R": (0, 27, -10), "forearm.R": (-28, 0, 2), "hand.R": (18, 0, 10)},
     {"hips": (0, -0.170, -0.095)}, {"tall": 0.94, "eyes": 1.05, "slant": 12}),
    (18, {"hips": (-3, 0, 4), "spine": (-4, 0, 5), "chest": (-6, 0, 8), "neck": (0, 0, -4), "head": (4, 0, -8),
          "upperarm.L": (4, -26, 0), "forearm.L": (-24, 0, 0), "hand.L": (14, 0, 0),
          "upperarm.R": (-5, 15, 0), "forearm.R": (-15, 0, 4), "hand.R": (17, 0, -2)},
     {"hips": (0, 0.03, -0.02)}, {"tall": 1.07, "eyes": 0.85, "slant": 8}),
    (23, {"hips": (2, 0, -2), "spine": (3, 0, -3), "chest": (5, 0, -5), "head": (-3, 0, 6),
          "upperarm.L": (-8, 6, 0), "forearm.L": (-8, 0, 0), "hand.L": (12, 0, 0),
          "upperarm.R": (-26, 2, 8), "forearm.R": (-22, 0, 6), "hand.R": (22, 0, -8)},
     {"hips": (0, -0.012, -0.05)}, {"tall": 0.945, "eyes": 1.0, "slant": 3}),
    (28, {"hips": (-1, 0, 1), "spine": (-2, 0, 2), "chest": (-5, 0, 5), "head": (4, 0, -6),
          "upperarm.L": (4, -5, 0), "forearm.L": (-4, 0, 0), "hand.L": (-6, 0, 0),
          "upperarm.R": (-7, -3, 2), "forearm.R": (-6, 0, 0), "hand.R": (5, 0, 0)},
     {"hips": (0, 0.006, -0.004)}, {"tall": 1.025, "eyes": 1.0, "slant": 0}),
    (34, {}, {}, {"tall": 1.0, "eyes": 1.0, "slant": 0}),
]


def trailing(rot: dict, keys: list, frame: float, tail: float) -> dict:
    """What hangs loose follows the chest a beat later: the tail as a whip, the fins folding back, the feather bending."""
    chain = {bone: (1.4 * i, -0.14 - 0.04 * i, -tail * (0.5 + 0.12 * i)) for i, bone in enumerate(TAIL_BONES, start=1)}
    k.follow(rot, keys, frame, "chest", chain)
    fade = k.settled(keys, frame, 3)

    def push(late: float) -> float:  # how fast the chest goes down, `late` frames ago
        return (k.spline(keys, frame - late, "chest") - k.spline(keys, frame - late - 3, "chest")) * fade
    fold = 32.0 * math.tanh(2.2 * push(1.5) / 32.0)  # a fin folds back, never into the helmet
    for s, side in ((1, "L"), (-1, "R")):
        rot[f"fin.{side}"] = (0, 0, s * fold)
    rot["plume"] = (-38.0 * math.tanh(2.6 * push(2.5) / 38.0), 0, 0)
    return rot


def open_mouth(loc: dict, share: float) -> None:
    """Takes the smile in and lets the round mouth out: 0 smiles, 1 is wide open."""
    loc["smile"] = (0, 0.03 * share, 0)
    loc["oof"] = (0, -shape.OOF_IN * share, 0)


def shut_eyes(loc: dict, share: float) -> None:
    """Takes the round eyes in behind the glass and brings the screwed-up ones ("> <") out: 0 is open, 1 is shut tight."""
    for side in "LR":
        loc[f"glow.{side}"] = (0, shape.EYE_IN * share, 0)
    loc["squint"] = (0, -shape.EYE_IN * share, 0)


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    open_mouth(loc, k.smoothstep(5.0, 7.0, frame) * k.smoothstep(16.0, 14.0, frame))  # it shouts as it strikes
    rot = trailing(rot, ATTACK_KEYS, frame, 0.6)
    # A belly bigger than the usual one: the sword arm swings wider past it, or the pommel goes into the skin.
    wider = 90.0 * max(0.0, K["belly_size"] - 1.0) * k.smoothstep(5.0, 9.0, frame) * k.smoothstep(18.0, 13.0, frame)
    if wider > 0.0:
        x, y, z = rot.get("upperarm.L", (0, 0, 0))
        rot["upperarm.L"] = (x, y - wider, z)
    return rot, loc, scale


HIT_FRAMES = 24
HIT_KEYS = [  # struck: knocked back on its heels, flat, its arms flung wide, then a shake of the head and the shield up again
    (0, {}, {}, {"tall": 1.0, "eyes": 1.0, "slant": 0}),
    (3, {"hips": (-11, 0, -7), "spine": (-11, 0, -7), "chest": (-14, 0, -10), "neck": (5, 0, 7), "head": (13, 0, 14),
         "upperarm.L": (24, -24, 0), "forearm.L": (-22, 0, 0), "hand.L": (8, 18, 0), "upperarm.R": (-16, 30, 0), "forearm.R": (-20, 0, 0), "hand.R": (30, 0, 0)},
     {"hips": (0, 0.135, -0.07)}, {"tall": 0.86, "eyes": 1.0, "slant": 0}),
    (7, {"hips": (-7, 0, -4), "spine": (-8, 0, -5), "chest": (-11, 0, -9), "neck": (4, 0, 4), "head": (19, 0, 8),
         "upperarm.L": (18, -20, 0), "forearm.L": (-26, 0, 0), "hand.L": (6, 14, 0), "upperarm.R": (-24, 18, 6), "forearm.R": (-28, 0, 4), "hand.R": (44, 0, 0)},
     {"hips": (0, 0.145, -0.06)}, {"tall": 1.07, "eyes": 1.0, "slant": 0}),
    (11, {"hips": (3, 0, 1), "spine": (4, 0, 2), "chest": (7, 0, 3), "neck": (-2, 0, -6), "head": (-3, 0, -20),
          "upperarm.L": (-4, -10, 0), "forearm.L": (-14, 0, 0), "upperarm.R": (-30, 6, 10), "forearm.R": (-26, 0, 8), "hand.R": (40, 0, -4)},
     {"hips": (0, 0.02, -0.075)}, {"tall": 0.93, "eyes": 1.0, "slant": 0}),
    (15, {"hips": (1, 0, -1), "spine": (1, 0, -1), "chest": (2, 0, -3), "neck": (1, 0, 5), "head": (3, 0, 17),
          "upperarm.L": (3, 4, 0), "forearm.L": (-6, 0, 0), "upperarm.R": (-22, 2, 8), "forearm.R": (-18, 0, 6), "hand.R": (24, 0, 0)},
     {"hips": (0, -0.006, -0.02)}, {"tall": 1.035, "eyes": 0.95, "slant": -8}),
    (19, {"chest": (2, 0, 1.5), "neck": (0, 0, -2), "head": (1, 0, -8),
          "upperarm.L": (-2, -3, 0), "upperarm.R": (-9, 0, 3), "forearm.R": (-8, 0, 2), "hand.R": (9, 0, 0)},
     {"hips": (0, 0.0, -0.016)}, {"tall": 0.985, "eyes": 1.0, "slant": 0}),
    (24, {}, {}, {"tall": 1.0, "eyes": 1.0, "slant": 0}),
]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    # The smile goes in and the struck mouth comes out at once, and back again as it shakes itself.
    open_mouth(loc, k.smoothstep(0.0, 2.0, frame) * k.smoothstep(18.0, 15.0, frame))
    shut_eyes(loc, k.smoothstep(0.5, 2.5, frame) * k.smoothstep(17.0, 14.5, frame))
    return trailing(rot, HIT_KEYS, frame, 1.3), loc, scale


WALK_FRAMES = 33


def walk_pose(t: float) -> tuple:
    """A heavy waddle, leaning into it: down on every step and up between them, the belly rolling over the standing leg, the shield and
    the sword countering it, the tail and the fins streaming behind."""
    rot, loc, _ = k.biped_walk(t, swing=25, fold=58, bob=0.050, sink=0.050, arm_swing=22, sway=0.095, tail=TAIL_BONES, tail_swing=6.5)
    w = 2 * math.pi * t
    beat = math.cos(2 * w)  # 1 as the body rides highest
    rot["hips"] = (3, 14 * math.cos(w), -6 * math.sin(w))
    rot["spine"] = (7, -5 * math.cos(w), 5 * math.sin(w))
    rot["chest"] = (5 - 2.5 * math.cos(2 * w - 0.5), -5 * math.cos(w - 0.3), 13 * math.sin(w))
    rot["head"] = (-9 - 5.5 * math.cos(2 * w - 1.1), -6.0 * math.cos(w - 0.7), -10 * math.sin(w - 0.2))
    for up, side in ((max(0.0, math.cos(w)) ** 2, "L"), (max(0.0, -math.cos(w)) ** 2, "R")):  # each foot well clear of the ground as it comes through
        for bone, more in (("thigh", -31), ("shin", 46), ("foot", -19)):
            turn = rot[f"{bone}.{side}"]
            rot[f"{bone}.{side}"] = (turn[0] + more * up, *turn[1:])
    turn = rot[TAIL_BONES[0]]
    rot[TAIL_BONES[0]] = (turn[0], turn[1], turn[2] - 6)  # carried out to its side, clear of the sword
    rot["upperarm.R"] = (-14 - 18 * math.sin(w), 9, 0)  # the shield rides at the belly, out of the way of the knee
    rot["upperarm.L"] = (15 * math.sin(w), -13, 0)  # the sword hand swings less and wider: its pommel passes outside the thigh
    rot["forearm.L"] = (-12 - 8 * math.sin(w - 0.6), 0, 0)
    rot["forearm.R"] = (-14 + 12 * math.sin(w - 0.6), 0, 0)
    for s, side in ((1, "L"), (-1, "R")):
        rot[f"fin.{side}"] = (0, 0, s * (12 + 9 * math.cos(2 * w - 1.4)))
    rot["plume"] = (-14 + 11 * math.cos(2 * w - 1.7), 5 * math.sin(w - 0.8), 0)
    return rot, loc, {"tall": 1.0 + 0.06 * beat, "eyes": 1.0, "slant": 4}


def faces(rig, moves: dict) -> None:
    """Keys what no whole-bone size can say: the body's squash and stretch (its spine grows as it thins; the neck takes it back, a
    helmet is steel) and the eyes, opened, narrowed and slanted on the glass. moves: {clip: (pose function, frames, loops)}."""
    spine, neck = rig.pose.bones["spine"], rig.pose.bones["neck"]
    for name, (pose, frames, loops) in moves.items():
        rig.animation_data.action = bpy.data.actions[name]
        for frame in range(frames + 1):
            sizes = pose((frame % frames if loops else frame) / frames)[2]
            tall, thin = sizes["tall"], sizes["tall"] ** -0.5
            spine.scale, neck.scale = (thin, tall, thin), (1 / thin, 1 / tall, 1 / thin)
            for pb in (spine, neck):
                pb.keyframe_insert("scale", frame=frame, group=pb.name)
            for s, side in ((1, "L"), (-1, "R")):
                eye = rig.pose.bones[f"glow.{side}"]
                rest = eye.bone.matrix_local.to_quaternion()
                out = Vector((s * shape.EYE_AT.x, shape.EYE_AT.y - shape.HEAD_C.y, 0)).normalized()  # square to the glass there
                turn = Quaternion(out, math.radians(-s * sizes["slant"]))
                eye.rotation_quaternion = rest.inverted() @ turn @ rest
                wide = 1.0 + 0.28 * max(0.0, 1.0 - sizes["eyes"])
                eye.scale = (wide, max(0.1, sizes["eyes"]), 1.0)
                eye.keyframe_insert("rotation_quaternion", frame=frame, group=eye.name)
                eye.keyframe_insert("scale", frame=frame, group=eye.name)


STANDS = 9.0  # a foot lower than this counts as standing: every foot, always
## The steps it takes inside a move: the foot, then where it is by frame (metres from where it stands; between them it swings over).
## It stamps into the strike as the blade shoots forward, and is knocked a step back when it is struck.
STEPS = {"attack": ("L", [(2, (0, 0, 0)), (5, (0, -0.03, 0.10)), (9, (0, -0.25, 0)), (14, (0, -0.25, 0)), (17, (0, -0.12, 0.08)), (20, (0, 0, 0))]),
         "hit": ("R", [(0, (0, 0, 0)), (2, (0, 0.08, 0.05)), (4, (0, 0.17, 0)), (11, (0, 0.17, 0)), (13, (0, 0.08, 0.06)), (15, (0, 0, 0))])}
FLOOR = shape.LEG[3][2]  # the toe's height at rest
MOVES = ["walk", "attack", "hit", "idle"]


def step(rig, move: str, side: str, places: list) -> float:
    """Takes a planted foot along its places (STEPS), its leg bending to follow, its toes up while it is in the air. Returns how far
    a place lay out of the leg's reach at worst: more than a centimetre stops the build."""
    leg = [rig.pose.bones[f"{part}.{side}"] for part in ("thigh", "shin", "foot")]
    rig.animation_data.action = bpy.data.actions[move]
    worst = 0.0
    for frame in range(places[0][0], places[-1][0] + 1):
        bpy.context.scene.frame_set(frame)
        i = max(j for j, (at, _) in enumerate(places[:-1]) if at <= frame)
        (f0, a), (f1, b) = places[i], places[i + 1]
        off = Vector(a).lerp(Vector(b), k.smoothstep(0.0, 1.0, (frame - f0) / (f1 - f0)))
        toes = Quaternion((1, 0, 0), math.radians(-160.0 * off.z))  # 16 degrees up when it is 10 cm high
        worst = max(worst, k._reach(*leg, leg[1].tail + off, toes @ leg[2].matrix.to_quaternion()))
        for pb in leg:
            pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
            pb.keyframe_insert("location", frame=frame, group=pb.name)
    if worst > 0.01:
        raise RuntimeError(f"{move}: the {side} foot steps {worst:.3f} m out of its leg's reach")
    return round(worst, 4)


def clips(rig, body) -> None:
    k.build_clips(rig, idle_pose, k.sampled(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": k.sampled(hit_pose, HIT_FRAMES), "walk": k.sampled(walk_pose, WALK_FRAMES, loop=True)})
    faces(rig, {"idle": (idle_pose, IDLE_FRAMES, True), "walk": (walk_pose, WALK_FRAMES, True),
                "attack": (attack_pose, ATTACK_FRAMES, False), "hit": (hit_pose, HIT_FRAMES, False)})
    # It stands its ground in all but the walk: however the body goes, both feet stay where they stood.
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, STANDS, FLOOR, release=1))
    print("steps, out of reach (m):", {move: step(rig, move, *STEPS[move]) for move in STEPS})
    print("feet raised to the ground (m):", k.lift_feet(rig, MOVES, LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, MOVES, LEGS))


## How deep a held thing may sink into the skin (metres): a brush of the belly shows no more than this.
SINK = 0.012


def check_held(rig, body, held: dict) -> None:
    """Fails the build when, in any frame of any move, the sword or the shield goes into the body (its own arm apart) or under the ground."""
    scene = bpy.context.scene
    names = {g.index: g.name for g in body.vertex_groups}
    lead = {}
    for v in body.data.vertices:
        lead[v.index] = names[max(v.groups, key=lambda g: g.weight).group] if v.groups else ""
    around = {bone: [p.vertices[:] for p in body.data.polygons
                     if not any(lead[i] in (bone, bone.replace("hand", "forearm")) for i in p.vertices)] for bone in held}
    # Its own arm is left out, so the skin has a cut edge there: what lies past that edge is outside, whichever way the edge faces.
    edge = {bone: {i for i, name in lead.items() if name in (bone, bone.replace("hand", "forearm"))} for bone in held}
    for bone in held:
        rim = {i for p in body.data.polygons if any(j in edge[bone] for j in p.vertices) for i in p.vertices}
        edge[bone] = {n for n, corners in enumerate(around[bone]) if any(i in rim for i in corners)}
    worst = []
    for move in MOVES:
        rig.animation_data.action = bpy.data.actions[move]
        first, last = (int(x) for x in rig.animation_data.action.frame_range)
        for frame in range(first, last + 1):
            scene.frame_set(frame)
            posed = body.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
            at = [v.co.copy() for v in posed.vertices]
            for bone, parts in held.items():
                skin = BVHTree.FromPolygons(at, around[bone])
                pose = rig.pose.bones[bone].matrix @ rig.data.bones[bone].matrix_local.inverted()
                for ob in parts:
                    for v in ob.data.vertices:
                        p = pose @ v.co
                        near, out, face, d = skin.find_nearest(p, 0.2)  # skin further off cannot be round it
                        deep = d if near is not None and face not in edge[bone] and (p - near).dot(out) < 0.0 else 0.0
                        if deep > SINK or p.z < -0.002:
                            worst.append((max(deep, -p.z), f"{move} frame {frame}: {ob.name} {deep * 100:.1f} cm in the body, {p.z * 100:.1f} cm high"))
    rig.animation_data.action = bpy.data.actions["idle"]
    scene.frame_set(0)
    if worst:
        raise RuntimeError(f"held things collide at {len(worst)} points, the worst: " + "; ".join(w for _, w in list({w.split(':')[0]: (d, w) for d, w in sorted(worst)}.values())[::-1][:8]))
    print("the sword and the shield stay clear of the body and the ground in every frame")


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    paints, ship = palette_materials()
    body = k.soft_body("Diamondknite", shape.body_blobs(K), shape.VOXEL, shape.TRI_BUDGET_BODY, relax=shape.RELAX, shape=lambda ob: shape.shape(ob, K))
    k.iron_folds(body)
    paint_body(body)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.56, ao=0.5, top=0.08, relief=relief())
    made = {name: getattr(shape, name)(body, paints, K) for name in ("helmet", "armour", "claws", "sword", "shield")}
    on_bones: dict = {}
    for groups in made.values():
        for bone, parts in groups.items():
            on_bones.setdefault(bone, []).extend(parts)
    parts = [ob for obs in on_bones.values() for ob in obs]
    settle_paint(body, parts, ship)
    for name, material in paints.items():
        material.name = "Paint" + name  # the names go to the materials that ship: the game looks them up
    for material in ship.values():
        material.name = material.name.rstrip("_")
    rig = k.build_rig("Diamondknite", SPECS)
    k.skin_body(body, rig)
    k.merge_groups(body, {bone[0]: "head" for bone in extra_bones()})
    ride = on_bones.pop("ride")
    bone_of = nk.ride_heaviest(body, [ob for ob in ride if shape.SEAT not in ob])  # each plate rides one bone: it never bends with the skin
    bone_of.update({ob.name: bone for bone, obs in on_bones.items() for ob in obs})
    for ob in ride:
        if shape.SEAT in ob:  # and a stone goes with the plate it is set in
            k.ride(ob, {bone_of[ob[shape.SEAT]]: 1.0})
    k.attach_parts(body, on_bones)
    clips(rig, body)
    held = {"hand.L": made["sword"]["hand.L"], "hand.R": made["shield"]["hand.R"]}
    check_held(rig, body, {bone: [ob for ob in obs if not ob.name.startswith(shape.IN_THE_FIST)] for bone, obs in held.items()})
    k.finish(TITAN_ID, a, body, rig, parts)


main()
