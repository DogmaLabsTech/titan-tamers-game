"""Shared helpers for Starfall Summit's own models (summit_landmarks.py, summit_props.py, summit_meadow.py).

Run only inside headless Blender (5.x). Builds on Hearthfield's model kit (scripts/story/blender/hearth_kit.py):
the same Godot-axes shapes, the same three materials ("Palette" vertex colours,
"Glow" lit from dusk to dawn by DayCycle, "Glass"), the same export. This file adds Starfall Summit's palette
and the shapes its models share: logs, a star, a lantern.
The four buildings, the lookout tower, the ruins and the trail shelter are made of the painted parts of scripts/story/blender/house_kit.py (build_houses.py, build_marks.py).
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "scripts", "story", "blender"))
from hearth_kit import Model, args, at, bounds, export, tris, GLOW, GLASS, PALETTE  # noqa: E402,F401

# ---------------------------------------------------------------- the palette
BALD = "8fa66b"
SHADE = "4e6b45"
OAT = "cdb874"
SPRUCE = "24433c"
SPRUCE_LIGHT = "3f6b5a"
RHODO = "c2408a"
RHODO_LIGHT = "e07ab5"
SLATE = "7e8794"
SLATE_DARK = "5f6773"
SLATE_LIGHT = "98a1ad"
TIMBER = "8a6a4f"
TIMBER_DARK = "6a503c"
TIMBER_GREY = "9a8a78"
BARN = "9e3b2f"
BARN_DARK = "7e2e25"
FOG = "dcddeb"
WHITE = "eeece4"
INDIGO = "232a5c"
STAR = "ffe7a0"
# The stars that shine at night (Glow): a strong star blue, so DayCycle glows them their own cold colour
# (DayCycle.glow_colour_of; a pale star would glow the warm window light). Deep enough that the night's bright
# glow still reads blue, not white; the lanterns' amber likewise.
STARGLOW = "5a8cff"
AMBER = "ff9d3a"
SKY = "5b8fd6"
DIRT = "8c7a62"
LICHEN = "b8c48a"
MOSS = "6e8a55"
DOME = "c9cfda"
DOME_DARK = "a9b0bf"
AZALEA = "f08a3a"
BRASS = "c99a3e"
IRON = "2b2f33"
CHINK = "d8cdb4"
WINDOW = "3b5870"
HALL = "1a1412"
ROPE = "cdb874"





def star_outline(cx: float, cy: float, r: float, points: int = 5, inner: float = 0.45, turn: float = 0.0) -> list:
    out = []
    for i in range(points * 2):
        a = math.pi / 2 + turn + math.pi * i / points
        rr = r if i % 2 == 0 else r * inner
        out.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return out


def star(m: Model, centre: tuple, r: float, z0: float, z1: float, hex_code: str, points: int = 5,
         slot: int = PALETTE, inner: float = 0.45) -> None:
    """A flat star facing south (its outline is not convex: built as a fan from its middle)."""
    pts = star_outline(centre[0], centre[1], r, points, inner)
    bm = bmesh.new()
    back_mid = bm.verts.new(at(centre[0], centre[1], z0))
    front_mid = bm.verts.new(at(centre[0], centre[1], z1))
    back = [bm.verts.new(at(x, y, z0)) for x, y in pts]
    front = [bm.verts.new(at(x, y, z1)) for x, y in pts]
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front_mid, front[i], front[j]))
        bm.faces.new((back_mid, back[j], back[i]))
        bm.faces.new((back[i], back[j], front[j], front[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m.add(bm, hex_code, slot)


def flat_star(m: Model, centre: tuple, r: float, thick: float, hex_code: str, points: int = 5,
              inner: float = 0.45, slot: int = PALETTE) -> None:
    """A star lying flat (facing up) on centre's height."""
    m.tilted(-90.0, centre, lambda: star(m, (centre[0], centre[1]), r, centre[2], centre[2] + thick, hex_code,
                                         points, slot, inner))


def log_x(m: Model, x: tuple, y: float, z: float, r: float, hex_code: str, ends: str | None = None) -> None:
    """A round log lying east-west, its middle at height y, z; cut ends a lighter colour."""
    m.cylinder((x[0], y, z), r, x[1] - x[0], hex_code, sides=6, axis="east")
    if ends:
        for ex in (x[0] - 0.005, x[1] - 0.005):
            m.cylinder((ex, y, z), r * 0.82, 0.01, ends, sides=6, axis="east", smooth=False)


def log_z(m: Model, z: tuple, y: float, x: float, r: float, hex_code: str, ends: str | None = None) -> None:
    """A round log lying north-south."""
    m.cylinder((x, y, z[0]), r, z[1] - z[0], hex_code, sides=6, axis="south")
    if ends:
        for ez in (z[0] - 0.005, z[1] - 0.005):
            m.cylinder((x, y, ez), r * 0.82, 0.01, ends, sides=6, axis="south", smooth=False)


def fieldstones(m: Model, x: tuple, y: tuple, face: float, facing: str, colours: list, size: float = 0.32,
                skip=None) -> None:
    """Rounded stones standing proud of a wall face: facing "south" (the face at z = face, x the run) or
    "east"/"west" (the face at x = face, x the run along z). `skip(a, b)` leaves a spot (a along, b up) bare."""
    rows = max(int((y[1] - y[0]) / (size * 0.8)), 1)
    for r in range(rows):
        b = y[0] + (r + 0.5) * (y[1] - y[0]) / rows
        a = x[0] + (size * 0.5 if r % 2 else size * 0.1)
        while a < x[1] - size * 0.3:
            w = size * m.rng.uniform(0.75, 1.25)
            h = (y[1] - y[0]) / rows * m.rng.uniform(0.7, 0.9)
            mid = a + w / 2
            if mid < x[1] and (skip is None or not skip(mid, b)):
                col = m.rng.choice(colours)
                d = 0.05
                if facing == "south":
                    m.box((mid, b, face + d / 2), (w * 0.92, h, d), col)
                elif facing == "east":
                    m.box((face + d / 2, b, mid), (d, h, w * 0.92), col)
                else:
                    m.box((face - d / 2, b, mid), (d, h, w * 0.92), col)
            a += w



def lantern(m: Model, centre: tuple, size: float = 1.0) -> None:
    """A small iron lantern with amber glass (Glow), hanging from `centre` (its top)."""
    x, y, z = centre
    s = size
    m.cylinder((x, y - 0.06 * s, z), 0.012 * s, 0.06 * s, IRON, sides=4)
    m.cylinder((x, y - 0.12 * s, z), 0.09 * s, 0.06 * s, IRON, top=0.02 * s, sides=6)
    m.cylinder((x, y - 0.34 * s, z), 0.065 * s, 0.22 * s, AMBER, sides=6, slot=GLOW)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.span((x + math.cos(a) * 0.07 * s - 0.008 * s, x + math.cos(a) * 0.07 * s + 0.008 * s),
               (y - 0.34 * s, y - 0.12 * s), (z + math.sin(a) * 0.07 * s - 0.008 * s, z + math.sin(a) * 0.07 * s + 0.008 * s), IRON)
    m.cylinder((x, y - 0.37 * s, z), 0.08 * s, 0.03 * s, IRON, sides=6)


def window(m: Model, x: tuple, y: tuple, z: float, trim: str, bars: int = 1, sill: str | None = None,
           frame: float = 0.07) -> None:
    """A lit window on a south face at z: glass behind the face, a frame proud of it, a cross bar, a sill."""
    m.span(x, y, (z - 0.03, z + 0.005), WINDOW, GLOW)
    m.span((x[0] - frame, x[1] + frame), (y[1], y[1] + frame), (z, z + 0.04), trim)
    m.span((x[0] - frame, x[0]), y, (z, z + 0.04), trim)
    m.span((x[1], x[1] + frame), y, (z, z + 0.04), trim)
    for i in range(bars):
        bx = x[0] + (x[1] - x[0]) * (i + 1) / (bars + 1)
        m.span((bx - 0.018, bx + 0.018), y, (z, z + 0.025), trim)
    my = (y[0] + y[1]) / 2
    m.span(x, (my - 0.018, my + 0.018), (z, z + 0.025), trim)
    m.span((x[0] - frame - 0.04, x[1] + frame + 0.04), (y[0] - 0.06, y[0]), (z, z + 0.09), sill or trim)



def run(builders: dict, tag: str, budget: dict, check=None) -> None:
    """Builds each model in `builders` ({name: build() -> [objects]}) and exports it to --out/<name>.glb;
    stops with an error naming every model outside its triangle budget ({name: (lo, hi)}, "*" for the rest)
    or failing `check(name, objects)` (a list of problems)."""
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    only = [n for n in a.only.split(",") if n]
    failed = []
    for name, build in builders.items():
        if only and name not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obs = build()
        bpy.context.view_layer.update()
        lo, hi = bounds(obs)
        print("%s-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (tag, name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        problems = check(name, obs) if check else []
        total = export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))
        lo_b, hi_b = budget.get(name, budget.get("*", (0, 10 ** 9)))
        if not lo_b <= total <= hi_b:
            failed.append("%s has %d triangles, outside %d..%d" % (name, total, lo_b, hi_b))
        failed.extend(problems)
    if failed:
        raise SystemExit("%s: %s" % (tag, "; ".join(failed)))
