"""The Titan Daycare's room, as assets/story/buildings/daycare/inside.glb with its painted pictures, and building.json (the
building contract, BuildingList). A bright playroom: three round training mats along the back wall (a dummy to push, a hoop to jump
through, steps to climb), the keeper's desk on the left, a tub of balls and a toy shelf on the right, a round rug with a paw print.

Run from the repo root (headless Blender, or bpy as a package):
  python3 scripts/daycare/blender/build_daycare_room.py --out assets/story/buildings/daycare --blend-dir <scratch folder>
ROOM_DRAFT=1 bakes small and quick, to look at only. Built and painted as the other rooms are (scripts/story/blender/room_*.py):
metres, Godot axes (y up, +z south towards the camera), its origin at the floor's middle. Empty nodes TitanSpot1..3 (on the mats),
Npc (behind the desk) and Counter (where the tamer talks to the keeper).
"""
import argparse
import json
import math
import os
import random
import sys

import bpy  # first: as a package it brings bmesh
import bmesh
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "story", "blender"))
import piece_kit  # noqa: E402
import room_finish  # noqa: E402
import room_kit  # noqa: E402
import room_paint  # noqa: E402
import room_parts  # noqa: E402
from room_kit import C, at  # noqa: E402

W, D, H = 9.0, 7.0, 3.0
SIZE = (W, D)
KERB_GAP = 2.2
KERB_W = (W + 0.6 - KERB_GAP) / 2 - 0.005
WAINSCOT = 0.94
FOOTPRINT, DOOR = (4.2, 5.1, 5.0), (0.0, 1.75)        # build_daycare_house.py's

SKY, CREAM, SUN, CORAL, BLUE = C("84bdd8"), C("ecdfc4"), C("e0a93a"), C("cf5040"), C("3f6cb2")
MINT, PINK, WHITE, NAVY = C("5fae84"), C("e08e92"), C("f4eee0"), C("2f4470")
FLOOR = (C("a8703f"), C("9a6438"), C("b47e4c"))
WOOD, WOOD_DARK, GOLD = C("b9824c"), C("7a4a2a"), C("e0b050")
BALLS = (CORAL, SUN, BLUE, MINT, PINK)
PAINT_OF = {WOOD: "wood", WOOD_DARK: "wood", GOLD: "metal", **{c: "floor" for c in FLOOR}}

MATS_X, MATS_Z, MAT_R, MAT_TOP = (-2.75, 0.0, 2.75), -2.35, 1.0, 0.17
MAT_COLOURS = (CORAL, SUN, BLUE)
DESK = (-3.3, 0.75, 1.7, 0.7)           # x, z, wide, deep
NPC, COUNTER = (-3.3, -0.15), (-3.3, 1.75)
TUB = (3.35, 0.75, 0.88)                # x, z, radius
PLANTS = ((-4.05, 2.85), (4.05, 2.85))


def Kit() -> room_kit.Kit:  # noqa: N802
    kit = room_kit.Kit(True, PAINT_OF)
    kit.rng = random.Random(1230)
    return kit


def empty(name: str, x: float, up: float, south: float) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, None)
    ob.location = at(x, up, south)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def paw(x: float, y: float, r: float) -> list:
    """A paw print's five outlines round (x, y), its toes towards +y."""
    out = []
    for a, u, s in ((0.0, -0.15, 0.6), (-0.62, 0.42, 0.25), (-0.23, 0.74, 0.27), (0.23, 0.74, 0.27), (0.62, 0.42, 0.25)):
        out.append(room_parts.round_points(x + a * r, y + u * r, s * r, 16, 0.84 if s > 0.5 else 1.1))
    return out


def shell(kit: room_kit.Kit) -> None:
    """Floor, walls (cream boards under a sky-blue paper with white stars), trims, kerbs, doormat, rug."""
    room_parts.planks(kit, SIZE, FLOOR, 1230)
    kit.box((0, H / 2, -D / 2 - 0.16), (W + 0.59, H, 0.3), BLUE, 0.0, segments=1)
    for s in (-1, 1):
        kit.box((s * (W / 2 + 0.16), H / 2, -0.025), (0.3, H - 0.01, D + 0.25), BLUE, 0.0, segments=1)
        kit.box((s * (KERB_GAP / 2 + KERB_W / 2), 0.13, D / 2 + 0.12), (KERB_W - 0.02, 0.26, 0.2), CREAM, 0.02, segments=2, paint="boards")
        kit.box((s * (KERB_GAP / 2 + KERB_W / 2), 0.28, D / 2 + 0.12), (KERB_W, 0.05, 0.24), SUN, 0.02, segments=2, paint="wood")
    room_parts.wall_faces(kit, SIZE, WAINSCOT, H, 0.0, SKY, "paper-star")
    room_parts.wall_faces(kit, SIZE, 0.0, WAINSCOT, 0.02, CREAM, "boards")
    room_parts.skirting(kit, SIZE, SUN, 0.18, 0.06)
    room_parts.rail(kit, SIZE, WAINSCOT, SUN, 0.06, 0.06)
    room_parts.cornice(kit, SIZE, H, WHITE, SUN, 0.06)
    room_parts.corner_posts(kit, SIZE, H, CREAM, SUN)
    room_parts.mat(kit, 0.0, D / 2 - 0.45, 1.3, 0.6, CORAL, WHITE)
    room_parts.round_rug(kit, 0.0, 0.95, 1.4, 1.3, C("f0d9a0"), BLUE, (WHITE, CORAL), WHITE, 14, middle="none")
    for ring in paw(0.0, 0.0, 0.62):
        room_parts.floor_poly(kit, [(a, 0.95 - b) for a, b in ring], 0.0296, CORAL)


def mat(kit: room_kit.Kit, x: float, which: int) -> None:
    """A round padded training mat with a star, and its own thing to practise on at the back."""
    code, place = MAT_COLOURS[which], Matrix.Translation(at(x, 0.0, MATS_Z))
    kit.lathe([(MAT_R, 0.0), (MAT_R, 0.11), (MAT_R - 0.05, MAT_TOP), (MAT_R - 0.16, MAT_TOP + 0.005), (0.0, MAT_TOP)], code, seg=48, paint="fabric", m=place)
    kit.lathe([(MAT_R - 0.17, MAT_TOP + 0.006), (MAT_R - 0.24, MAT_TOP + 0.007)], WHITE, seg=48, paint="fabric", m=place)
    room_parts.floor_poly(kit, [(x + a, MATS_Z - b) for a, b in room_parts.star_points(0.0, 0.0, 0.52, 5, 0.5)], MAT_TOP + 0.008, WHITE)
    back = MATS_Z - 0.62
    if which == 0:                                                       # a stuffed dummy on a spring, a target on its belly
        kit.lathe([(0.24, 0.0), (0.24, 0.05), (0.05, 0.08), (0.05, 0.2)], WOOD_DARK, seg=20, m=Matrix.Translation(at(x - 0.5, MAT_TOP, back)))
        kit.lathe([(0.0, 0.18), (0.2, 0.2), (0.27, 0.42), (0.26, 0.72), (0.2, 0.95), (0.23, 1.1), (0.2, 1.28), (0.0, 1.36)], C("d9bd8a"), seg=24, paint="fabric", m=Matrix.Translation(at(x - 0.5, MAT_TOP, back)))
        for r, c, out in ((0.17, CORAL, 0.262), (0.115, WHITE, 0.272), (0.06, CORAL, 0.282)):
            kit.disc((x - 0.5, MAT_TOP + 0.58, back + out - 0.02), r, 0.04, c, seg=24, paint="fabric")
        for s in (-1, 1):
            kit.ball((x - 0.5 + s * 0.08, MAT_TOP + 1.16, back + 0.2), 0.026, NAVY, seg=10)
            kit.ball((x - 0.5 + s * 0.17, MAT_TOP + 1.36, back), 0.08, C("d9bd8a"), seg=12, paint="fabric")
    elif which == 1:                                                     # a hoop to jump through
        for s in (-1, 1):
            kit.box((x + s * 0.5, MAT_TOP + 0.03, back), (0.16, 0.06, 0.4), WOOD_DARK, 0.02, segments=2)
            kit.box((x + s * 0.5, MAT_TOP + 0.42, back), (0.07, 0.8, 0.07), WOOD, 0.015, segments=2)
        cy, r = MAT_TOP + 0.92, 0.5
        for k in range(12):
            a0, a1 = math.tau * k / 12, math.tau * (k + 1) / 12
            pts = [at(x + r * math.cos(a0 + (a1 - a0) * j / 4), cy + r * math.sin(a0 + (a1 - a0) * j / 4), back) for j in range(5)]
            kit.tube(pts, 0.052, (CORAL, WHITE)[k % 2], sides=10)
    else:                                                                # three steps to climb, a flag on top
        for k, (dx, tall) in enumerate(((-0.42, 0.24), (0.0, 0.46), (0.42, 0.68))):
            kit.box((x + dx, MAT_TOP + tall / 2, back), (0.4, tall, 0.42), (SUN, MINT, CORAL)[k], 0.045, segments=2, paint="fabric")
        kit.tube([at(x + 0.52, MAT_TOP + 0.66, back - 0.1), at(x + 0.52, MAT_TOP + 1.42, back - 0.1)], 0.018, WOOD, sides=8)
        kit.prism([(0.0, 0.0), (0.34, 0.12), (0.0, 0.26)], 0.02, BLUE, Matrix.Translation(at(x + 0.52, MAT_TOP + 1.12, back - 0.1)))


def back_wall(kit: room_kit.Kit) -> None:
    """Over each mat a round board with a paw and the mat's number, a long string of flags over all of them."""
    k = Kit()
    for i, x in enumerate(MATS_X):
        k.disc((x, 1.82, 0.025), 0.4, 0.05, WHITE, seg=40, paint="wood")
        k.lathe([(0.4, 0.0), (0.425, 0.02), (0.4, 0.045)], MAT_COLOURS[i], seg=40, paint="wood", m=Matrix.Translation(at(x, 1.82, 0.02)) @ Matrix.Rotation(math.pi / 2, 4, "X"))
        for ring in paw(x, 1.84, 0.27):
            room_parts.poly(k, ring, 0.052, MAT_COLOURS[i], "plain")
        k.text(str(i + 1), (x, 1.8, 0.055), 0.2, WHITE, 0.2)
    room_parts.bunting(k, -4.3, 4.3, 2.62, 0.16, 0.07, [CORAL, SUN, BLUE, MINT, PINK], 0.17)
    for x in (-1.37, 1.37):                                              # what a titan learns, drawn on two posters
        room_parts.frame(k, x, 1.74, 0.62, 0.8, WOOD, WHITE, 0.045)
    for j, (px, py, r, c) in enumerate(((-1.52, 1.5, 0.1, MINT), (-1.4, 1.72, 0.13, MINT), (-1.23, 1.95, 0.17, MINT))):
        room_parts.poly(k, room_parts.round_points(px, py, r, 18), 0.026 + 0.001 * j, c, "plain")
        for s in (-1, 1):
            room_parts.poly(k, room_parts.round_points(px + s * r * 0.35, py + r * 0.1, r * 0.13, 8), 0.031, NAVY, "plain")
            room_parts.poly(k, [(px + s * r * 0.35, py + r * 0.85), (px + s * r * 0.9, py + r * 0.6), (px + s * r * 0.85, py + r * 1.35)], 0.0262, c, "plain")
    room_parts.poly(k, room_parts.star_points(1.37, 1.8, 0.24), 0.026, SUN, "plain")
    room_parts.poly(k, [(1.14, 1.42), (1.6, 1.42), (1.6, 1.49), (1.14, 1.49)], 0.026, CORAL, "plain")
    room_parts.pour(kit, k, room_parts.on_wall("back", 0.0, SIZE))


def desk(kit: room_kit.Kit, empties: list) -> None:
    """The keeper's desk: a blue counter with a cream top, a bell, a book of names, a jar of treats."""
    x, z, w, d = DESK
    kit.box((x, 0.05, z), (w - 0.08, 0.1, d - 0.08), WOOD_DARK, 0.02, segments=1)
    kit.box((x, 0.53, z), (w, 0.88, d), BLUE, 0.09, segments=2, paint="wood")
    for y in (0.2, 0.86):
        kit.box((x, y, z), (w + 0.012, 0.04, d + 0.012), SUN, 0.012, segments=2, paint="wood")
    kit.box((x, 1.01, z), (w + 0.14, 0.09, d + 0.1), WHITE, 0.035, segments=2, paint="wood")
    front, top = z + d / 2, 1.055
    kit.box((x, 0.53, front + 0.012), (1.24, 0.4, 0.05), SUN, 0.02, segments=2, paint="wood")
    kit.box((x, 0.53, front + 0.03), (1.14, 0.3, 0.04), WHITE, 0.012, segments=2, paint="wood")
    kit.text("Daycare", (x, 0.53, front + 0.053), 0.2, NAVY, 0.95)
    m = Matrix.Translation(at(x + 0.55, top, z + 0.1))
    kit.lathe([(0.085, 0.0), (0.085, 0.03), (0.0, 0.03)], WOOD_DARK, seg=24, m=m)
    kit.lathe([(0.075, 0.03), (0.07, 0.055), (0.05, 0.09), (0.02, 0.105), (0.0, 0.13)], GOLD, seg=24, m=m)
    for s, turn in ((-1, 0.06), (1, -0.06)):                             # the open book of names
        kit.box((x - 0.12 + s * 0.13, top + 0.018, z + 0.08), (0.25, 0.026, 0.34), WHITE, 0.008, segments=1, turn=turn, paint="plain")
        for k in range(5):
            kit.box((x - 0.12 + s * 0.13, top + 0.033, z - 0.03 + k * 0.055), (0.17, 0.003, 0.012), NAVY, 0.0, segments=1, turn=turn, paint="plain")
    jar = Matrix.Translation(at(x - 0.62, top, z - 0.02))
    with kit.shining(0.1):
        kit.lathe([(0.0, 0.0), (0.12, 0.0), (0.13, 0.05), (0.13, 0.2), (0.1, 0.25)], C("d6eaee"), seg=24, m=jar)
    kit.lathe([(0.108, 0.245), (0.112, 0.29), (0.0, 0.3)], CORAL, seg=24, m=jar)
    for k in range(7):                                                   # treats seen through it
        a = math.tau * k / 7
        kit.ball((x - 0.62 + 0.112 * math.cos(a), top + 0.06 + 0.05 * (k % 3), z - 0.02 + 0.112 * math.sin(a)), 0.034, BALLS[k % 5], seg=8)
    empties.append(empty("Npc", NPC[0], 0.0, NPC[1]))
    empties.append(empty("Counter", COUNTER[0], 0.0, COUNTER[1]))


def tub(kit: room_kit.Kit) -> None:
    """A round padded tub full of balls."""
    x, z, r = TUB
    place = Matrix.Translation(at(x, 0.0, z))
    kit.lathe([(r, 0.0), (r, 0.36), (r - 0.05, 0.45), (r - 0.13, 0.45), (r - 0.18, 0.38), (r - 0.18, 0.2), (0.0, 0.2)], MINT, seg=48, paint="fabric", m=place)
    for k in range(12):
        a = math.tau * k / 12
        with_paw = room_parts.round_points(0.0, 0.0, 0.075, 12)
        m = place @ Matrix.Rotation(-a, 4, "Z") @ Matrix.Translation(at(0.0, 0.2, r + 0.004))
        bm = bmesh.new()
        bm.faces.new([bm.verts.new(at(p, q, 0.0)) for p, q in with_paw])
        kit.add(bm, WHITE, paint="plain", m=m, recalc=False)
    rng = random.Random(4)
    spots = []
    for _ in range(400):
        a, far = rng.uniform(0, math.tau), (r - 0.29) * math.sqrt(rng.random())
        p = (far * math.cos(a), far * math.sin(a))
        if all(math.dist(p, q) > 0.17 for q in spots):
            spots.append(p)
    for i, (dx, dz) in enumerate(spots):
        kit.ball((x + dx, 0.34 + rng.uniform(-0.02, 0.05), z + dz), 0.105, BALLS[i % 5], seg=14, paint="plain")
    kit.ball((x - r - 0.22, 0.1, z + 0.62), 0.1, CORAL, seg=16, paint="plain")


def sides(kit: room_kit.Kit) -> list:
    """A curtained window each side; a height chart, a clock and drawings on the left, the toy shelf on the right."""
    lamps = [room_parts.window(kit, wall, -1.2, SIZE, 1.15, 1.5, 2.4, WHITE, cloth, GOLD, (2, 2), seed=seed, tie=WHITE) for wall, cloth, seed in (("left", SUN, 4), ("right", CORAL, 6))]
    k = Kit()                                                            # how tall are you now? (paw marks going up)
    room_parts.poly(k, [(-0.2, 0.98), (0.2, 0.98), (0.2, 2.42), (-0.2, 2.42)], 0.028, C("fbf1da"), "fabric")
    for i in range(13):
        long = 0.12 if i % 5 == 0 else 0.07
        room_parts.poly(k, [(-0.19, 1.08 + i * 0.1), (-0.19 + long, 1.08 + i * 0.1), (-0.19 + long, 1.092 + i * 0.1), (-0.19, 1.092 + i * 0.1)], 0.03, NAVY, "plain")
    for i, c in enumerate((MINT, BLUE, SUN, CORAL)):
        for ring in paw(0.05 + 0.04 * (i % 2), 1.18 + i * 0.32, 0.075 + 0.012 * i):
            room_parts.poly(k, ring, 0.0305, c, "plain")
    room_parts.pour(kit, k, room_parts.on_wall("left", 2.35, SIZE))
    k = Kit()
    room_parts.clock(k, 0.0, 2.2, 0.22, CORAL)
    room_parts.pour(kit, k, room_parts.on_wall("left", 0.75, SIZE))
    k = Kit()
    for up in (1.38, 1.86):
        room_parts.shelf(k, 0.0, up, 1.7, 0.24, WOOD, WOOD)
    rng = random.Random(8)
    room_parts.books(k, -0.8, -0.35, 1.38, 0.02, 0.28, rng)
    for x, up, r, c in ((-0.15, 1.38, 0.1, SUN), (0.12, 1.38, 0.08, BLUE), (-0.62, 1.86, 0.11, CORAL), (0.62, 1.86, 0.09, MINT)):
        k.ball((x, up + r, 0.12), r, c, seg=16, paint="plain")
    for x, up, c in ((0.55, 1.38, PINK), (-0.1, 1.86, C("d9bd8a"))):       # two stuffed titans
        k.ball((x, up + 0.13, 0.12), 0.13, c, sq=(1.0, 1.0, 0.85), seg=16, paint="fabric")
        k.ball((x, up + 0.3, 0.13), 0.1, c, seg=16, paint="fabric")
        for s in (-1, 1):
            k.ball((x + s * 0.075, up + 0.39, 0.12), 0.04, c, seg=10, paint="fabric")
            k.ball((x + s * 0.036, up + 0.32, 0.22), 0.013, NAVY, seg=8)
            k.ball((x + s * 0.08, up + 0.04, 0.2), 0.05, c, seg=10, paint="fabric")
        k.ball((x, up + 0.285, 0.225), 0.02, NAVY, seg=8)
    room_parts.pour(kit, k, room_parts.on_wall("right", 0.75, SIZE))
    k = Kit()
    room_parts.frame(k, 0.0, 1.7, 0.62, 0.5, WOOD, None, 0.045)
    room_parts.landscape(k, 0.0, 1.7, 0.62, 0.5, "lake")
    room_parts.pour(kit, k, room_parts.on_wall("right", 2.35, SIZE))
    return lamps


def inside(blend_dir: str) -> list:
    room_paint.LIT_EDGES = True
    floor = Kit()
    shell(floor)
    kit = Kit()
    empties: list = []
    lamps = sides(kit)
    back_wall(kit)
    for i, x in enumerate(MATS_X):
        mat(kit, x, i)
        empties.append(empty("TitanSpot%d" % (i + 1), x, MAT_TOP + 0.008, MATS_Z + 0.12))
        lamps.append(room_finish.Lamp((x, 2.5, -D / 2 + 1.5), (1.0, 0.84, 0.6), 0.4, 0.12))
    desk(kit, empties)
    tub(kit)
    for i, (x, z) in enumerate(PLANTS):
        room_parts.tall_plant(kit, x, z, (0.42, 0.3), (CORAL, BLUE)[i], seed=5 + i)
    lamps += [room_finish.Lamp((x, 2.76, 0.9), (1.0, 0.84, 0.62), 1.1, 0.15) for x in (-1.7, 1.7)]      # RoomShell draws them
    obs = [floor.mesh("Room"), kit.mesh("Play")]
    print("DAYCARE inside: %d hidden faces taken out" % room_finish.cull(obs))
    room_finish.finish(obs, blend_dir, "Play", lamps, (W / 2, D / 2), dim=0.92, lift=0.75)
    for ob in obs:
        print("PIECE inside/%s tris=%d" % (ob.name, sum(len(p.vertices) - 2 for p in ob.data.polygons)))
    return obs + empties


def blocks() -> list:
    back, front = -D / 2, MATS_Z + MAT_R
    out = [[x, (back + front) / 2, 2 * MAT_R, front - back, MAT_R] for x in MATS_X]
    out.append([DESK[0], DESK[1], DESK[2] + 0.14, DESK[3] + 0.12])
    out.append([-4.32, DESK[1], 0.36, DESK[3] + 0.12])                   # no way round it by the wall
    out.append([TUB[0], TUB[1], 2 * TUB[2], 2 * TUB[2], TUB[2]])
    out += [[x, z, 0.84, 0.6, 0.3] for x, z in PLANTS]
    out += [[s * (KERB_GAP / 2 + KERB_W / 2), D / 2 + 0.12, KERB_W, 0.24] for s in (-1, 1)]
    return [[round(v, 3) for v in b] for b in out]


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", required=True)
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    piece_kit.clear_scene()
    obs = inside(a.blend_dir)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    glb = os.path.join(a.out, "inside.glb")
    room_paint.export_painted(glb)
    room_paint.take_out_textures(glb, a.out)
    info = {"footprint": list(FOOTPRINT), "door": list(DOOR), "room": [W, D], "blocks": blocks(), "spots": {"npc": list(NPC), "counter": list(COUNTER)}}
    lines = ['  "%s": %s' % (k, json.dumps(v)) for k, v in info.items() if k != "blocks"]
    lines.insert(3, '  "blocks": [\n%s\n  ]' % ",\n".join("    " + json.dumps(b) for b in info["blocks"]))
    with open(os.path.join(a.out, "building.json"), "w") as f:
        f.write("{\n" + ",\n".join(lines) + "\n}\n")


if __name__ == "__main__":
    main()
