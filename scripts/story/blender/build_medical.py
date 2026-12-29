"""Builds the Medical Center in headless Blender: the glasshouse dome outside, the nursery ward inside.
The healer who stands in it is built with the game's other people (build_people.py). Needs Blender 5.0 or newer (made with 5.3). From the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_medical.py -- \
      --out assets/story/buildings/medical --blend-dir <scratch folder>
Writes outside.glb, inside.glb, building.json and the inside's textures into --out, and
outside.blend and inside.blend into --blend-dir for
asset checks. A rebuild gives the same building.json byte for byte and the same points and
triangle counts, but Blender's glTF exporter lists the triangles in a different order each run
(Blender 5.3) and the Cycles bakes are noisy, so the GLBs and the textures
differ every time: compare building.json and the PIECE lines, not the files' bytes.

The design: outside a glasshouse dome; inside a nursery ward (a bed
and a lamp per titan, the healer's desk, the check-in desk), in red, never green. Our mark is a red
heart with a leaf, never a red cross (a protected emblem).

The building contract (shared by every building): metres, Godot axes (y up, +z south towards the
camera). Blender's -Y is Godot's +Z, Blender's Z is Godot's up; `at(x, up, south)` takes Godot numbers.
- outside.glb: origin at the middle of the footprint on the ground, the door facing +z, inside a
  6.6 x 6.0 m footprint. "Body" (the "Palette" surface, plus window glass on "Glow") and "Door", a mesh
  of its own whose origin is its hinge (it swings in by turning about y, like the town houses' doors).
- inside.glb: origin at the middle of the floor; a 9 x 7 m room with 3 m walls at the back and sides,
  no front wall, only a low kerb each side of the door gap. Empty nodes TitanSpot1..4 (on the beds),
  Npc (behind the check-in desk) and Counter (where the tamer talks to the healer).
- building.json: footprint, door, room, blocks (furniture the tamer cannot walk through: [cx, cz, w, d] or, rounded, [cx, cz, w, d, r]
  in the room's floor plan) and spots, all read from the same numbers as the models.
The outside is coloured by vertex colours on one "Palette" material (Godot turns them on at import:
scripts/story/piece_import.gd); its window glass is on "Glow". Round parts are smooth shaded; edges
sharper than SHARP_ANGLE stay crisp. The inside is painted like the home's
(scripts/story/blender/room_paint.py): two meshes, Room (floor, walls, trims, rug, doormat) and Ward
(beds, screens, lamps, desks, plants, windows), each with a 2048 colour texture baked from its
vertex colours and its parts' paints (wood grain, fabric weave, crease shade), carried in
inside.glb and written next to it as Godot takes them out (inside_room-colour.jpg and the like:
don't delete them by hand), and a "-light" picture of its lamplight (room_finish.py); the bed lamps' bulbs are on "Glow". The bakes run
Cycles on the CPU (about three minutes; ROOM_DRAFT=1 makes small quick ones to look at).
"""

import json
import math
import os
import random
import sys
from itertools import pairwise

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piece_kit  # args and clear_scene only
import room_finish  # the inside's light
import room_kit
import room_paint  # the inside's paint (the home's)
import room_parts  # the walls, windows and lamps the rooms share

RNG = random.Random(13)
# Edges where faces meet at more than this angle stay crisp; gentler ones are shaded smooth.
SHARP_ANGLE = math.radians(40.0)


# ---------------------------------------------------------------- colours (sRGB hex)
# The reds, pink and floor are a little deep: the game's warm sun and grade
# (LookLight) push lighter ones towards coral and peach.
def C(h: str) -> tuple:
    """A colour from hex. The vertex colours keep the hex's own numbers: Godot reads them as sRGB
    (scripts/story/piece_import.gd sets vertex_color_is_srgb), so they show as written."""
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


PINK = C("e8949e")      # soft panels
DEEP = C("9c1c2c")      # trim, roof, bands
WHITE = C("f6f4ec")
HEART = C("d02838")
SOFT = C("c8404e")      # the door, the red beds
LEAF = C("8e1f2c")      # the heart's leaf, dark red
GLASS = C("9bdcf0")     # the dome
FRAME = C("f4efe0")
GOLD = C("e0b050")
CREAM = C("f6e7bd")
WINDOW = C("ffe2a0")
LAMP = C("ffd27a")
HALL = C("2a1c22")
STONE = C("c5c0b8")
WALL = C("f3e3bd")
FLOOR = (C("a8703f"), C("9a6438"), C("b47e4c"))
CUSHION = C("e8cf9f")
POT = C("c4724a")
BUSH = (C("3f7a22"), C("528c29"), C("6aa232"))
FLOWER = (C("f56bad"), C("f7f5e6"), C("ffd640"))
SKIN = C("e8b491")
HAIR = C("65442d")
EYE = C("1e1614")
POTIONS = (C("e1383f"), C("3873ce"), C("8a4fd0"))
BOTTLE = C("d9f1f6")
BED_WHITE = C("e6d6c8")    # the white beds, warm and a little dark (white blows out under the game's sun)
WOOD = C("b07a48")
WOOD_DARK = C("7a4a2a")
SOIL = C("4a3020")
# The inside's paint for a colour when a part names none (room_paint.PAINTS).
PAINT_OF = {WALL: "plaster", GOLD: "metal", WOOD: "wood", WOOD_DARK: "wood", CUSHION: "fabric", SOFT: "fabric",
            BED_WHITE: "fabric", **{c: "floor" for c in FLOOR}}

# ---------------------------------------------------------------- the outside's sizes (Godot metres)
FOOTPRINT = (6.6, 6.0)          # the contract's largest footprint (x by z); the band's back and the
                                # porch roof's front each stay 2 cm inside it
DOME_Z = -0.28                  # the dome's middle, north of the footprint's middle (the porch fits in front)
BASE_R, BASE_H = 2.6, 1.1       # the white drum the dome stands on
BAND_R = 2.7                    # the red band round its top
DOME_R, DOME_UP, DOME_SQUASH = 2.5, 1.2, 0.9
PORCH_X, PORCH_BACK, PORCH_FRONT, PORCH_TOP = 1.15, 1.45, 2.95, 2.4
DOOR_HALF, DOOR_SPRING = 0.55, 1.45      # half the doorway's width; where its arch starts
DOOR_THICK, DOOR_GAP = 0.08, 0.012
HALL_BACK = 1.62                # the dark hall behind the door reaches back to here
# ---------------------------------------------------------------- the inside's sizes
W, D, H = 9.0, 7.0, 3.0
KERB_GAP = 2.2                  # the door gap in the front kerb
KERB_W = (W + 0.6 - KERB_GAP) / 2 - 0.005    # each kerb, out to (5 mm short of) the side walls' outer faces
BEDS_Z = -2.3
BED_X = [-3.3 + i * 2.2 for i in range(4)]
NEST_R = 1.0                    # a bed's reach from its middle (the ring of puffs)
CHECK_IN = (-3.4, 0.8, 1.6, 0.8)        # x, z, wide, deep
HEALER_DESK = (3.4, 0.6, 1.5, 0.8)
PLANTS = [(-4.05, 2.8), (4.05, 2.8)]
PLANT_REACH = (0.42, 0.3)       # a plant's leaves reach this far across and front to back (its block's half size)
NPC = (-3.4, -0.15)
COUNTER = (-3.4, 1.75)
NEST_TOP = 0.38                 # the top of a bed's domed cushion, in its middle: TitanSpot stands there
SCREENS_X = (-2.2, 0.0, 2.2)    # the privacy screens between the beds
SCREEN_FRONT, SCREEN_HALF = -1.9, 0.05  # a screen reaches from the back wall to here, this far either side
RUG_STRETCH = 1.3               # the round rug's stretch along x


def at(x: float, up: float, south: float) -> Vector:
    return Vector((x, -south, up))


# ---------------------------------------------------------------- materials
def material(name: str) -> bpy.types.Material:
    """"Palette" or "Glow": base colour from the vertex colours (Godot adds the glow at import)."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name)
        if bpy.app.version < (5, 0, 0):
            mat.use_nodes = True  # always on from Blender 5 (and the setting goes in 6)
        mat.use_backface_culling = True
        nodes = mat.node_tree.nodes
        bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Roughness"].default_value = 0.85
        colour = nodes.new("ShaderNodeVertexColor")
        colour.layer_name = "Color"
        mat.node_tree.links.new(colour.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


# ---------------------------------------------------------------- building a mesh from parts
def Kit(painted: bool = False) -> room_kit.Kit:  # noqa: N802  (called as a class would be)
    """room_kit.Kit with this building's paints and its own run of random numbers."""
    kit = room_kit.Kit(painted, PAINT_OF)
    kit.rng = RNG
    return kit


# ---------------------------------------------------------------- shared pieces
def heart_outline(s: float, n: int = 44) -> list:
    """Our mark's heart, `s` across, round (0, 0)."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((x / 34 * s, (y + 2.5) / 34 * s))
    out = [pts[0]]
    for p in pts[1:]:
        if (Vector(p) - Vector(out[-1])).length > 1e-4:
            out.append(p)
    return list(reversed(out))


def heart(kit: room_kit.Kit, x: float, up: float, south: float, s: float, turn: float = 0.0, thick: float = 0.04,
          lying: bool = False, clip: bool = False) -> None:
    """The mark: a red heart with a dark red leaf at its top right, its back at `south`, facing south
    (turned by `turn` about up, so pi faces north); `lying` lays it face up, its back at `up`, its
    top to the north."""
    place = Matrix.Translation(at(x, up, south)) @ Matrix.Rotation(turn, 4, "Z")
    if lying:
        place = place @ Matrix.Rotation(-math.pi / 2, 4, "X")
    kit.prism(heart_outline(s), thick, HEART, place, clip=clip or kit.painted)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=1.0)
    bmesh.ops.scale(bm, vec=(0.19 * s, 0.05 * s, 0.08 * s), verts=bm.verts)
    kit.add(bm, LEAF, False, place @ Matrix.Translation((0.13 * s, -thick * 0.5, 0.5 * s)) @ Matrix.Rotation(-0.75, 4, "Y"))


def bush(kit: room_kit.Kit, x: float, south: float, r: float) -> None:
    # Each lump's flat foot 3 mm above the last, so no two lie on one another.
    for i, (dx, ds, k) in enumerate(((0.0, 0.0, 1.0), (-0.7, 0.15, 0.7), (0.7, 0.1, 0.72))):
        kit.ball((x + dx * r, r * k * 0.7, south + ds * r), r * k, RNG.choice(BUSH), seg=12, lumpy=0.07, ground=0.003 * i)
    # Flowers sit half sunk in the big lump's skin, on its sunny front.
    middle = Vector((x, r * 0.7, south))
    for _ in range(5):
        a, b = RNG.uniform(0.3, 2.8), RNG.uniform(0.25, 1.0)
        out = Vector((math.cos(a) * math.cos(b), math.sin(b), math.sin(a) * math.cos(b)))
        kit.ball(tuple(middle + out * r * 0.9), 0.055, RNG.choice(FLOWER), seg=8)


def sign(kit: room_kit.Kit, x: float, up: float, south: float, w: float, words: str, tall: float) -> None:
    """A red board in a gold frame with cream letters, its front at `south`."""
    kit.box((x, up, south - 0.05), (w + 0.12, tall + 0.12, 0.1), GOLD, 0.03)
    kit.box((x, up, south - 0.01), (w, tall, 0.04), DEEP, 0.012, segments=2)
    kit.text(words, (x, up, south + 0.01), tall * 0.55, CREAM, w - 0.2)


def empty(name: str, x: float, up: float, south: float) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.location = at(x, up, south)
    bpy.context.scene.collection.objects.link(ob)
    return ob


# ---------------------------------------------------------------- outside: the glasshouse dome
def in_porch(p: Vector, margin: float = 0.0) -> bool:
    """Whether Blender point `p` is inside the porch block (where the dome and drum are cut away)."""
    x, south, up = p.x, -p.y, p.z
    return abs(x) < PORCH_X - margin and south > PORCH_BACK + margin and up < PORCH_TOP + 0.22 - margin


def drum(kit: room_kit.Kit, r: float, y0: float, y1: float, colour: tuple, top_in: float = 0.0, seg: int = 64) -> None:
    """An open ring wall round the dome's middle from y0 to y1, cut where the porch stands; `top_in`
    adds a flat top ring reaching that far in."""
    bm = bmesh.new()
    for k in range(seg):
        a0, a1 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
        mid = at(r * math.sin((a0 + a1) / 2), (y0 + y1) / 2, DOME_Z + r * math.cos((a0 + a1) / 2))
        if abs(mid.x) < PORCH_X - 0.25 and -mid.y > 0:
            continue
        p = [at(r * math.sin(a), y, DOME_Z + r * math.cos(a)) for a, y in ((a0, y0), (a1, y0), (a1, y1), (a0, y1))]
        vs = [bm.verts.new(q) for q in p]
        bm.faces.new(vs)
        if top_in:
            q = [at((r - top_in) * math.sin(a), y1, DOME_Z + (r - top_in) * math.cos(a)) for a in (a1, a0)]
            bm.faces.new((vs[3], vs[2], bm.verts.new(q[0]), bm.verts.new(q[1])))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    # Faces point out (away from the dome's middle).
    for f in bm.faces:
        f.normal_update()
        centre = f.calc_center_median()
        outward = Vector((centre.x, centre.y + DOME_Z, 0.0))
        if f.normal.z < -0.9 or (f.normal.z < 0.9 and f.normal.dot(outward) < 0):
            f.normal_flip()
    kit_add_keep(kit, bm, colour)


def kit_add_keep(kit: room_kit.Kit, bm: bmesh.types.BMesh, colour: tuple, glow: bool = False, paint: str | None = None) -> None:
    """Adds an open part as it is made (an open shell has no inside to turn its faces by)."""
    kit.add(bm, colour, glow, paint=paint, recalc=False)


def dome(kit: room_kit.Kit) -> None:
    """The glass dome: a smooth half-ball, cut where the porch stands, with four white ribs."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=56, v_segments=36, radius=DOME_R)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    bmesh.ops.scale(bm, vec=(1.0, 1.0, DOME_SQUASH), verts=bm.verts)
    bmesh.ops.translate(bm, vec=at(0, DOME_UP, DOME_Z), verts=bm.verts)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if in_porch(f.calc_center_median(), 0.05)], context="FACES")
    for f in bm.faces:
        f.normal_update()
        if f.normal.dot(f.calc_center_median() - at(0, DOME_UP, DOME_Z)) < 0:
            f.normal_flip()
    kit_add_keep(kit, bm, GLASS)
    # The ribs cross at the top: each a little thicker than the last, so their faces never coincide.
    for i in range(4):
        a = math.pi * i / 4
        rib = 0.05 + 0.003 * i
        pts = []
        for k in range(37):
            e = math.pi * k / 36
            px, up = math.cos(e) * (DOME_R + 0.025), math.sin(e) * (DOME_R + 0.025) * DOME_SQUASH
            pts.append(at(px * math.cos(a), DOME_UP + up, DOME_Z + px * math.sin(a)))
        run = []
        for p in pts:
            if in_porch(p, -0.05):
                if len(run) > 2:
                    kit.tube(run, rib, WHITE, sides=6)
                run = []
            else:
                run.append(p)
        if len(run) > 2:
            kit.tube(run, rib, WHITE, sides=6)


def square_point(t: float) -> tuple:
    """Where a ray from the arch's middle at angle `t` meets the square doorway round the arch."""
    c, sn = math.cos(t), math.sin(t)
    k = min(DOOR_HALF / abs(c) if abs(c) > 1e-9 else 1e9, DOOR_HALF / sn if sn > 1e-9 else 1e9)
    return (c * k, DOOR_SPRING + sn * k)


def porch(kit: room_kit.Kit) -> None:
    """The white entrance block: solid each side of the doorway and over it, a dark hall behind the
    door, an arch over the doorway with a white frame, and a red roof slab."""
    depth = PORCH_FRONT - PORCH_BACK
    mid = (PORCH_FRONT + PORCH_BACK) / 2
    side_w = PORCH_X - DOOR_HALF
    for s in (-1, 1):
        kit.box((s * (DOOR_HALF + side_w / 2), PORCH_TOP / 2, mid), (side_w, PORCH_TOP, depth), WHITE, 0.06)
    top = DOOR_SPRING + DOOR_HALF
    # Over the doorway: reaches into the side blocks past their rounded edges (no slit), its front
    # 2 mm proud of theirs (no two faces on one another).
    kit.box((0, (top + PORCH_TOP) / 2, mid), (2 * DOOR_HALF + 0.16, PORCH_TOP - top, depth + 0.004), WHITE, 0.0)
    # The arch's corners: from the arch out to the square doorway (side blocks and the block over
    # it), a face for each step of the arch at the front, and the arch's inside from the front back to
    # the hall's end, so the hall has a round ceiling.
    bm = bmesh.new()
    zf, zb = PORCH_FRONT, HALL_BACK
    steps = 16
    for k in range(steps):
        t0, t1 = math.pi * k / steps, math.pi * (k + 1) / steps
        a0 = (DOOR_HALF * math.cos(t0), DOOR_SPRING + DOOR_HALF * math.sin(t0))
        a1 = (DOOR_HALF * math.cos(t1), DOOR_SPRING + DOOR_HALF * math.sin(t1))
        o0, o1 = square_point(t0), square_point(t1)
        ring = [a0, a1, o1, o0]
        flat = []
        for p in ring:
            if not flat or (Vector(p) - Vector(flat[-1])).length > 1e-5:
                flat.append(p)
        if (Vector(flat[0]) - Vector(flat[-1])).length < 1e-5:
            flat.pop()
        if len(flat) >= 3:
            bm.faces.new([bm.verts.new(at(x, y, zf)) for x, y in flat])
        bm.faces.new([bm.verts.new(at(*a0, zf)), bm.verts.new(at(*a0, zb)), bm.verts.new(at(*a1, zb)), bm.verts.new(at(*a1, zf))])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for f in bm.faces:
        f.normal_update()
        c = f.calc_center_median()
        if abs(f.normal.y) > 0.9:
            if f.normal.y > 0:
                f.normal_flip()
        elif f.normal.dot(Vector((0.0, c.y, DOOR_SPRING)) - c) < 0:
            f.normal_flip()
    kit_add_keep(kit, bm, WHITE)
    # The dark hall the door opens onto (faces point in), a little inside the porch's walls.
    hx, hz0, hz1, hy = DOOR_HALF - 0.01, HALL_BACK, PORCH_FRONT - 0.02, DOOR_SPRING
    bm = bmesh.new()
    quads = [
        [(-hx, 0.003, hz1), (-hx, 0.003, hz0), (hx, 0.003, hz0), (hx, 0.003, hz1)],            # floor
        [(-hx, 0, hz0), (-hx, top, hz0), (hx, top, hz0), (hx, 0, hz0)],                         # back
        [(-hx, 0, hz1), (-hx, hy, hz1), (-hx, hy, hz0), (-hx, 0, hz0)],                         # left
        [(hx, 0, hz0), (hx, hy, hz0), (hx, hy, hz1), (hx, 0, hz1)],                             # right
    ]
    made = [bm.faces.new([bm.verts.new(at(*p)) for p in q]) for q in quads]
    for f in made:
        f.normal_update()
    if made[0].normal.z < 0:
        made[0].normal_flip()
    for f in made[1:]:
        c = f.calc_center_median()
        if f.normal.dot(at(0, c.z, (hz0 + hz1) / 2) - c) < 0:
            f.normal_flip()
    kit_add_keep(kit, bm, HALL)
    # The door frame: posts and an arch of white trim standing 4 cm proud.
    for s in (-1, 1):
        kit.box((s * (DOOR_HALF + 0.06), DOOR_SPRING / 2, PORCH_FRONT + 0.02), (0.12, DOOR_SPRING, 0.04), FRAME, 0.01, segments=2)
    kit.arch_band(DOOR_HALF, DOOR_HALF + 0.12, 0.04, FRAME, Matrix.Translation(at(0, DOOR_SPRING, PORCH_FRONT)))
    # The roof slab and the sign on it.
    kit.box((0, PORCH_TOP + 0.11, (PORCH_BACK + FOOTPRINT[1] / 2 - 0.02) / 2),
            (2 * PORCH_X + 0.3, 0.22, FOOTPRINT[1] / 2 - 0.02 - PORCH_BACK), DEEP, 0.08)
    sign(kit, 0, PORCH_TOP + 0.49, PORCH_FRONT - 0.15, 2.3, "Medical Center", 0.46)  # its frame sunk 2 cm into the slab


def door_leaf() -> bpy.types.Object:
    """The arched door, built round its hinge: it runs along +x, its outside faces south, and it
    opens by turning about up (inwards, into the hall)."""
    kit = Kit()
    w = 2 * (DOOR_HALF - DOOR_GAP)
    r = w / 2
    spring = DOOR_SPRING - 0.005
    outline = [(0.0, 0.0), (w, 0.0), (w, spring)]
    outline += [(r + r * math.cos(math.pi * k / 24), spring + r * math.sin(math.pi * k / 24)) for k in range(1, 24)]
    outline += [(0.0, spring)]
    kit.prism(outline, DOOR_THICK, SOFT, Matrix.Identity(4))
    for k in (-1, 0, 1):
        x = r + k * w / 3.4
        tall = spring + math.sqrt(max(r * r - (x - r) ** 2, 0.0)) - 0.2
        kit.box((x, 0.1 + tall / 2, DOOR_THICK + 0.008), (0.03, tall, 0.02), DEEP, 0.006, segments=2)
    kit.ball((w - 0.12, 0.95, DOOR_THICK + 0.025), 0.05, GOLD, seg=16)
    ob = kit.mesh("Door")
    ob.location = at(-DOOR_HALF + DOOR_GAP, 0.005, PORCH_FRONT - 0.03 - DOOR_THICK)
    return ob


def round_window(kit: room_kit.Kit, angle: float, up: float, r: float = 0.28) -> None:
    """A round window in the drum, `angle` round from the front."""
    ra = BASE_R + 0.01
    x, south = ra * math.sin(angle), DOME_Z + ra * math.cos(angle)
    turn = angle
    kit.disc((x, up, south), r + 0.1, 0.08, FRAME, seg=32, turn=turn)
    out = Vector((math.sin(angle), 0.0, math.cos(angle)))
    gx, gz = x + out.x * 0.045, south + out.z * 0.045
    kit.disc((gx, up, gz), r, 0.02, WINDOW, seg=28, glow=True, turn=turn)
    bx, bz = x + out.x * 0.06, south + out.z * 0.06
    for size in ((0.05, 2 * r, 0.03), (2 * r, 0.05, 0.03)):
        kit.box((bx, up, bz), size, FRAME, 0.0, turn=turn)


def mark(kit: room_kit.Kit) -> None:
    """The red cap on the dome and our mark on a white disc above it, on both faces."""
    top = DOME_UP + DOME_R * DOME_SQUASH
    # Sunk far enough that its rim meets the curving glass (no sky under its edge).
    kit.cyl((0, top + 0.05, DOME_Z), 0.7, 0.3, DEEP, seg=48)
    centre = top + 0.23 + 0.72
    kit.cyl((0, top + 0.3, DOME_Z), 0.12, 0.2, DEEP, seg=24)
    kit.disc((0, centre, DOME_Z), 0.72, 0.12, WHITE, seg=56)
    heart(kit, 0, centre - 0.02, DOME_Z + 0.055, 0.95)
    heart(kit, 0, centre - 0.02, DOME_Z - 0.055, 0.95, turn=math.pi)


def outside() -> list:
    kit = Kit()
    drum(kit, BASE_R, 0.0, BASE_H, WHITE)
    drum(kit, BAND_R, BASE_H - 0.05, BASE_H + 0.15, DEEP, top_in=0.3)
    # A stone footing round the drum.
    drum(kit, BASE_R + 0.06, 0.0, 0.16, STONE, top_in=0.06)
    dome(kit)
    porch(kit)
    for angle in (math.radians(-66), math.radians(-38), math.radians(38), math.radians(66)):
        round_window(kit, angle, 0.62)
    mark(kit)
    for s in (-1, 1):
        bush(kit, s * 1.82, 2.25, 0.46)
    body = kit.mesh("Body")
    return [body, door_leaf()]


# ---------------------------------------------------------------- inside: the nursery ward
SIZE = (W, D)
WAINSCOT = 0.94
WARD_WHITE = C("efe6d8")
WARD_PAPER = C("f0dcc4")
ROSE = C("d9707e")
THREAD = C("f3e3c6")
BED_CLOTHS = (SOFT, BED_WHITE, ROSE, BED_WHITE)
CUSHIONS = (CUSHION, C("e6aab0"), C("ecd9a0"), C("a9c4cf"))


def room(kit: room_kit.Kit) -> None:
    """The floor, the walls (white boards under a cream paper with small hearts, a white rail and crown
    moulding, a red skirting), posts where the room opens, the low front kerbs and the doormat."""
    room_parts.planks(kit, SIZE, FLOOR, 1213)
    # The walls' backs, for the sun's shadow (their faces lie just behind the papered ones).
    kit.box((0, H / 2, -D / 2 - 0.16), (W + 0.59, H, 0.3), DEEP, 0.0, segments=1)
    for s in (-1, 1):
        kit.box((s * (W / 2 + 0.16), H / 2, -0.025), (0.3, H - 0.01, D + 0.25), DEEP, 0.0, segments=1)
        kit.box((s * (KERB_GAP / 2 + KERB_W / 2), 0.13, D / 2 + 0.12), (KERB_W - 0.02, 0.26, 0.2), WARD_WHITE, 0.02, segments=2, paint="boards")
        kit.box((s * (KERB_GAP / 2 + KERB_W / 2), 0.28, D / 2 + 0.12), (KERB_W, 0.05, 0.24), DEEP, 0.02, segments=2, paint="wood")
    room_parts.wall_faces(kit, SIZE, WAINSCOT, H, 0.0, WARD_PAPER, "paper-heart")
    room_parts.wall_faces(kit, SIZE, 0.0, WAINSCOT, 0.02, WARD_WHITE, "boards")
    room_parts.skirting(kit, SIZE, DEEP, 0.18, 0.06)
    room_parts.rail(kit, SIZE, WAINSCOT, DEEP, 0.06, 0.06, walls=(0, 2))
    # On the back wall it shows only between the beds' panels (the screens stand there).
    for x in (-4.36, *SCREENS_X, 4.36):
        kit.box((x, WAINSCOT, -D / 2 + 0.03), (0.26 if abs(x) > 4 else 0.35, 0.06, 0.06), DEEP, 0.015, segments=2, paint="wood")
    room_parts.cornice(kit, SIZE, H, FRAME, ROSE, 0.06)
    room_parts.corner_posts(kit, SIZE, H, WARD_WHITE, DEEP)
    room_parts.mat(kit, 0.0, D / 2 - 0.45, 1.3, 0.6, DEEP, THREAD)
    room_parts.floor_poly(kit, [(x, D / 2 - 0.45 - y) for x, y in heart_outline(0.34, 28)], 0.0335, C("e58a94"))


def rug(kit: room_kit.Kit, x: float, south: float) -> None:
    """The round woven rug, stretched RUG_STRETCH along x: a red border with diamonds, a ring of petals and
    our heart in the middle."""
    room_parts.round_rug(kit, x, south, 1.42, RUG_STRETCH, C("dba0a4"), DEEP, (THREAD, C("c4525f")), THREAD, 14, middle="none")
    room_parts.floor_poly(kit, [(x + a, south - b) for a, b in heart_outline(0.6, 36)], 0.029, HEART)
    room_parts.floor_poly(kit, [(x + a * 0.72, south - b * 0.72) for a, b in heart_outline(0.6, 36)], 0.0296, C("e58a94"))


def bed_panel(kit: room_kit.Kit, x: float, which: int) -> None:
    """The panel behind a bed: striped pink in a white frame, our heart on a white disc, the titan's chart
    on a clipboard, and a small shelf under the lamp with something of its own on each."""
    back = -D / 2
    k = Kit(painted=True)
    room_parts.plate(k, (x - 0.86, x + 0.86), (0.28, 2.66), 0.0, 0.03, PINK, "paper-stripe", 0.004)
    for a, b in (((-0.92, 0.92), (0.22, 0.3)), ((-0.92, 0.92), (2.62, 2.7)), ((-0.92, -0.84), (0.3, 2.62)), ((0.84, 0.92), (0.3, 2.62))):
        room_parts.plate(k, (x + a[0], x + a[1]), b, 0.0, 0.062, FRAME, "wood", 0.016)
    k.disc((x, 2.28, 0.05), 0.25, 0.05, WHITE, seg=28)
    k.lathe([(0.25, 0.0), (0.268, 0.014), (0.25, 0.03)], GOLD, seg=28, paint="metal", m=Matrix.Translation(at(x, 2.28, 0.075)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
    # The chart: a wooden clipboard with a cream sheet, a few written lines and a gold clip.
    cx, cy = x - 0.5, 1.22
    k.box((cx, cy, 0.045), (0.3, 0.4, 0.02), WOOD, 0.008, segments=1)
    room_parts.poly(k, [(cx - 0.125, cy - 0.18), (cx + 0.125, cy - 0.18), (cx + 0.125, cy + 0.14), (cx - 0.125, cy + 0.14)], 0.057, CREAM, "plain")
    for i in range(4):
        w = 0.17 - 0.04 * ((i + which) % 3)
        room_parts.poly(k, [(cx - 0.09, cy + 0.075 - i * 0.055), (cx - 0.09 + w, cy + 0.075 - i * 0.055), (cx - 0.09 + w, cy + 0.088 - i * 0.055), (cx - 0.09, cy + 0.088 - i * 0.055)],
                        0.0585, SOFT, "plain")
    k.box((cx, cy + 0.17, 0.062), (0.1, 0.04, 0.02), GOLD, 0.006, segments=1, paint="metal")
    # The shelf.
    sx = x + 0.5
    room_parts.shelf(k, sx, 1.16, 0.52, 0.17, FRAME, FRAME, 0.03)
    if which == 0:
        room_parts.potted(k, sx - 0.12, 1.16, 0.09, 0.055, POT, 7, 3)
        k.cyl((sx + 0.1, 1.205, 0.09), 0.036, 0.09, C("7fb0c8"), seg=14, bevel=0.004)
    elif which == 1:
        bear(k, sx - 0.06, 1.16, 0.09, C("b98452"))
        room_parts.plate_box(k, (sx + 0.1, sx + 0.2), (1.16, 1.25), (0.03, 0.14), C("d9707e"), "plain")
    elif which == 2:
        room_parts.books(k, sx - 0.2, sx + 0.03, 1.16, 0.02, 0.2, random.Random(4), deep=0.12)
        k.ball((sx + 0.13, 1.215, 0.09), 0.055, C("e0b050"), seg=12)
    else:
        bear(k, sx + 0.08, 1.16, 0.09, C("c9c3bb"))
        k.cyl((sx - 0.12, 1.205, 0.09), 0.036, 0.09, C("e6a24a"), seg=14, bevel=0.004)
    room_parts.pour(kit, k, Matrix.Translation(at(0.0, 0.0, back)))
    heart(kit, x, 2.28, back + 0.076, 0.3, thick=0.03)


def bear(k: room_kit.Kit, x: float, up: float, z: float, fur: tuple) -> None:
    """A little plush bear, sitting."""
    pale = tuple(min(1.0, c * 1.25 + 0.06) for c in fur)
    k.ball((x, up + 0.06, z), 0.06, fur, sq=(1.0, 1.05, 0.9), seg=12, paint="fabric")
    k.ball((x, up + 0.15, z + 0.005), 0.05, fur, seg=12, paint="fabric")
    k.ball((x, up + 0.14, z + 0.044), 0.02, pale, seg=8, paint="fabric")
    k.ball((x, up + 0.146, z + 0.062), 0.007, WOOD_DARK, seg=6)
    for s in (-1, 1):
        k.ball((x + s * 0.036, up + 0.19, z), 0.019, fur, seg=8, paint="fabric")
        k.ball((x + s * 0.045, up + 0.02, z + 0.05), 0.024, fur, seg=8, paint="fabric")
        k.ball((x + s * 0.058, up + 0.085, z + 0.02), 0.02, fur, sq=(0.8, 1.4, 0.8), seg=8, paint="fabric")
        k.ball((x + s * 0.018, up + 0.165, z + 0.045), 0.006, WOOD_DARK, seg=6)


def wall_lamp(kit: room_kit.Kit, x: float) -> None:
    """A brass wall lamp over a bed: a round plate on the panel, an arm out and down, a white bell
    shade with a red rim and the glowing bulb under it."""
    back = -D / 2
    y, out = 2.05, 0.42
    kit.disc((x, y, back + 0.055), 0.07, 0.03, GOLD, seg=24)
    sy = y - 0.04
    # The arm runs out from the plate in a low arc and down into the shade's top.
    arm = [at(x, y, back + 0.07)] + [at(x, y + 0.12 * math.sin(math.pi * t), back + 0.07 + (out - 0.07) * t)
                                     for t in (0.25, 0.5, 0.75, 1.0)] + [at(x, sy - 0.005, back + out)]
    kit.tube(arm, 0.014, GOLD, sides=8)
    with kit.shining(0.62):
        kit.lathe([(0.03, 0.0), (0.05, -0.02), (0.11, -0.13), (0.125, -0.16), (0.12, -0.17), (0.105, -0.155),
                   (0.04, -0.03), (0.0, -0.02)], C("ffe9c4"), seg=20, m=Matrix.Translation(at(x, sy, back + out)))
    kit.lathe([(0.122, -0.15), (0.13, -0.165), (0.127, -0.18), (0.118, -0.172)], SOFT, seg=20,
              m=Matrix.Translation(at(x, sy, back + out)))
    # The bulb on a short socket down from the shade's top.
    kit.cyl((x, sy - 0.05, back + out), 0.02, 0.07, GOLD, seg=10)
    kit.ball((x, sy - 0.12, back + out), 0.055, LAMP, seg=12, glow=True)


def nest(kit: room_kit.Kit, x: float, south: float, colour: tuple, cushion: tuple) -> None:
    """A titan's bed (the home's titan bed): a round base with a soft bottom edge, a plump rim
    puffed in eight scallops (its outside at most 0.97 m from the middle, inside its round block),
    and a domed cushion in the middle, NEST_TOP high."""
    kit.lathe([(0.0, 0.02), (0.72, 0.02), (0.82, 0.05), (0.86, 0.13), (0.82, 0.22), (0.0, 0.22)],
              colour, seg=32, paint="fabric", m=Matrix.Translation(at(x, 0.0, south)))
    bm = bmesh.new()
    nu, nv, ring = 48, 8, 0.77
    grid = []
    for i in range(nu):
        u = 2 * math.pi * i / nu
        tube = 0.2 * (0.84 + 0.16 * abs(math.cos(4 * u)))
        row = []
        for j in range(nv):
            v = 2 * math.pi * j / nv
            rr = ring + tube * math.cos(v)
            row.append(bm.verts.new(at(x + rr * math.cos(u), 0.3 + tube * 0.85 * math.sin(v), south + rr * math.sin(u))))
        grid.append(row)
    for i in range(nu):
        for j in range(nv):
            a, b = grid[i], grid[(i + 1) % nu]
            bm.faces.new((a[j], b[j], b[(j + 1) % nv], a[(j + 1) % nv]))
    kit.add(bm, colour, paint="fabric")
    kit.lathe([(0.64, 0.22), (0.62, 0.29), (0.5, 0.34), (0.3, NEST_TOP - 0.01), (0.0, NEST_TOP)], cushion, seg=32,
              paint="fabric", m=Matrix.Translation(at(x, 0.0, south)))


def screen(kit: room_kit.Kit, x: float) -> None:
    """A privacy screen between two beds, from the wall to SCREEN_FRONT: a white wooden frame (two
    posts on little feet, a rail top and bottom) round a pink cloth that hangs in soft folds. All
    of it stays SCREEN_HALF either side of x (its block)."""
    back, front = -D / 2 + 0.03, SCREEN_FRONT
    post = 0.055
    for z in (back + post / 2, front - post / 2):
        kit.box((x, 1.06, z), (post, 2.1, post), FRAME, 0.012, segments=1, paint="wood")
        foot = 0.14 if z > back + 0.1 else post + 0.012
        # Each foot 3 mm inside its post's outer face and 2 mm off the floor (no two faces in one plane).
        kit.box((x, 0.032, min(max(z, back + 0.003 + foot / 2), front - 0.003 - foot / 2)), (2 * SCREEN_HALF, 0.06, foot),
                FRAME, 0.015, segments=1, paint="wood")
        kit.ball((x, 2.13, z), 0.04, FRAME, seg=8, paint="wood")
    for y in (0.3, 1.98):
        kit.box((x, y, (back + front) / 2), (0.045, 0.05, front - back - 2 * post + 0.01), FRAME, 0.01, segments=1,
                paint="wood")
    # The cloth: a sheet each side (2 cm apart), waving in soft folds, each facing its own way, so
    # it shows from both sides.
    zs = [back + post + (front - back - 2 * post) * i / 24 for i in range(25)]
    for side in (-1, 1):
        bm = bmesh.new()
        rows = [[bm.verts.new(at(x + side * 0.01 + 0.01 * math.sin(2 * math.pi * i / 6), yy, z)) for i, z in enumerate(zs)]
                for yy in (0.33, 1.95)]
        for i in range(len(zs) - 1):
            bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        bm.normal_update()
        if next(iter(bm.faces)).normal.x * side < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
        kit.add(bm, PINK, paint="fabric", recalc=False)


def check_in_desk(kit: room_kit.Kit, empties: list) -> None:
    """The check-in desk: a red counter with rounded corners on a wooden plinth, a white top that
    overhangs it, its sign at the front; on top a gold desk bell, a clipboard with a pen and a
    little vase of flowers."""
    cx, cz, cw, cd = CHECK_IN
    kit.box((cx, 0.05, cz), (cw - 0.08, 0.1, cd - 0.08), WOOD_DARK, 0.02, segments=1)
    kit.box((cx, 0.55, cz), (cw, 0.92, cd), DEEP, 0.1, segments=2)
    # Two white bands round the counter, just proud of it.
    for y in (0.22, 0.9):
        kit.box((cx, y, cz), (cw + 0.012, 0.04, cd + 0.012), WHITE, 0.012, segments=2)
    kit.box((cx, 1.06, cz), (cw + 0.15, 0.12, cd + 0.1), WHITE, 0.05)
    sign(kit, cx, 0.6, cz + cd / 2 + 0.06, 1.25, "Check in", 0.32)
    top = 1.12
    # The desk bell: a gold dome on a dark round foot, its button on top.
    bx, bz = cx + 0.5, cz + 0.12
    kit.cyl((bx, top + 0.015, bz), 0.075, 0.03, WOOD_DARK, seg=24)
    kit.lathe([(0.07, 0.0), (0.068, 0.02), (0.055, 0.05), (0.03, 0.07), (0.0, 0.075)], GOLD, seg=24,
              m=Matrix.Translation(at(bx, top + 0.03, bz)))
    kit.cyl((bx, top + 0.115, bz), 0.012, 0.03, GOLD, seg=10)
    # The clipboard (sign-in sheet) and a pen beside it.
    kx, kz = cx - 0.2, cz + 0.08
    kit.box((kx, top + 0.006, kz), (0.3, 0.012, 0.4), WOOD, 0.004, segments=1, turn=0.15)
    kit.box((kx, top + 0.014, kz + 0.02), (0.25, 0.004, 0.32), CREAM, 0.001, segments=1, turn=0.15)
    kit.box((kx - 0.025, top + 0.02, kz - 0.17), (0.1, 0.02, 0.035), GOLD, 0.005, segments=2, turn=0.15)
    pen = [at(kx + 0.2, top + 0.008, kz - 0.1), at(kx + 0.24, top + 0.008, kz + 0.1)]
    kit.tube(pen, 0.008, SOFT, sides=6)
    # A little vase with three flowers at the back corner.
    vx, vz = cx - 0.62, cz - 0.2
    kit.lathe([(0.0, 0.0), (0.05, 0.0), (0.065, 0.06), (0.04, 0.13), (0.045, 0.15), (0.0, 0.15)], CREAM, seg=20,
              m=Matrix.Translation(at(vx, top, vz)))
    for i, (dx, dz, tall) in enumerate(((0.0, 0.0, 0.27), (-0.04, 0.02, 0.23), (0.04, -0.01, 0.24))):
        stem = [at(vx, top + 0.12, vz), at(vx + dx, top + tall, vz + dz)]
        kit.tube(stem, 0.006, BUSH[1], sides=5)
        kit.ball((vx + dx, top + tall + 0.015, vz + dz), 0.03, FLOWER[i], seg=8, paint="fabric")
    empties.append(empty("Npc", NPC[0], 0.0, NPC[1]))
    empties.append(empty("Counter", COUNTER[0], 0.0, COUNTER[1]))


def flask(kit: room_kit.Kit, x: float, up: float, south: float, colour: tuple, s: float = 1.0) -> None:
    """A round potion flask: a glass belly holding its colour, a neck, a lip, a cork."""
    kit.lathe([(0.0, 0.0), (0.06 * s, 0.003), (0.1 * s, 0.05 * s), (0.105 * s, 0.1 * s), (0.08 * s, 0.16 * s),
               (0.035 * s, 0.19 * s), (0.032 * s, 0.25 * s), (0.04 * s, 0.26 * s), (0.04 * s, 0.27 * s),
               (0.0, 0.27 * s)], colour, seg=16, m=Matrix.Translation(at(x, up, south)))
    # A paler glint band round the belly, just proud of it.
    kit.lathe([(0.1035 * s, 0.075 * s), (0.107 * s, 0.1 * s), (0.1 * s, 0.125 * s)], BOTTLE, seg=16,
              m=Matrix.Translation(at(x, up, south)))
    kit.cyl((x, up + 0.29 * s, south), 0.028 * s, 0.05 * s, WOOD, seg=12, bevel=0.005)


def healer_cabinet(kit: room_kit.Kit) -> None:
    """The healer's cabinet: a white cupboard on four short wooden legs with two doors (gold
    knobs), a wooden top, three potion flasks and a first-aid box with our heart. All of it stays
    inside HEALER_DESK (its block; the knobs just inside its front)."""
    hx, hz, hw, hd = HEALER_DESK
    for dx in (-hw / 2 + 0.1, hw / 2 - 0.1):
        for dz in (-hd / 2 + 0.1, hd / 2 - 0.12):
            kit.cyl((hx + dx, 0.06, hz + dz), 0.03, 0.12, WOOD_DARK, r2=0.035, seg=12)
    kit.box((hx, 0.5, hz - 0.02), (hw - 0.06, 0.78, hd - 0.12), WHITE, 0.04, segments=2)
    front = hz - 0.02 + (hd - 0.12) / 2
    for dx in (-0.355, 0.355):
        kit.box((hx + dx, 0.5, front + 0.006), (0.66, 0.66, 0.016), CREAM, 0.012, segments=1)
        kit.ball((hx + dx * 0.12, 0.62, front + 0.026), 0.022, GOLD, seg=12)
    kit.box((hx, 0.915, hz - 0.02), (hw, 0.05, hd - 0.04), WOOD, 0.015, segments=1)
    top = 0.94
    for i, c in enumerate(POTIONS):
        flask(kit, hx - 0.52 + i * 0.27, top, hz - 0.05 + 0.06 * (i % 2), c, 1.0 - 0.08 * (i % 2))
    # The first-aid box: white with a red lid band and our heart on its front.
    kx, kz = hx + 0.38, hz - 0.03
    kit.box((kx, top + 0.11, kz), (0.42, 0.22, 0.3), WHITE, 0.03, segments=2)
    kit.box((kx, top + 0.2, kz), (0.43, 0.05, 0.31), SOFT, 0.015, segments=2)
    kit.box((kx, top + 0.235, kz), (0.14, 0.025, 0.04), DEEP, 0.01, segments=2)
    heart(kit, kx, top + 0.1, kz + 0.15, 0.13, thick=0.012)


def leaf(kit: room_kit.Kit, base: tuple, angle: float, reach: float, rise: float, droop: float, width: float,
         colour: tuple) -> None:
    """One long leaf (the home's house plant's) from `base` out along `angle` (radians from +x
    towards +z): rising, arching over, drooping `droop` at its tip, folded along its vein."""
    n = 7
    d = Vector((math.cos(angle), 0.0, math.sin(angle)))
    across = Vector((-math.sin(angle), 0.0, math.cos(angle)))
    bm = bmesh.new()
    rows = []
    for i in range(n + 1):
        t = i / n
        mid = Vector(base) + d * reach * t + Vector((0.0, rise * math.sin(math.pi * 0.5 * min(1.0, t * 1.6)) - droop * t * t, 0.0))
        w = width * (math.sin(math.pi * t) ** 0.7 if i < n else 0.0) + (0.012 if i == 0 else 0.0)
        if i == n:
            rows.append([bm.verts.new(at(*mid))])
            continue
        fold = Vector((0.0, w * 0.3, 0.0))
        rows.append([bm.verts.new(at(*(mid + across * w))), bm.verts.new(at(*(mid + fold))),
                     bm.verts.new(at(*(mid - across * w)))])
    for a, b in pairwise(rows):
        if len(b) == 1:
            bm.faces.new((a[0], a[1], b[0]))
            bm.faces.new((a[1], a[2], b[0]))
        else:
            bm.faces.new((a[0], a[1], b[1], b[0]))
            bm.faces.new((a[1], a[2], b[2], b[1]))
    bm.normal_update()
    if rows[n // 2][1].link_faces[0].normal.z < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.008)
    kit.add(bm, colour, paint="plain", recalc=False)


def plant(kit: room_kit.Kit, x: float, south: float) -> None:
    """A leafy plant in a terracotta pot with a rolled rim, its leaves arching out over an oval
    PLANT_REACH round the pot (its block)."""
    kit.lathe([(0.0, 0.0), (0.16, 0.0), (0.19, 0.03), (0.22, 0.33), (0.255, 0.35), (0.265, 0.4),
               (0.25, 0.43), (0.225, 0.42), (0.215, 0.39), (0.0, 0.39)], POT, seg=32,
              m=Matrix.Translation(at(x, 0.0, south)))
    kit.cyl((x, 0.395, south), 0.214, 0.01, SOIL, seg=32)
    rng = random.Random(int(1000 * (x + 7)))
    rx, rz = PLANT_REACH
    for i in range(13):
        a = 2 * math.pi * i / 13 + rng.uniform(-0.15, 0.15)
        # Outer leaves at 0 and nearly 180 degrees, so the plant reaches its block's ends east and west.
        inner = i % 3 == 1
        edge = 1.0 / math.sqrt((math.cos(a) / rx) ** 2 + (math.sin(a) / rz) ** 2) - 0.05
        reach = edge * (0.55 if inner else 0.98)
        leaf(kit, (x + 0.04 * math.cos(a), 0.4, south + 0.04 * math.sin(a)), a, reach, 0.75 if inner else 0.55,
             0.15 if inner else 0.38, 0.07 if inner else 0.085, BUSH[(i + (1 if inner else 0)) % 3])


def side_walls(kit: room_kit.Kit) -> list:
    """What hangs on the side walls: two curtained windows, a board of drawings, a chart to grow up along, a
    shelf of jars, a clock and a picture. Nothing under 1.6 m stands out more than a hand. Returns the lamps."""
    lamps = [room_parts.window(kit, wall, -0.9, SIZE, 1.15, 1.77, 2.45, FRAME, ROSE, GOLD, (2, 2), seed=seed, tie=THREAD)
             for wall, seed in (("left", 4), ("right", 6))]
    # The board of drawings, over the check-in desk.
    k = Kit(painted=True)
    y = 1.86
    room_parts.frame(k, 0.0, y, 1.25, 0.8, WOOD, C("c99a66"), 0.05)
    rng = random.Random(9)
    for i, (px, py, w, h) in enumerate(((-0.42, 0.16, 0.3, 0.36), (-0.08, 0.2, 0.28, 0.28), (0.3, 0.14, 0.36, 0.4), (-0.36, -0.24, 0.36, 0.24), (0.04, -0.17, 0.26, 0.34),
                                        (0.38, -0.25, 0.3, 0.2))):
        t = rng.uniform(-0.08, 0.08)
        def put(points: list, out: float, c: tuple, px=px, py=py, t=t) -> None:
            room_parts.poly(k, [(px + a * math.cos(t) - b * math.sin(t), y + py + a * math.sin(t) + b * math.cos(t)) for a, b in points], out, c, "plain")
        put([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.015 + i * 0.0007, C("fbf6ea"))
        out = 0.0225
        if i % 3 == 0:
            put([(a * 0.5, b * 0.5) for a, b in heart_outline(w * 0.9, 20)], out, HEART)
        elif i % 3 == 1:
            put(room_parts.round_points(0.0, -0.01, w * 0.27, 12), out, (C("e08a3c"), C("4b87d6"))[i % 2])
            for s in (-1, 1):
                put([(s * w * 0.1, w * 0.2), (s * w * 0.28, w * 0.12), (s * w * 0.26, w * 0.4)], out, (C("e08a3c"), C("4b87d6"))[i % 2])
                put(room_parts.round_points(s * w * 0.1, 0.02, 0.014, 6), out + 0.001, WOOD_DARK)
        else:
            put([(-w * 0.4, -h * 0.35), (w * 0.4, -h * 0.35), (w * 0.4, -h * 0.12), (-w * 0.4, -h * 0.12)], out, C("7dbb5e"))
            put(room_parts.round_points(w * 0.2, h * 0.2, w * 0.13, 10), out, C("f2c33a"))
            put([(-w * 0.28, -h * 0.12), (0.0, -h * 0.12), (-w * 0.14, h * 0.2)], out + 0.001, C("c8643c"))
        k.ball((px, y + py + h / 2 - 0.02, 0.026), 0.012, (HEART, C("3873ce"), GOLD)[i % 3], seg=6)
    room_parts.pour(kit, k, room_parts.on_wall("left", 0.85, SIZE))
    # How tall is your titan? A long chart with marks and paw prints.
    k = Kit(painted=True)
    room_parts.poly(k, [(-0.2, 0.98), (0.2, 0.98), (0.2, 2.42), (-0.2, 2.42)], 0.028, C("fbf1da"), "fabric")
    for up in (0.98, 2.44):
        k.cyl((0.0, up, 0.032), 0.018, 0.48, WOOD, seg=8, m=Matrix.Rotation(math.pi / 2, 4, "Y"))
    for i in range(13):
        up = 1.08 + i * 0.1
        long_ = 0.12 if i % 5 == 0 else 0.07
        room_parts.poly(k, [(-0.19, up), (-0.19 + long_, up), (-0.19 + long_, up + 0.011), (-0.19, up + 0.011)], 0.03, SOFT, "plain")
    for i, c in enumerate((C("e08a3c"), C("4b87d6"), C("6aa24a"), ROSE)):
        px, up = 0.05 + 0.05 * (i % 2), 1.18 + i * 0.32
        room_parts.poly(k, room_parts.round_points(px, up, 0.045, 10, 0.85), 0.0305, c, "plain")
        for j in range(4):
            a = 0.5 + j * 0.72
            room_parts.poly(k, room_parts.round_points(px + 0.068 * math.cos(a), up + 0.062 * math.sin(a), 0.017, 6), 0.0305, c, "plain")
    room_parts.pour(kit, k, room_parts.on_wall("left", 2.2, SIZE))
    # The jars over the healer's cabinet.
    k = Kit(painted=True)
    room_parts.shelf(k, 0.0, 1.82, 1.5, 0.19, WOOD, WOOD)
    for i, c in enumerate(("e1383f", "f0c050", "8a4fd0", "57a05a", "3873ce")):
        jx, r = -0.58 + i * 0.22, 0.066 + 0.008 * (i % 2)
        tall = 0.16 + 0.05 * ((i * 2) % 3) / 2
        with k.shining(0.12):
            k.lathe([(0.0, 0.0), (r, 0.0), (r, tall * 0.8), (r * 0.8, tall * 0.92)], C(c), seg=14, m=Matrix.Translation(at(jx, 1.82, 0.1)))
        k.lathe([(r * 0.82, tall * 0.9), (r * 0.86, tall * 1.08), (0.0, tall * 1.1)], WOOD, seg=14, m=Matrix.Translation(at(jx, 1.82, 0.1)))
        k.lathe([(r * 1.02, tall * 0.25), (r * 1.02, tall * 0.6)], CREAM, seg=14, m=Matrix.Translation(at(jx, 1.82, 0.1)))
    bear(k, 0.56, 1.82, 0.1, C("8f6a4c"))
    room_parts.pour(kit, k, room_parts.on_wall("right", 0.6, SIZE))
    k = Kit(painted=True)
    room_parts.clock(k, 0.0, 2.42, 0.19, SOFT)
    room_parts.pour(kit, k, room_parts.on_wall("right", 0.6, SIZE))
    k = Kit(painted=True)
    room_parts.frame(k, 0.0, 1.95, 0.8, 0.62, FRAME, None, 0.05)
    room_parts.landscape(k, 0.0, 1.95, 0.8, 0.62, "lake")
    room_parts.pour(kit, k, room_parts.on_wall("right", 2.2, SIZE))
    return lamps


def ward(kit: room_kit.Kit, empties: list) -> list:
    lamps = side_walls(kit)
    for i, x in enumerate(BED_X):
        bed_panel(kit, x, i)
        wall_lamp(kit, x + 0.55)
        lamps.append(room_finish.Lamp((x + 0.55, 1.82, -D / 2 + 0.42), (1.0, 0.74, 0.45), 0.55, 0.05))
        nest(kit, x, BEDS_Z, BED_CLOTHS[i], CUSHIONS[i])
        empties.append(empty(f"TitanSpot{i + 1}", x, NEST_TOP, BEDS_Z))
    for x in SCREENS_X:
        screen(kit, x)
    healer_cabinet(kit)
    check_in_desk(kit, empties)
    for x, s in PLANTS:
        plant(kit, x, s)
    # The two lamps under the ceiling (RoomShell draws them, with the beams).
    return lamps + [room_finish.Lamp((x, 2.76, 0.9), (1.0, 0.84, 0.62), 1.2, 0.15) for x in (-1.7, 1.7)]


def inside(blend_dir: str) -> list:
    """The ward as two painted meshes, each with its own baked textures: Room (the floor, walls,
    trims, the rug and the doormat) and Ward (the beds, the furniture and what hangs on the walls);
    then the empties."""
    room_paint.LIT_EDGES = True
    shell = Kit(painted=True)
    room(shell)
    rug(shell, 0.0, 0.9)
    kit = Kit(painted=True)
    empties: list = []
    lamps = ward(kit, empties)
    obs = [shell.mesh("Room"), kit.mesh("Ward")]
    print("MEDICAL inside: %d hidden faces taken out" % room_finish.cull(obs))
    room_finish.finish(obs, blend_dir, "Ward", lamps, (W / 2, D / 2), dim=0.92, lift=0.75)
    return obs + empties


def blocks() -> list:
    """What the tamer cannot walk through inside: [cx, cz, w, d(, corner radius)] on the room's floor plan. A bed's
    block reaches back to the wall at its middle (its lamp hangs there); its round corners leave a
    sliver either side at the back, between it and the screens, far too narrow for the tamer. The
    screens between the beds reach back to the wall too."""
    back = -D / 2
    bed_front = BEDS_Z + NEST_R
    # A bed's front is round (the nest), so its block is too: the tamer slides round it.
    out = [[x, (back + bed_front) / 2, 2 * NEST_R, bed_front - back, NEST_R] for x in BED_X]
    out += [[x, (back + SCREEN_FRONT) / 2, 2 * SCREEN_HALF, SCREEN_FRONT - back] for x in SCREENS_X]
    out.append([CHECK_IN[0], CHECK_IN[1], CHECK_IN[2] + 0.15, CHECK_IN[3] + 0.16])
    out.append([HEALER_DESK[0], HEALER_DESK[1], HEALER_DESK[2], HEALER_DESK[3]])
    out += [[x, s, 2 * PLANT_REACH[0], 2 * PLANT_REACH[1], PLANT_REACH[1]] for x, s in PLANTS]
    out += [[s * (KERB_GAP / 2 + KERB_W / 2), D / 2 + 0.12, KERB_W, 0.24] for s in (-1, 1)]
    return [[round(v, 3) for v in b] for b in out]


def export(obs: list, name: str, out_dir: str, blend_dir: str, painted: bool = False) -> None:
    """A painted model (the inside) takes its baked textures (JPEG) and UVs along, written next to
    the GLB as Godot takes them out (room_paint.take_out_textures)."""
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    glb = os.path.join(out_dir, name + ".glb")
    if painted:
        room_paint.export_painted(glb)
        room_paint.take_out_textures(glb, out_dir)
    else:
        bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=True,
                                  export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                                  export_texcoords=False, export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, name + ".blend"))
    for ob in obs:
        if ob.type == "MESH":
            tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
            dx, dy, dz = ob.dimensions
            print(f"PIECE {name}/{ob.name} tris={tris} mats={len(ob.data.materials)} size={dx:.2f}x{dy:.2f}x{dz:.2f}")


def footprint(obs: list) -> list:
    """[x, height, z]: twice the furthest reach from the middle across and front to back, and the top."""
    reach_x = reach_z = top = 0.0
    for ob in obs:
        if ob.type != "MESH":
            continue
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            reach_x, reach_z, top = max(reach_x, abs(p.x)), max(reach_z, abs(p.y)), max(top, p.z)
    return [round(reach_x * 2, 3), round(top, 3), round(reach_z * 2, 3)]


def main() -> None:
    a = piece_kit.args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    piece_kit.clear_scene()
    outs = outside()
    bpy.context.view_layer.update()
    size = footprint(outs)
    export(outs, "outside", a.out, a.blend_dir)
    piece_kit.clear_scene()
    export(inside(a.blend_dir), "inside", a.out, a.blend_dir, painted=True)
    info = {
        "footprint": size,
        "door": [0.0, PORCH_FRONT],
        "room": [W, D],
        "blocks": blocks(),
        "spots": {"npc": list(NPC), "counter": list(COUNTER)},
    }
    # One field a line, one block a line.
    lines = [f'  "{k}": {json.dumps(v)}' for k, v in info.items() if k != "blocks"]
    blocks_text = ",\n".join("    " + json.dumps(b) for b in info["blocks"])
    lines.insert(3, f'  "blocks": [\n{blocks_text}\n  ]')
    with open(os.path.join(a.out, "building.json"), "w") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")
    print("BUILDING", json.dumps(info))


main()
