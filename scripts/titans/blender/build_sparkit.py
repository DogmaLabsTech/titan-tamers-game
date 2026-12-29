"""Builds Sparkit (the static kitten, Voltjaw's first stage) in headless Blender and exports it as a GLB.

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_sparkit.py -- \
      --out assets/titans/sparkit.glb --blend-dir <scratch folder>
The shape is sparkit_shape.py, the shared steps titan_kit.py, the arcs storm_kit.py; the recipe is docs/titan-bar.md.

From the card: a fluffy, long-haired kitten whose fur stands on end with static: a big round head as wide as the whole
body, a thick ruff of cheek fur, wide low ears, a short body that all but hides in its fringe, big soft paws and a plume of
a tail that curls over at the top. Honey orange on brow, crown and back, a cream face with a jagged blaze and two brow dots,
cream chest and tail tip, lilac shade low down and under every lock. Big dark glossy eyes, a cyan glint of static on their
outer side and a smiling cheek line under each; gold lightning whiskers with dark edges, pink-lined ears, cyan and gold crackles.
The coat, the eyes, the whiskers and the static come from a player's Sparkit (CREDITS.md).
0.88 m to the ear tips, the plume just under them (the game scales a titan by its whole box); front faces -Y.

Moves with weight, sampled on every frame, paws held where they stand (they only spread a little as the body squashes): `idle` (2 s: breathing, the plume swishing, an ear
flick, a head tilt), `attack` (1.5 s, Thunder Zap: a crouch back with brows drawn down and the static swelling, a quick far
zip forward with a "mrow!", a landing that squashes and shakes itself, a hop back), `hit` (0.7 s: eyes screwed up, knocked back
off its feet, the fur shaken straight, a hop home) and `walk` (0.67 s: a light trot, leaning into it). In all of them the body
squashes and stretches; in all but the calm `idle`, ears, crown, cheeks, bib and plume trail behind it on springs.
"""

import math
import os
import sys
from collections.abc import Callable

import bmesh
import bpy
from mathutils import Vector, geometry
from mathutils.kdtree import KDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import relief_kit as rk  # noqa: E402  (found next to this script)
import sparkit_shape as shape  # noqa: E402
import storm_kit as st  # noqa: E402
import titan_kit as k  # noqa: E402
from sparkit_shape import EAR_BASE, EAR_TIP, EYE, EYE_SIZE, FRONT, HEAD, HIND, MUZZLE, TAIL, TOE, sx  # noqa: E402

TITAN_ID = "sparkit"
PALETTE = {  # name: (linear colour, roughness, metallic, emission)
    "M_Iris": ((0.056, 0.027, 0.104), 0.3, 0.0, 0.0),
    "M_Pupil": ((0.009, 0.004, 0.019), 0.3, 0.0, 0.0),
    "M_Glint": ((1.0, 1.0, 1.0), 0.2, 0.0, 1.0),
    "M_Dark": ((0.012, 0.002, 0.008), 0.8, 0.0, 0.0),
    "M_Nose": ((0.73, 0.073, 0.102), 0.52, 0.0, 0.0),
    "M_Bolt": ((1.0, 1.0, 1.0), 0.8, 0.0, 0.0),
    "M_BoltCore": ((1.0, 0.52, 0.022), 0.65, 0.0, 1.1),
    "M_Arc": ((0.002, 0.566, 1.0), 0.65, 0.0, 1.89),
}
HONEY = Vector((0.588, 0.168, 0.022))
VIOLET = Vector((0.164, 0.092, 0.265))
MAUVE = Vector((0.275, 0.116, 0.196))
CREAM = (0.945, 0.603, 0.255)
PAW = Vector((0.463, 0.438, 0.626))
EYE_CYAN = (0.08, 0.51, 0.73)

TRI_BUDGET_BODY = 15500


# ---- 1. paint --------------------------------------------------------------------------------
def on_tail(co: Vector) -> float:
    return max(k.smoothstep(0.27, 0.33, co.y) * k.smoothstep(0.24, 0.30, co.z), k.smoothstep(0.12, 0.15, co.y) * k.smoothstep(0.66, 0.70, co.z))


def on_head(co: Vector) -> float:
    return k.smoothstep(0.40, 0.46, co.z) * (1.0 - on_tail(co))


def scalloped(co: Vector) -> float:
    """The height on the plume, its lines round it running in scallops, as the card's bands of colour do."""
    return co.z + 0.035 * abs(math.sin(2.5 * math.atan2(co.x, co.y - 0.40)))


def base_colour(co: Vector, n: Vector) -> tuple:
    """Warm brow, violet collar and a pool of cream at the end of the plume."""
    x, y, z = abs(co.x), co.y, co.z
    face = k.smoothstep(0.04, -0.26, y) * k.smoothstep(0.37, 0.55, z)
    saddle = k.smoothstep(0.30, 0.48, z) * k.smoothstep(0.25, 0.04, x)
    c = VIOLET.lerp(MAUVE, k.smoothstep(0.12, 0.37, z))
    c = c.lerp(HONEY, max(face * k.smoothstep(0.32, 0.09, x), saddle * 0.74))
    collar = k.smoothstep(0.47, 0.35, z) * k.smoothstep(0.27, 0.35, z)
    c = c.lerp(VIOLET, collar * k.smoothstep(0.06, -0.16, y))
    c = c.lerp(MAUVE, k.smoothstep(0.70, 0.85, z) * k.smoothstep(0.15, 0.04, x))
    plume = VIOLET.lerp(MAUVE, k.smoothstep(0.44, 0.69, z))
    plume = plume.lerp(Vector(CREAM), k.smoothstep(0.62, 0.82, scalloped(co) + 0.03 * n.z))
    c = c.lerp(plume, on_tail(co))
    return tuple(c.lerp(PAW, k.smoothstep(0.10, 0.038, z)))


def masks(co: Vector, n: Vector) -> tuple:
    """Cream cheek and bib, pink ear lining, cool light on the edges of the coat."""
    x, y, z = abs(co.x), co.y, co.z
    cheek = math.hypot((x - 0.083) / 0.188, (z - 0.473) / 0.096)
    muzzle = k.smoothstep(1.30, 0.76, cheek) * k.smoothstep(-0.04, -0.19, y)
    bib = k.smoothstep(-0.13, -0.213, y) * k.smoothstep(0.35, 0.29, z) * k.smoothstep(0.116, 0.18, z)
    bib *= k.smoothstep(0.19, 0.11, x)
    way = EAR_TIP - EAR_BASE
    p = Vector((x, y, z)) - EAR_BASE
    along = p.dot(way) / way.length_squared
    width = 0.086 - 0.057 * along
    inner = k.smoothstep(width + 0.022, width - 0.022, (p - way * along).length)
    inner *= k.smoothstep(-0.12, 0.15, along) * k.smoothstep(1.0, 0.74, along) * k.smoothstep(-0.12, -0.54, n.y)
    inner *= k.smoothstep(-0.192, -0.17, y) * k.smoothstep(0.69, 0.715, z)  # leave the tufts in front unpainted
    rim = max(k.smoothstep(0.155, 0.26, x) * k.smoothstep(0.065, 0.21, z), k.smoothstep(0.415, 0.534, y))
    return max(muzzle, bib), inner, rim


def coat(co: Vector, n: Vector) -> float:
    """1 where the fur lies in locks: short on the face, none on the ears' insides and the soles."""
    face = k.smoothstep(-0.16, -0.27, co.y) * k.smoothstep(0.40, 0.45, co.z) * k.smoothstep(0.25, 0.16, abs(co.x))
    ear = k.smoothstep(0.70, 0.76, co.z) * k.smoothstep(0.09, 0.12, abs(co.x)) * (1.0 - on_tail(co))
    return (1.0 - 0.85 * max(face, ear)) * k.smoothstep(0.03, 0.07, co.z)


def comb(co: Vector, n: Vector) -> Vector:
    """The way the coat lies: out from the face, down the sides and back of the head, swept over the crown, up the plume, back and down the body."""
    if on_tail(co) > 0.5:
        i = min(range(len(TAIL) - 1), key=lambda j: (co - (Vector(TAIL[j][0]) + Vector(TAIL[j + 1][0])) / 2).length)
        return Vector(TAIL[i + 1][0]) - Vector(TAIL[i][0])
    if on_head(co) > 0.5:
        if co.z > 0.7:
            return Vector((0.6, 0.6, 0.0))
        out = co - Vector((0.0, -0.36, 0.52))
        face = Vector((out.x, max(out.y, 0.0) * 0.6, out.z - 0.10 * k.smoothstep(0.7, 0.5, co.z))).normalized()
        return face.lerp(Vector((0.0, 0.45, -0.9)), k.smoothstep(-0.24, -0.12, co.y))
    return rk.combed(co, n)


MARKS: dict = {}  # where the blaze, the brow dots and the lines between the toes lie on the skin (find_marks, before the bake)
TOE_LINE = (0.032, 0.013, 0.053)


def find_marks(body) -> None:
    bvh = k.body_bvh(body)
    for name, way in (("blaze", (0, -1, 0.29)), ("blaze.L", (0.18, -1, 0.30)), ("blaze.R", (-0.18, -1, 0.30)), ("brow.L", (0.48, -1, 0.61)), ("brow.R", (-0.48, -1, 0.61))):
        MARKS[name] = k.surface(bvh, HEAD, Vector(way))
    for paw, toe in (("front", FRONT[3]), ("hind", HIND[3])):
        for s in (1, -1):
            for gap in (TOE / 2, -TOE / 2):
                inside = sx(toe, s) + Vector((gap, 0.03, 0.012))
                MARKS[f"toe.{paw}{s}{gap}"] = k.surface(bvh, inside, Vector((0, -1, 0.1)))


def shade(sh: k.Shader) -> None:
    sh.fuzz(1.0, amount=0.75)  # full, its halo burns out at noon
    sh.tint(sh.masks[0], CREAM, 0.65)
    sh.region(0, CREAM, width=0.51)
    # Stop the projected markings at the face and paws, clear of the plume and fringe behind them.
    front = sh.ramp(sh.comp(1), -0.16, -0.26)
    for name, half, turn in (("blaze", (0.036, 0.106), 0), ("blaze.L", (0.021, 0.063), -20), ("blaze.R", (0.021, 0.063), 20),
                             ("brow.L", (0.017, 0.025), -30), ("brow.R", (0.017, 0.025), 30)):
        at, n = MARKS[name]
        sh.tint(sh.math("MULTIPLY", front, sh.oval(at, n, half, turn, soft=0.19)), CREAM)
    toes = sh.ramp(sh.comp(2), 0.064, 0.048)
    for name in (name for name in MARKS if name.startswith("toe.")):
        at, n = MARKS[name]
        sh.tint(sh.math("MULTIPLY", toes, sh.oval(at, n, (0.0045, 0.022), soft=0.4)), TOE_LINE, 0.91)
    sh.tint(sh.edge(1, 0.25), (0.108, 0.016, 0.045))
    pink = sh.ramp(sh.masks[1], 0.63, 0.875)
    sh.tint(pink, (0.686, 0.071, 0.09))
    sh.tint(sh.math("MULTIPLY", pink, sh.ramp(sh.comp(2), 0.73, 0.86)), (0.263, 0.019, 0.051), 0.87)
    sh.plain(sh.edge(1, 0.4), amount=0.7)
    sh.rough(sh.edge(1, 0.4), 0.7)
    sh.tint(sh.groove(-0.35, -0.95), tuple(VIOLET), 0.08)
    sh.fur(sh.math("SUBTRACT", 1.0, sh.edge(1, 0.4)), length=0.075, width=0.012, dark=0.07, light=0.10, depth=0.0012, patchy=0.3)
    sh.noise(1.0, size=0.15, amount=0.03)
    sh.add_glow(sh.masks[2], (0.004, 0.060, 0.149))
    chin = sh.oval((0, 0, 0.414), (0, -1, 0), (0.009, 0.036), turn=90, soft=0.34, bend=-1.16)
    sh.tint(sh.math("MULTIPLY", front, chin), (0.311, 0.086, 0.134), 0.76)
    for s in (-1, 1):
        charge = sh.oval((s * 0.233, 0, 0.633), (0, -1, 0), (0.094, 0.055), turn=26 * s, soft=0.94)
        sh.add_glow(sh.math("MULTIPLY", charge, sh.ramp(sh.comp(1), 0, -0.155)), (0, 0.124, 0.253))


# ---- 2. hard parts ---------------------------------------------------------------------------
def build_face(body, mats: dict) -> dict:
    """The face at rest, by bone. Dark glossy eyes with the static's cyan on their outer side, a cheek line under each, a small pink nose, a cat's smile."""
    bvh = k.body_bvh(body)
    parts, eyes, smiles = [], [], []
    for s in (1, -1):
        way = Vector((EYE.x * s, EYE.y, EYE.z))
        eye = k.cartoon_eye(bvh, HEAD, way, mats, s, size=EYE_SIZE, lid_width=0.0045, slant=-8, bulge=0.2, white=EYE_CYAN, iris_share=(0.87, 0.93), look=(-0.1, 0.03))
        loc, nrm = k.surface(bvh, HEAD, way)
        eyes += eye
        # Amber low in a plum iris, with the static reflected along the upper arc.
        data = eye[0].data
        paint = data.color_attributes[k.PART_PAINT].data
        for v in data.vertices:
            c = Vector(paint[v.index].color[:3])
            if c.z > 0.025:
                h = (v.co.z - loc.z) / EYE_SIZE[1]
                c = c.lerp(Vector((0.42, 0.211, 0.107)), k.smoothstep(0, -0.74, h) * 0.68)
                c = c.lerp(Vector((0.015, 0.206, 0.324)), k.smoothstep(0.18, 0.91, h) * 0.83)
                paint[v.index].color = (*c, 1)
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        side = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
        line = [loc + side * (EYE_SIZE[0] * a) + up * (EYE_SIZE[1] * (-1.09 + 0.04 * a + 0.17 * a * a)) - HEAD for a in (-0.7 + 1.4 * i / 10 for i in range(11))]
        radii = [0.0032 * max(0.15, math.sin(math.pi * (i + 0.6) / 11.2)) ** 0.6 for i in range(11)]
        eyes.append(k.part(f"CheekLine{s}", k.tube(k.curve_on(bvh, HEAD, line, lift=0.0), radii, 7), mats["M_Dark"], smooth=True, label=f"{k.side(s)} cheek line", group="Cheek lines"))
    loc, nrm = k.surface(bvh, MUZZLE, Vector((0, -1.0, 0.45)))
    for mat, lift, w, h in (("M_Dark", 0.003, 0.029, 0.020), ("M_Nose", 0.010, 0.022, 0.014)):
        nose = k.ellipsoid(Vector(), Vector((w, 0.014, h)), (18, 9))
        for v in nose.verts:
            v.co.x *= 1 + 0.41 * v.co.z / h
            v.co += loc + nrm * lift
        parts.append(k.part("Nose", nose, mats[mat], smooth=True, label="Nose"))
    m = {"label": "Mouth", "smooth": True}
    centre = MUZZLE + Vector((0, 0.02, -0.005))
    # a cat's "w": one line curling up into each cheek (two lines meeting in the middle z-fight)
    smile = [Vector((0.82 * t, -1.0, -0.10 - 0.34 * math.sin(math.pi * abs(t) ** 0.85) + 0.24 * abs(t) ** 3)) for t in (-1 + i / 10 for i in range(21))]
    curve = k.curve_on(bvh, centre, smile, lift=0.001)
    smiles.append(k.part("Smile", k.tube(curve, 0.0056, 9), mats["M_Dark"], **m))
    for p in (curve[0], curve[-1]):
        smiles.append(k.part("Dimple", k.ellipsoid(p, Vector((0.008, 0.007, 0.008)), (10, 5)), mats["M_Dark"], **m))
    line = k.curve_on(bvh, MUZZLE, [Vector((0, -1.0, 0.25)), Vector((0, -1.0, 0.08)), Vector((0, -1.0, -0.21))], lift=0.0)
    parts.append(k.part("NoseLine", k.tube(line, 0.0045, 8), mats["M_Dark"], **m))
    return {"head": parts, "face.eyes": eyes, "face.smile": smiles}


FACE_DEPTH = 0.09  # how deep in the head a face that is not worn waits (m)


def build_faces(body, mats: dict) -> dict:
    """The faces it pulls in a move, on bones of their own and hidden inside the head until face() brings them out: screwed-up
    "> <" eyes, an open mouth (an "oof" when hit, a "mrow!" in the attack) and brows drawn down for the attack."""
    bvh = k.body_bvh(body)
    out: dict = {"face.hurt": [], "face.mouth": [], "face.brave": []}
    for s in (1, -1):
        loc, nrm = k.surface(bvh, HEAD, Vector((EYE.x * s, EYE.y, EYE.z)))
        up = (Vector((0, 0, 1)) - nrm * nrm.z).normalized()
        side = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()

        def line(points: list, radius: float, name: str, label: str, bone: str) -> None:
            at = [loc + side * (EYE_SIZE[0] * a) + up * (EYE_SIZE[1] * b) - HEAD for a, b in points]
            radii = [radius * (0.55 + 0.45 * math.sin(math.pi * i / (len(at) - 1))) for i in range(len(at))]
            out[bone].append(k.part(f"{name}{s}", k.tube(k.curve_on(bvh, HEAD, at, lift=0.002), radii, 8), mats["M_Dark"], smooth=True, label=f"{k.side(s)} {label}", group="Faces"))

        line([(0.85, 0.62), (0.3, 0.38), (-0.5, 0.0), (0.3, -0.34), (0.85, -0.55)], 0.0085, "Hurt", "eye screwed up", "face.hurt")
        line([(-0.85, 0.98), (-0.3, 1.16), (0.3, 1.33), (0.95, 1.46)], 0.0085, "Brow", "brow drawn down", "face.brave")
    loc, nrm = k.surface(bvh, MUZZLE, Vector((0, -1.0, -0.5)))
    turn = k.frame_to(nrm, Vector()).to_3x3()
    label = {"label": "Open mouth", "group": "Faces", "smooth": True}
    out["face.mouth"] = [k.part("MouthOpen", k.ellipsoid(loc, Vector((0.026, 0.024, 0.008)), (18, 8), turn), mats["M_Dark"], **label),
                         k.part("Tongue", k.ellipsoid(loc + nrm * 0.004 - Vector((0, 0, 0.009)), Vector((0.016, 0.011, 0.006)), (12, 6), turn), mats["M_Nose"], **label)]
    for ob in (ob for parts in out.values() for ob in parts):
        for v in ob.data.vertices:
            v.co.y += FACE_DEPTH
    return out


def build_whiskers(body, mats: dict) -> list:
    """Two flashes per cheek, with the same painted rim on the front and back."""
    bvh = k.body_bvh(body)
    parts = []
    # The two notches are offset so the stroke through the elbow stays broad.
    outline = [(0, 0), (0.147, 0.061), (0.143, 0.025), (0.267, 0.061), (0.106, -0.035), (0.109, 0.004)]
    fill = [(0.038, 0.007), (0.138, 0.048), (0.133, 0.012), (0.219, 0.038), (0.115, -0.02), (0.118, 0.014)]
    ink = (0.021, 0.005, 0.009)
    for s in (1, -1):
        for high in (True, False):
            z = 0.483 if high else 0.434
            p, _ = k.surface(bvh, (0.106 * s, -0.25, z), (0, -1, 0))
            bm = bmesh.new()
            colours = {}

            def ring(shrink, depth, colour):
                verts = []
                for a, b in zip(outline, fill):
                    u, v = [i + (j - i) * shrink for i, j in zip(a, b)]
                    dx, dz = (u, v + 0.064 * u) if high else (0.93 * u, -v - 0.225 * u)
                    vert = bm.verts.new(p + Vector((s * dx * 1.07, depth + 0.006 + 0.42 * dx, dz)))
                    colours[vert] = colour
                    verts.append(vert)
                return verts

            prev = None
            for shrink, depth, colour in [(1, -0.009, (1, 0.76, 0.021)), (0.78, -0.008, ink), (0, -0.006, ink),
                                          (0, 0.006, ink), (0.78, 0.008, ink), (1, 0.009, (1, 0.58, 0.018))]:
                row = ring(shrink, depth, colour)
                if prev:
                    for i in range(6):
                        bm.faces.new((prev[i - 1], prev[i], row[i], row[i - 1]))
                if shrink == 1:
                    for face in [(0, 1, 5), (1, 2, 5), (2, 4, 5), (2, 3, 4)]:
                        bm.faces.new([row[i] for i in face])
                prev = row
            parts.append(k.part("Whisker", bm, mats["M_Bolt"], colours=colours,
                                label=f"{k.side(s)} whisker bolt", group="Whisker bolts"))
    return parts


RIMS = {"M_Arc": (0.06, 0.52, 1.0), "M_BoltCore": (1.0, 0.66, 0.08)}  # times the crackle's own colour
ARC_SIDES = 8


def crackle(points: list, radius: float, away: Vector, mat, name: str) -> bpy.types.Object:
    """A crackle along a jagged path, pointed at both ends: a bright core along the side that faces `away` from the body and a
    rim of deep colour, so by day it is a spark and not a bent wire (st.arc is one flat colour)."""
    count = len(points)
    radii = [radius * max(0.1, math.sin(math.pi * i / (count - 1)) ** 0.6) for i in range(count)]
    bm = k.tube(points, radii, ARC_SIDES)
    colours = {}
    for v in bm.verts:
        off = v.co - min(points, key=lambda p: (v.co - p).length)
        colours[v] = (1.0, 1.0, 1.0) if off.length > 0 and off.normalized().dot(away) > 0.75 else RIMS[mat.name]
    return k.part(name, bm, mat, colours=colours, smooth=True, label="Static crackles")


def build_static(body, mats: dict) -> dict:
    """A few fine crackles, each leaving the fur and coming back to it, on bones of their own that make them swell."""
    bvh = k.body_bvh(body)
    out: dict = {"static.head": [], "static.back": [], "static.tail": []}
    crown, back, plume = HEAD + Vector((0, 0.03, 0.06)), Vector((0, 0.12, 0.29)), Vector(TAIL[3][0])
    spots = [  # bone, inside, from, to, how far it bows out (m), colour
        ("static.head", crown, (-1.0, 0.1, 0.75), (0.15, 0.0, 1.0), 0.07, "M_Arc"),
        ("static.head", crown, (1.0, 0.5, 0.35), (0.9, 0.7, -0.35), 0.055, "M_BoltCore"),
        ("static.back", back, (1, -0.5, 0.6), (1, 0.7, -0.1), 0.065, "M_Arc"),
        ("static.back", back, (-1, 0.9, 0.45), (-1, 0.1, -0.1), 0.06, "M_BoltCore"),
        ("static.tail", plume, (1, 0, 0.9), (0.8, 0.3, -1.0), 0.07, "M_Arc"),
        ("static.tail", plume, (-0.8, 0.7, 1.0), (-1, 0.3, -0.8), 0.07, "M_Arc"),
        ("static.head", HEAD, (-0.45, -0.85, 0.72), (0.08, -0.55, 1.0), 0.060, "M_Arc"),
    ]
    for s in (-1, 1):
        spots += [
            ("static.head", HEAD, (s, -0.62, 0.34), (s, -0.18, 0.57), 0.079, "M_Arc"),
            ("static.back", back, (s, -0.86, 0.0), (s, -0.45, -0.47), 0.085, "M_Arc"),
            ("static.tail", plume, (s, -0.26, 0.57), (s, -0.65, -0.39), 0.103, "M_BoltCore"),
        ]
    for i, (bone, inside, a, b, bow, colour) in enumerate(spots):
        (a, an), (b, bn) = k.surface(bvh, inside, Vector(a)), k.surface(bvh, inside, Vector(b))
        away = (an + bn).normalized()
        pts = st.arc_points(a - an * 0.02, b - bn * 0.02, kinks=7, jitter=0.12, bulge=away * bow, seed=i + 1)
        # The arc over the crown sets the model's height. Keep its outline.
        if inside is not crown:
            pts[4] -= away * (bow * 0.25)
        radius = 0.011 if inside is crown else 0.007
        out[bone].append(crackle(pts, radius, away, mats[colour], f"Crackle{i}"))
    return out


def anchor_static(body, parts: dict) -> None:
    """The middle of each arc swells on its own bone. Keep both ends in the moving fur, one tube ring at a time."""
    tree = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    for bone in STATIC_BONES:
        for arc in parts[bone]:
            verts = arc.data.vertices
            for start, step in ((0, ARC_SIDES), (len(verts) - ARC_SIDES, -ARC_SIDES)):
                weights = k.weights_of(body, tree, verts[start].co)
                for i, share in enumerate((1.0, 0.68, 0.25)):
                    first = start + i * step
                    ring = list(range(first, first + ARC_SIDES))
                    arc.vertex_groups[bone].add(ring, 1.0 - share, "REPLACE")
                    for name, weight in weights.items():
                        group = arc.vertex_groups.get(name) or arc.vertex_groups.new(name=name)
                        group.add(ring, weight * share, "REPLACE")


SOFT_LIGHT, SOFT_REACH = 0.78, 0.075  # how far the coat's light leans to the round form under its locks, and how wide it looks (m)


def soften_light(body) -> None:
    """Fur has no hard edge between two locks: each normal of the coat leans to the mean of those near it that look its way, so
    the light rolls over the whole kitten instead of stopping under every lock, as on clay. After the bake."""
    normals = [v.normal.copy() for v in body.data.vertices]
    tree = KDTree(len(normals))
    for v in body.data.vertices:
        tree.insert(v.co, v.index)
    tree.balance()
    out = []
    for v, n in zip(body.data.vertices, normals):
        around = Vector()
        for _, i, off in tree.find_range(v.co, SOFT_REACH):
            if normals[i].dot(n) > 0.0:
                around += normals[i] * (1.0 - off / SOFT_REACH)
        out.append(n.lerp(around.normalized(), SOFT_LIGHT * coat(v.co, n)).normalized())
    body.data.normals_split_custom_set_from_vertices(out)


# ---- 3. skeleton -----------------------------------------------------------------------------
SPINE = [(0, 0.19, 0.27), (0, 0.04, 0.27), (0, -0.07, 0.30), (0, -0.10, 0.38), (0, -0.13, 0.46), (0, -0.34, 0.48)]
EXTRA = [(f"ear.{side}", tuple(sx(EAR_BASE, s)), tuple(sx(EAR_TIP, s)), "head") for s, side in ((1, "L"), (-1, "R"))]
STATIC_BONES = {"static.head": "head", "static.back": "hips", "static.tail": "tail.3"}
EXTRA += [("static.head", (0, -0.08, 0.66), (0, -0.08, 0.72), "head"), ("static.back", (0, 0.12, 0.30), (0, 0.12, 0.36), "hips"),
          ("static.tail", TAIL[3][0], tuple(Vector(TAIL[3][0]) + Vector((0, 0, 0.06))), "tail.3")]
# The faces' bones (build_face, build_faces), all in the head, and the loose fur that trails after the body (LOOSE_FUR).
FACES = {name: "head" for name in ("face.eyes", "face.smile", "face.hurt", "face.mouth", "face.brave")}
EXTRA += [(name, (0, -0.24, 0.50), (0, -0.24, 0.54), "head") for name in FACES]
EXTRA += [("crown", (0.0, -0.10, 0.74), (0.04, -0.06, 0.85), "head"), ("bib", (0, -0.17, 0.38), (0, -0.24, 0.24), "chest")]
EXTRA += [(f"cheek.{side}", (0.20 * s, -0.10, 0.52), (0.30 * s, -0.07, 0.42), "head") for s, side in ((1, "L"), (-1, "R"))]
SPECS, LEGS = k.quadruped_bones(SPINE, FRONT, HIND, [p for p, _ in TAIL], EXTRA)
TAIL_BONES = k.tail_bones(SPECS)
GROUND = 0.027  # a paw is held while its tip is under this (it rests at FLOOR): the usual 0.04 would hold it through the start of these low, quick leaps
FLOOR = 0.02


def loose_fur(co: Vector) -> dict:
    """How much of a point belongs to each bone of loose fur: the crown's tufts, the cheeks' ruff, the bib."""
    x = abs(co.x)
    cheek = k.smoothstep(0.19, 0.30, x) * k.smoothstep(0.67, 0.60, co.z) * k.smoothstep(0.34, 0.39, co.z) * k.smoothstep(0.10, 0.04, co.y)
    return {
        "crown": 0.9 * k.smoothstep(0.745, 0.82, co.z) * k.smoothstep(0.15, 0.10, x) * on_head(co),
        "bib": 0.8 * k.smoothstep(-0.15, -0.21, co.y) * k.smoothstep(0.38, 0.30, co.z) * k.smoothstep(0.14, 0.19, co.z) * k.smoothstep(0.17, 0.10, x),
        "cheek.L": 0.85 * cheek * (co.x > 0), "cheek.R": 0.85 * cheek * (co.x < 0),
    }


LOOSE_FUR = {"crown": "head", "bib": "chest", "cheek.L": "head", "cheek.R": "head"}


def loosen_fur(body) -> None:
    """Gives the loose fur to its bones, each point the share loose_fur says, the rest staying with the bones it had."""
    groups = body.vertex_groups
    for name in LOOSE_FUR:
        groups.new(name=name)
    for v in body.data.vertices:
        shares = {name: share for name, share in loose_fur(v.co).items() if share > 0.01}
        if not shares:
            continue
        left = 1.0 - sum(shares.values())
        for group, weight in [(g.group, g.weight) for g in v.groups]:
            groups[group].add([v.index], weight * left, "REPLACE")
        for name, share in shares.items():
            groups[name].add([v.index], share, "REPLACE")


def skin(body, rig) -> None:
    """The heat weights; stops when a point got none (Blender only warns, and that skin would stay behind in every move)."""
    k.skin_body(body, rig)
    bare = sum(not v.groups for v in body.data.vertices)
    if bare:
        raise RuntimeError(f"heat weights: {bare} of {len(body.data.vertices)} points have no bone")


def ears_only(body) -> None:
    """An ear's bone moves the ear: what heat gave it of the head's skin goes back to the head (or a flick pulls at the face)."""
    head = body.vertex_groups["head"]
    for s, side in ((1, "L"), (-1, "R")):
        base, way = sx(EAR_BASE, s), sx(EAR_TIP, s) - sx(EAR_BASE, s)
        ear = body.vertex_groups[f"ear.{side}"]
        for v in body.data.vertices:
            held = next((g.weight for g in v.groups if g.group == ear.index), 0.0)
            if held <= 0.0:
                continue
            along = (v.co - base).dot(way) / way.length_squared
            off = (v.co - base - way * max(0.0, min(1.0, along))).length
            keep = held * k.smoothstep(-0.1, 0.35, along) * k.smoothstep(0.13, 0.09, off)
            ear.add([v.index], keep, "REPLACE")
            head.add([v.index], held - keep, "ADD")


FRINGE_KEEPS = 0.15  # what a leg still moves of the fringe that hangs over it


def fringe_off_legs(body) -> None:
    """The belly's fringe hangs from the body: heat ties its tips to the legs under them, and each stride would swing them into the
    ground. Skin clear of a leg's own thickness gives that leg's weight to the chest or the hips."""
    groups = body.vertex_groups
    for leg, points, trunk in ((LEGS[0], FRONT, "chest"), (LEGS[1], FRONT, "chest"), (LEGS[2], HIND, "hips"), (LEGS[3], HIND, "hips")):
        side = 1 if leg[0].endswith(".L") else -1
        joints = [sx(p, side) for p in points]
        own = {groups[bone].index for bone in leg}
        for v in body.data.vertices:
            held = [(g.group, g.weight) for g in v.groups if g.group in own and g.weight > 0.0]
            if not held:
                continue
            off = min((v.co - geometry.intersect_point_line_segment(v.co, a, b)[0]).length for a, b in zip(joints, joints[1:]))
            keep = 1.0 - (1.0 - FRINGE_KEEPS) * k.smoothstep(0.055, 0.085, off) * k.smoothstep(0.035, 0.06, v.co.z)
            for group, weight in held:
                groups[group].add([v.index], weight * keep, "REPLACE")
            groups[trunk].add([v.index], sum(w for _, w in held) * (1.0 - keep), "ADD")


# ---- 4. clips (docs/art-style.md, Movement) ----------------------------------------------------
IDLE_FRAMES = 60  # 2 s


def crackling(w: float, times: int) -> dict:
    """The static coming and going `times` a loop, each bone in its own time: small, an arc sinks into the fur; big, it jumps out."""
    return {bone: 0.95 + 0.13 * math.sin(times * w + 2.1 * i) for i, bone in enumerate(STATIC_BONES)}


def idle_pose(t: float) -> tuple:
    """Breathing, a head tilt, an ear flick now and then, the plume swishing slowly (each bone later than the one before)
    and its static coming and going."""
    w = 2 * math.pi * t
    b = math.sin(w)
    tilt = 6.0 * math.sin(w + 0.3)
    twitch = max(0.0, math.sin(2 * w - 1.0)) ** 8
    rot = {
        "hips": (0, 1.5 * math.sin(w + 0.4), 0),
        "spine": (1.5 * b, 0, 0),
        "chest": (-2.0 * b, -1.0 * math.sin(w + 0.4), 0),
        "neck": (2.0 * math.sin(w + 0.8), 0, 3.0 * math.sin(w - 0.3)),
        "head": (-2.5 * math.sin(2 * w + 1.2), tilt, 4.0 * math.sin(w)),
        "ear.L": (0, 0, 16 * twitch), "ear.R": (0, 0, -7 * twitch),
        "crown": (2.5 * math.sin(2 * w), 0, 0), "bib": (-1.5 - 1.5 * b, 0, 0),
        "cheek.L": (0, -1.5 - 1.5 * b, 0), "cheek.R": (0, 1.5 + 1.5 * b, 0),
    }
    for i, bone in enumerate(TAIL_BONES, start=1):
        rot[bone] = (3.5 * math.sin(w - 0.6 * i), 0, (6 + 2.5 * i) * math.sin(w - 0.7 * i))
    loc = {"hips": (0.004 * math.sin(w + 0.4), 0, -0.004 * (1 - math.cos(2 * w)) / 2)}
    return rot, loc, {**crackling(w, 3), "chest": 1.0 + 0.008 * b}


FLAT_EARS = {"ear.L": (-22, 0, 13), "ear.R": (-22, 0, -13)}


def static(swell: float) -> dict:
    """The static swollen to `swell`; on the back less than half of it, or its crackles leave the coat."""
    return {bone: 1.0 + (swell - 1.0) * (0.4 if bone == "static.back" else 1.0) for bone in STATIC_BONES}


def face(hurt: bool = False, brave: bool = False, mouth: bool = False, eyes: bool = True) -> dict:
    """The face worn now, as bone locations: a face comes out of the head, and what it stands in for goes in. While the game
    blends a move in, both are on their way and neither shows: open `eyes` stay until the squeezed ones are all the way out."""
    out, away = {}, (0, FACE_DEPTH, 0)
    shown = (0, -FACE_DEPTH, 0)
    if hurt:
        out["face.hurt"] = shown
    if not eyes:
        out["face.eyes"] = away
    if brave:
        out["face.brave"] = shown
    if mouth:
        out.update({"face.mouth": shown, "face.smile": away})
    return out


ATTACK_FRAMES = 45
ATTACK_KEYS = [  # frame, rotations, locations, scales; the hit is at frame 9: a fight's strike lands 0.28 to 0.30 s in (fight_fx.gd)
    (0, {}, {}, {}),
    # wind-up against the leap: a quick low crouch back, chest down, rump up, ears flat, the static swelling
    (3, {"hips": (-6, 0, -3), "spine": (-4, 0, 0), "chest": (15, 0, 0), "neck": (-14, 0, 0), "head": (-5, 0, 0), **FLAT_EARS, "tail.1": (16, 0, 0)},
     {"hips": (0, 0.042, -0.032)}, {**static(1.08), "tail.2": 1.1}),
    (4, {"hips": (-7, 0, 2), "spine": (-4, 0, 0), "chest": (16, 0, 0), "neck": (-15, 0, 0), "head": (-6, 0, 0), **FLAT_EARS, "tail.1": (18, 0, 0)},
     {"hips": (0, 0.046, -0.034)}, {**static(1.12), "tail.2": 1.14}),
    # the zip: quick, long and low, front paws reaching, and it hangs there a moment
    (6, {"hips": (4, 0, 0), "chest": (-4, 0, 0), "neck": (-8, 0, 0), "head": (6, 0, 0),
         "upperarm.L": (-74, 0, 0), "upperarm.R": (-64, 0, 0), "forearm.L": (12, 0, 0), "forearm.R": (8, 0, 0),
         "thigh.L": (42, 0, 0), "thigh.R": (40, 0, 0), "shin.L": (6, 0, 0), "shin.R": (6, 0, 0), "ear.L": (18, 0, 0), "ear.R": (18, 0, 0)},
     {"hips": (0, -0.095, 0.054)}, {**static(1.30), "tail.2": 1.08}),
    (8, {"hips": (7, 0, 0), "chest": (-3, 0, 0), "neck": (-9, 0, 0), "head": (4, 0, 0),
         "upperarm.L": (-66, 0, 0), "upperarm.R": (-58, 0, 0), "forearm.L": (10, 0, 0), "forearm.R": (8, 0, 0),
         "thigh.L": (44, 0, 0), "thigh.R": (42, 0, 0), "shin.L": (6, 0, 0), "shin.R": (6, 0, 0), "ear.L": (16, 0, 0), "ear.R": (16, 0, 0)},
     {"hips": (0, -0.182, 0.050)}, {**static(1.50), "tail.2": 1.08}),
    # it lands and discharges, squashing past rest
    (10, {"hips": (3, 0, 0), "chest": (6, 0, 0), "neck": (-5, 0, 0), "head": (-6, 0, 0),
          "upperarm.L": (-10, 0, 0), "upperarm.R": (-8, 0, 0), "thigh.L": (-6, 0, 0), "thigh.R": (-6, 0, 0)},
     {"hips": (0, -0.200, 0.0)}, {**static(1.65), "tail.2": 1.16}),
    (14, {"hips": (1, 0, 0), "chest": (10, 0, 0), "neck": (-5, 0, 0), "head": (-6, 0, 0), "ear.L": (-10, 0, 0), "ear.R": (-10, 0, 0)},
     {"hips": (0, -0.200, -0.022)}, {**static(1.35), "tail.2": 1.1}),
    # and shakes the fur straight
    (18, {"hips": (0, 4, 6), "chest": (4, 0, 4), "neck": (-3, 0, 5), "head": (0, 10, 8)}, {"hips": (0, -0.198, -0.012)}, static(1.12)),
    (21, {"hips": (0, -4, -6), "chest": (3, 0, -4), "neck": (-2, 0, -5), "head": (1, -10, -8)}, {"hips": (0, -0.196, -0.011)}, static(1.12)),
    (25, {"hips": (0, 2, 3), "chest": (2, 0, 2), "neck": (-2, 0, 3), "head": (2, 6, 5)}, {"hips": (0, -0.190, -0.016)}, static(1.0)),
    # a bouncy hop back, and a last little settle
    (30, {"hips": (-4, 0, 0), "chest": (-3, 0, 0), "head": (4, 0, 0), "upperarm.L": (10, 0, 0), "upperarm.R": (10, 0, 0), "forearm.L": (-40, 0, 0),
          "forearm.R": (-40, 0, 0), "thigh.L": (15, 0, 0), "thigh.R": (15, 0, 0), "shin.L": (-45, 0, 0), "shin.R": (-45, 0, 0)},
     {"hips": (0, -0.085, 0.066)}, {}),
    (35, {"hips": (-1, 0, 0), "upperarm.L": (-5, 0, 0), "upperarm.R": (-5, 0, 0)}, {"hips": (0, -0.004, 0.010)}, {}),
    (37, {"chest": (6, 0, 0), "neck": (-2, 0, 0), "head": (-5, 0, 0), **FLAT_EARS}, {"hips": (0, 0.0, -0.018)}, static(1.05)),
    (41, {"chest": (-2, 0, 0), "head": (3, 4, 2)}, {"hips": (0, 0.0, 0.003)}, {}),
    (45, {}, {}, {}),
]
ATTACK_SQUASH = [(0, 1.0), (4, 0.84), (6, 0.94), (8, 0.92), (11, 0.84), (16, 1.05), (25, 0.94), (30, 1.10), (37, 0.90), (41, 1.04), (45, 1.0)]


def attack_pose(t: float) -> tuple:
    frame = t * ATTACK_FRAMES
    rot, loc, scale = k.keyed(ATTACK_KEYS, frame)
    return rot, {**loc, **face(brave=2 <= frame <= 26, mouth=2 <= frame <= 26)}, scale


HIT_FRAMES = 21
HIT_KEYS = [  # struck from the front: thrown back off its feet, a wobbly landing, the fur shaken straight, a hop home
    (0, {}, {}, {}),
    (2, {"hips": (-6, 0, 3), "chest": (-8, 0, 5), "neck": (-14, 0, 7), "head": (-14, 6, -9), "ear.L": (-20, 0, 15), "ear.R": (-20, 0, -15),
         "upperarm.L": (-18, 0, 0), "upperarm.R": (-26, 0, 0), "forearm.L": (-22, 0, 0), "forearm.R": (-30, 0, 0),
         "thigh.L": (12, 0, 0), "thigh.R": (14, 0, 0), "shin.L": (-26, 0, 0), "shin.R": (-28, 0, 0)},
     {"hips": (0, 0.04, 0.036)}, {**static(1.06), "tail.2": 1.14}),
    (5, {"hips": (3, 0, 0), "chest": (4, 0, -3), "neck": (4, 0, -5), "head": (8, -8, 6), **FLAT_EARS},
     {"hips": (0, 0.078, -0.012)}, {**static(1.14), "tail.2": 1.1}),
    (8, {"hips": (0, 4, 6), "chest": (3, 0, 4), "neck": (0, 0, 5), "head": (3, 10, 8), **FLAT_EARS}, {"hips": (0, 0.078, -0.012)}, {**static(1.08), "tail.2": 1.06}),
    (11, {"hips": (0, -4, -6), "chest": (2, 0, -4), "neck": (0, 0, -5), "head": (2, -10, -8)}, {"hips": (0, 0.076, -0.008)}, static(1.05)),
    (15, {"hips": (3, 0, 0), "chest": (-3, 0, 0), "head": (2, 4, 3), "upperarm.L": (-12, 0, 0), "upperarm.R": (-12, 0, 0), "forearm.L": (-34, 0, 0),
          "forearm.R": (-34, 0, 0), "thigh.L": (14, 0, 0), "thigh.R": (14, 0, 0), "shin.L": (-40, 0, 0), "shin.R": (-40, 0, 0)},
     {"hips": (0, 0.03, 0.04)}, {}),
    (18, {"chest": (4, 0, 0), "head": (-4, 0, 0)}, {"hips": (0, 0.0, -0.012)}, {}),
    (21, {}, {}, {}),
]
HIT_SQUASH = [(0, 1.0), (1, 0.88), (3, 1.12), (6, 0.88), (10, 1.03), (12, 0.96), (15, 1.08), (18, 0.92), (21, 1.0)]


def hit_pose(t: float) -> tuple:
    frame = t * HIT_FRAMES
    rot, loc, scale = k.keyed(HIT_KEYS, frame)
    return rot, {**loc, **face(hurt=3 <= frame <= 12, eyes=not 4 <= frame <= 11, mouth=1 <= frame <= 14)}, scale


WALK_FRAMES = 20


def walk_pose(t: float) -> tuple:
    """A quick light trot, leaning into it: it springs up on every step, head up, ears back, the plume streaming behind."""
    w = 2 * math.pi * t
    rot, loc, _ = k.quad_walk(t, swing=32, fold=66, bob=0.024, sink=0.009, tail=TAIL_BONES, tail_swing=12, roll=7)
    for side, up in (("L", max(0.0, math.cos(w)) ** 2), ("R", max(0.0, -math.cos(w)) ** 2)):
        # its forearms slant forward: a fold back would press the paw down, so it lifts them in front, a kitten's prance
        x, y, z = rot[f"upperarm.{side}"]
        rot[f"upperarm.{side}"] = (x - 28 * up, y, z)
        rot[f"forearm.{side}"], rot[f"frontpaw.{side}"] = (-60 * up, 0, 0), (46 * up, 0, 0)
    for bone, lean in (("hips", 4), ("chest", 2), ("neck", -4), ("head", -2)):
        x, y, z = rot[bone]
        rot[bone] = (x + lean, y, z)
    for i, bone in enumerate(TAIL_BONES, start=1):
        x, y, z = rot[bone]
        rot[bone] = (x - 9 + 5 * math.sin(2 * w - 0.8 * i), y, z)
    rot["ear.L"], rot["ear.R"] = (-9, 0, 4), (-9, 0, -4)
    return rot, loc, crackling(w, 1)


# ---- loose fur and squash: what the body's own moves do to the rest of it
SPRING, DAMPING = 2 * math.pi * 3.4 / 30, 0.28  # per frame: they swing about three times a second and settle in a few swings
TRAILS = {  # bone: (body part it hangs on, share of that part's turns it is late for, degrees per metre it goes forward, and up, axis, how slack)
    "tail.1": ("hips", 0.9, 150, 40, 0, 1.0), "tail.2": ("hips", 0.9, 170, 30, 0, 1.2), "tail.3": ("hips", 1.0, 190, 20, 0, 1.45), "tail.4": ("hips", 1.1, 210, 10, 0, 1.75),
    "crown": ("head", 0.9, 160, 140, 0, 1.0), "ear.L": ("head", 0.5, 90, 80, 0, 0.8), "ear.R": ("head", 0.5, 90, 80, 0, 0.8),
    "bib": ("chest", 0.8, 60, -150, 0, 1.1), "cheek.L": ("head", 0.8, 0, -150, 1, 1.0), "cheek.R": ("head", 0.8, 0, 150, 1, 1.0),
}
CHAIN = {"hips": ["hips"], "chest": ["hips", "spine", "chest"], "head": ["hips", "spine", "chest", "neck", "head"]}


def trailing(pose_fn, frames: int, loop: bool = False) -> list:
    """The clip's key poses on every frame (k.sampled) with the loose fur trailing: each part is on a spring to where the body
    has already gone, so it lags, swings past and settles. A clip that does not loop ends at rest."""
    keys = k.sampled(pose_fn, frames, loop=loop)
    for bone, (part, share, forward, up, axis, slack) in TRAILS.items():
        spring = SPRING / slack
        goals = []
        for _, rot, loc, *_ in keys:
            turn = [sum(rot.get(b, (0, 0, 0))[a] for b in CHAIN[part]) * share for a in range(3)]
            hips = loc.get("hips", (0, 0, 0))
            turn[axis] += -hips[1] * forward + hips[2] * up
            goals.append(Vector(turn))
        at, speed = goals[0].copy(), Vector()
        for lap in range(4 if loop else 1):
            for f, key in enumerate(keys):
                if lap == (3 if loop else 0):
                    calm = 1.0 if loop else 1.0 - k.smoothstep(frames - 5, frames, f)
                    own = key[1].get(bone, (0.0, 0.0, 0.0))
                    key[1][bone] = tuple(own[a] + max(-28.0, min(28.0, at[a] - goals[f][a])) * calm for a in range(3))
                if f < len(keys) - 1:
                    speed += (goals[f + 1] - at) * spring ** 2 - speed * (2 * DAMPING * spring)
                    at += speed
    if loop:
        keys[-1] = (frames, *keys[0][1:])
    return keys


def squash(rig: bpy.types.Object, clip: str, height: Callable[[float], float]) -> None:
    """The whole body squashes and stretches about the ground under it: `height`(frame) times as high, its volume kept. The root
    moves along with its scale, or a body that has leapt away from the middle would slide over the ground as it squashes."""
    act = bpy.data.actions[clip]
    rig.animation_data.action = act
    root = rig.pose.bones["root"]  # lies along +Y: its z is up
    hips = rig.pose.bones["hips"]
    frames = range(int(act.frame_range[0]), int(act.frame_range[1]) + 1)
    gone = []  # how far the body is from its place, on each frame, before any squash
    for frame in frames:
        bpy.context.scene.frame_set(frame)
        gone.append(hips.head - hips.bone.head_local)
    for frame, away in zip(frames, gone):
        tall = height(frame)
        wide = tall ** -0.5
        root.scale = (wide, wide, tall)
        root.location = (away.x * (1.0 - wide), away.y * (1.0 - wide), 0.0)
        for channel in ("scale", "location"):
            root.keyframe_insert(channel, frame=frame, group="root")
    root.scale, root.location = (1, 1, 1), (0, 0, 0)


def curve(keys: list) -> Callable[[float], float]:
    poses = [(frame, {}, {}, {"root": tall}) for frame, tall in keys]
    return lambda frame: k.spline(poses, frame, "root", 2)


def clips(rig, body) -> None:
    """All four moves: posed, their paws held and raised to the ground, then squashed."""
    k.build_clips(rig, idle_pose, trailing(attack_pose, ATTACK_FRAMES), idle_frames=IDLE_FRAMES, idle_step=1,
                  extra={"hit": trailing(hit_pose, HIT_FRAMES), "walk": trailing(walk_pose, WALK_FRAMES, loop=True)})
    print("planted feet, out of reach (m):", k.plant_feet(rig, ["attack", "hit", "idle"], LEGS, GROUND, FLOOR, release=5))
    print("feet raised to the ground (m):", k.lift_feet(rig, ["walk", "attack", "hit", "idle"], LEGS, FLOOR))
    print("soles raised to the ground (m):", k.ground_soles(rig, body, ["walk", "attack", "hit", "idle"], LEGS))
    squash(rig, "attack", curve(ATTACK_SQUASH))
    squash(rig, "hit", curve(HIT_SQUASH))
    squash(rig, "walk", lambda f: 1.0 + 0.055 * math.cos(4 * math.pi * f / WALK_FRAMES - 0.35))
    squash(rig, "idle", lambda f: 1.0 + 0.012 * math.sin(2 * math.pi * f / IDLE_FRAMES))
    rig.animation_data.action = bpy.data.actions["idle"]


def main() -> None:
    a = k.args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = k.materials(PALETTE)
    body = shape.sculpt("Sparkit", TRI_BUDGET_BODY)
    k.paint_fields(body, base_colour, masks)
    find_marks(body)
    fur = rk.fur_clumps(body, length=0.21, width=0.10, depth=0.004, strands=0.55, where=rk.by_point(coat), comb=comb)
    k.bake_body(body, TITAN_ID, shade, a.blend_dir, a.texture_size, roughness=0.8, ao=0.21, top=0.05, keep_paint=True, rich=0.42, relief=fur)  # full `rich` paints the creases a deep brown: stains
    k.bake_glow(body, TITAN_ID, shade, a.blend_dir, a.texture_size // 2)  # a quarter of the colour picture: the glow is faint and soft, so it stays light
    soften_light(body)
    parts = {**build_face(body, mats), **build_faces(body, mats), **build_static(body, mats)}
    parts["head"] += build_whiskers(body, mats)
    rig = k.build_rig("Sparkit", SPECS)
    skin(body, rig)
    k.merge_groups(body, {**STATIC_BONES, **FACES, **LOOSE_FUR})
    ears_only(body)
    fringe_off_legs(body)
    loosen_fur(body)
    k.attach_parts(body, parts)
    anchor_static(body, parts)
    clips(rig, body)
    k.finish(TITAN_ID, a, body, rig, [p for ps in parts.values() for p in ps])


main()
