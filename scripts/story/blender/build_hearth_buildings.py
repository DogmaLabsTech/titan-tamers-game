"""Builds Hearthfield's four enterable buildings' outsides in headless Blender:
Depot Store (the shop), the Greenhouse (the gym), the Porch House (the inn, home) and Mountain Clinic
(medical), as assets/story/places/hearth/<name>.glb.

Run from the repo root:
  blender -b --factory-startup -P scripts/story/blender/build_hearth_buildings.py -- \
      --out assets/story/places/hearth --blend-dir <scratch folder> [--only depot-store,greenhouse]

Each model keeps its building's contract (assets/story/buildings/<name>/building.json): the
same footprint, origin at the footprint's middle on the ground, the door facing +z, and a "Door" mesh
of the same width whose origin is the hinge (the doorway's west side, on the inside face of the shut
door), so the door spot, the doorway, the step and the room behind it stay exactly where the game expects them
(TownLayout.house_shape() reads them). Behind each doorway a dark hall (faces turned inwards) shows
while the door is open. Windows are on "Glow" (lit at dusk by DayCycle); only the Greenhouse uses
"Glass". The footprint height is the walls' blocking box: a parapet step, dome, cupola or chimney may
rise above it.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hearth_kit import *  # noqa: E402,F401,F403
from hearth_kit import Model, args, at, export, bounds, GLOW, GLASS, PALETTE  # noqa: E402

# Each building's contract, from its building.json and its Door mesh (TownLayout.house_shape):
# footprint (x, height, z), the door's middle x, the door wall's z, the doorway's half width, the hall's
# depth behind the door wall.
CONTRACT = {
    "depot-store": {"building": "shop", "footprint": (6.5, 5.0, 4.5), "door_x": 1.5, "wall": 1.687, "half": 0.53, "hall": 1.11},
    "greenhouse": {"building": "gym", "footprint": (8.198, 4.94, 7.949), "door_x": 0.0, "wall": 3.575, "half": 0.66, "hall": 1.37},
    "porch-house": {"building": "home", "footprint": (5.93, 5.52, 4.46), "door_x": 0.7, "wall": 1.0, "half": 0.48, "hall": 1.01},
    "mountain-clinic": {"building": "medical", "footprint": (5.4, 5.12, 5.99), "door_x": 0.0, "wall": 2.95, "half": 0.538, "hall": 1.126},
}
DOOR_THICK = 0.07
DOOR_TALL = 2.08
# Triangle budget for a building.
BUDGET = (2000, 6500)


def hall(m: Model, c: dict, top: float = 2.25) -> None:
    """The dark hall behind the doorway: a box whose faces look inwards, from the door wall back."""
    x0, x1 = c["door_x"] - c["half"] - 0.02, c["door_x"] + c["half"] + 0.02
    z0, z1 = c["wall"] - c["hall"] - 0.02, c["wall"] - DOOR_THICK - 0.005
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((x1 - x0, z1 - z0, top, 1.0)))
    bmesh.ops.translate(bm, vec=at((x0 + x1) / 2, top / 2 + 0.001, (z0 + z1) / 2), verts=bm.verts)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    # The front face is the doorway itself: leave it open.
    for f in list(bm.faces):
        f.normal_update()
        if f.normal.y > 0.9:  # faces Blender +y = Godot north after reversing: the front (south) face
            bm.faces.remove(f)
    m.add(bm, HALL)
    m.span((x0, x1), (0.0, 0.003), (z1 - 0.01, c["wall"]), HALL)


def span_round_hall(m: Model, c: dict, x: tuple, y: tuple, z: tuple, hex_code: str) -> None:
    """A box like Model.span, less the hall's floor (x and z) where they overlap, so nothing bright lies
    over the dark hall (tests/story/test_buildings.gd looks down into every doorway)."""
    hx0, hx1 = c["door_x"] - c["half"] - 0.02, c["door_x"] + c["half"] + 0.02
    hz0, hz1 = c["wall"] - c["hall"] - 0.02, c["wall"]
    if x[1] <= hx0 or x[0] >= hx1 or z[1] <= hz0 or z[0] >= hz1:
        m.span(x, y, z, hex_code)
        return
    if x[0] < hx0:
        m.span((x[0], hx0), y, z, hex_code)
    if x[1] > hx1:
        m.span((hx1, x[1]), y, z, hex_code)
    if z[0] < hz0:
        m.span((max(x[0], hx0), min(x[1], hx1)), y, (z[0], hz0), hex_code)
    if z[1] > hz1:
        m.span((max(x[0], hx0), min(x[1], hx1)), y, (hz1, z[1]), hex_code)


def door_model(c: dict, build) -> bpy.types.Object:
    """A door leaf `2 * half` wide along +x from its hinge: `build(m, w)` draws it in hinge space
    (x 0..w, up from the sill, z 0..DOOR_THICK forward)."""
    m = Model("Door")
    w = 2 * c["half"]
    build(m, w)
    ob = m.finish()
    ob.location = at(c["door_x"] - c["half"], 0.0, c["wall"] - DOOR_THICK)
    return ob


def panel_door(m: Model, w: float, body: str, trim: str, knob: str, glass_rows: int = 1) -> None:
    m.span((0.0, w), (0.0, DOOR_TALL), (0.0, DOOR_THICK), body)
    # A glazed upper panel and two raised lower panels.
    m.span((0.12, w - 0.12), (1.25, DOOR_TALL - 0.15), (DOOR_THICK, DOOR_THICK + 0.012), WINDOW, GLOW)
    for i in range(glass_rows - 1):
        y = 1.25 + (DOOR_TALL - 1.4) * (i + 1) / glass_rows
        m.span((0.12, w - 0.12), (y - 0.012, y + 0.012), (DOOR_THICK + 0.012, DOOR_THICK + 0.024), trim)
    m.span((0.1, w - 0.1), (0.15, 1.1), (DOOR_THICK, DOOR_THICK + 0.012), trim)
    m.span((0.17, w - 0.17), (0.22, 1.03), (DOOR_THICK + 0.012, DOOR_THICK + 0.024), body)
    m.ball((w - 0.1, 1.0, DOOR_THICK + 0.04), 0.035, knob, detail=8)


def window(m: Model, x: tuple, y: tuple, z: float, trim: str, sill: str | None = None, bars: int = 1,
           shutters: str | None = None, frame: float = 0.07) -> None:
    """A lit window on a wall whose face is at z (facing south): glass just behind the face, a
    frame proud of it, mullions, a sill and optional shutters."""
    m.span((x[0], x[1]), (y[0], y[1]), (z - 0.03, z + 0.005), WINDOW, GLOW)
    m.span((x[0] - frame, x[1] + frame), (y[1], y[1] + frame), (z, z + 0.04), trim)
    m.span((x[0] - frame, x[0]), (y[0], y[1]), (z, z + 0.04), trim)
    m.span((x[1], x[1] + frame), (y[0], y[1]), (z, z + 0.04), trim)
    mid = (x[0] + x[1]) / 2
    for i in range(bars):
        bx = x[0] + (x[1] - x[0]) * (i + 1) / (bars + 1)
        m.span((bx - 0.02, bx + 0.02), (y[0], y[1]), (z, z + 0.025), trim)
    my = (y[0] + y[1]) / 2
    m.span((x[0], x[1]), (my - 0.02, my + 0.02), (z, z + 0.025), trim)
    m.span((x[0] - frame - 0.04, x[1] + frame + 0.04), (y[0] - 0.06, y[0]), (z, z + 0.09), sill or trim)
    if shutters:
        sw = (x[1] - x[0]) * 0.42
        for sx in ((x[0] - frame - sw - 0.02, x[0] - frame - 0.02), (x[1] + frame + 0.02, x[1] + frame + sw + 0.02)):
            m.span(sx, (y[0], y[1] + 0.03), (z, z + 0.035), shutters)
            for k in range(4):
                ly = y[0] + 0.1 + k * (y[1] - y[0] - 0.15) / 4
                m.span((sx[0] + 0.03, sx[1] - 0.03), (ly, ly + 0.03), (z + 0.035, z + 0.045), "2c5f9e")
    del mid


def side_window(m: Model, z: tuple, y: tuple, x: float, trim: str, face: float, shutters: str | None = None) -> None:
    """A window on a side wall at x (face = +1 faces east, -1 west)."""
    piv = (x, 0.0, (z[0] + z[1]) / 2)

    def build() -> None:
        hw = (z[1] - z[0]) / 2
        window(m, (x - hw, x + hw), y, piv[2], trim, shutters=shutters)
    # Build facing south at the wall's spot, then turn to face the side.
    m.turned(90.0 * face, piv, build)


# ================================================================ Depot Store (the shop)
def depot_store() -> list:
    c = CONTRACT["depot-store"]
    m = Model("DepotStore", seed=11)
    hx, back, front = 3.1, -2.15, 2.05
    d0, d1 = c["door_x"] - c["half"], c["door_x"] + c["half"]   # 0.97 .. 2.03
    shop_back = 1.2          # the shopfront stands from here to the front
    g_top, u_top, p_top = 3.1, 4.7, 5.0
    # ---- the brick mass: the ground floor round the hall, the upper floor whole
    hall_back = c["wall"] - c["hall"]
    m.span((-hx, d0 - 0.06), (0.0, g_top), (back, shop_back), BRICK)
    m.span((d1 + 0.06, hx), (0.0, g_top), (back, shop_back), BRICK)
    m.span((d0 - 0.06, d1 + 0.06), (0.0, g_top), (back, hall_back - 0.04), BRICK)
    m.span((d0 - 0.06, d1 + 0.06), (2.3, g_top), (hall_back - 0.04, shop_back), BRICK)
    m.span((-hx, hx), (g_top, u_top), (back, front), BRICK)
    hall(m, c, top=2.28)
    # Soft brick variation: a few darker and lighter bricks on the front and the west side.
    for i in range(46):
        bx = m.rng.uniform(-hx + 0.1, hx - 0.1)
        by = m.rng.uniform(g_top + 0.12, u_top - 0.1)
        if any(abs(bx - wx) < 0.48 for wx in (-2.0, 0.0, 2.0)) and 3.25 < by < 4.6:
            continue
        m.span((bx - 0.11, bx + 0.11), (by - 0.035, by + 0.035), (front, front + 0.006), m.rng.choice([BRICK_DARK, BRICK_LIGHT]))
    # ---- the parapet: a low brick wall round the flat roof, a stepped middle, a limestone cap
    m.span((-hx + 0.2, hx - 0.2), (u_top, u_top + 0.02), (back + 0.2, front - 0.2), "6b6560")
    for (xs, zs) in (((-hx, hx), (front - 0.2, front)), ((-hx, hx), (back, back + 0.2)),
                     ((-hx, -hx + 0.2), (back + 0.2, front - 0.2)), ((hx - 0.2, hx), (back + 0.2, front - 0.2))):
        m.span(xs, (u_top, p_top), zs, BRICK)
        m.span((xs[0] - 0.04, xs[1] + 0.04), (p_top, p_top + 0.08), (zs[0] - 0.04, zs[1] + 0.04), LIMESTONE)
    m.span((-1.1, 1.1), (p_top, 5.78), (front - 0.2, front), BRICK)
    m.span((-1.16, 1.16), (5.78, 5.9), (front - 0.24, front + 0.04), LIMESTONE)
    m.span((-0.5, 0.5), (5.16, 5.62), (front, front + 0.04), LIMESTONE)
    m.words("1901", (0.0, 5.39, front + 0.04), 0.26, "8e7d62", 0.02, max_width=0.8)
    # A corbel band of brick dentils under the parapet, and a limestone string course over the shop.
    for i in range(24):
        x = -hx + 0.13 + i * (2 * hx - 0.26) / 23
        m.span((x - 0.06, x + 0.06), (4.5, 4.62), (front, front + 0.06), BRICK_DARK)
    m.span((-hx - 0.05, hx + 0.05), (4.62, 4.7), (front - 0.01, front + 0.08), LIMESTONE)
    # ---- upstairs: three tall arched windows, limestone sills, arches and keystones
    for wx in (-2.0, 0.0, 2.0):
        w, bottom, spring = 0.72, 3.38, 4.05
        m.arched_pane(wx, bottom, w, spring, front - 0.04, front + 0.002, WINDOW, GLOW)
        m.span((wx - 0.012, wx + 0.012), (bottom, spring + 0.33), (front, front + 0.02), WHITE)
        m.span((wx - w / 2, wx + w / 2), (3.72, 3.745), (front, front + 0.02), WHITE)
        m.arch(wx, spring, w / 2, w / 2 + 0.08, front, front + 0.04, LIMESTONE, sides=6)
        m.plate([(wx - 0.07, spring + w / 2 + 0.06), (wx + 0.07, spring + w / 2 + 0.06), (wx + 0.05, spring + w / 2 - 0.05),
                 (wx - 0.05, spring + w / 2 - 0.05)], front + 0.04, front + 0.07, LIMESTONE_DARK)
        m.span((wx - w / 2 - 0.08, wx + w / 2 + 0.08), (bottom - 0.08, bottom), (front, front + 0.08), LIMESTONE)
    # ---- the cast-iron shopfront
    m.span((-hx - 0.05, hx + 0.05), (g_top, g_top + 0.12), (front - 0.02, front + 0.12), LIMESTONE)
    m.span((-hx, hx), (2.52, g_top), (front - 0.07, front + 0.04), GREEN)
    m.span((-hx + 0.25, hx - 0.25), (2.6, 3.02), (front + 0.04, front + 0.05), GREEN_DARK)
    m.words("Depot Store", (0.0, 2.81, front + 0.05), 0.34, GOLD, 0.025, max_width=4.6)
    # the front wall between the shopfront's parts (its face at shop_back + a little)
    m.span((-hx, d0 - 0.21), (0.0, 2.52), (shop_back, front - 0.25), BRICK_DARK)
    m.span((d1 + 0.21, hx), (0.0, 2.52), (shop_back, front - 0.25), BRICK_DARK)
    for px in (-hx + 0.08, d0 - 0.12, d1 + 0.12, hx - 0.08):
        m.span((px - 0.09, px + 0.09), (0.0, 2.52), (front - 0.25, front + 0.07), GREEN)
        m.span((px - 0.12, px + 0.12), (2.4, 2.52), (front - 0.25, front + 0.1), GREEN_DARK)
        m.span((px - 0.12, px + 0.12), (0.0, 0.14), (front - 0.25, front + 0.1), GREEN_DARK)

    def display(x0: float, x1: float, items: bool) -> None:
        m.span((x0, x1), (0.0, 0.55), (front - 0.25, front - 0.02), GREEN)
        for k in range(2):
            px0 = x0 + 0.08 + k * (x1 - x0) / 2
            m.span((px0, px0 + (x1 - x0) / 2 - 0.16), (0.12, 0.45), (front - 0.02, front), GREEN_DARK)
        m.span((x0, x1), (0.55, 0.6), (front - 0.27, front + 0.02), LIMESTONE)
        m.span((x0, x1), (0.6, 2.42), (front - 0.24, front - 0.21), WINDOW, GLOW)
        m.span((x0, x1), (2.0, 2.04), (front - 0.21, front - 0.18), GREEN)
        for k in range(1, 3):
            mx = x0 + (x1 - x0) * k / 3
            m.span((mx - 0.012, mx + 0.012), (2.04, 2.42), (front - 0.21, front - 0.19), GREEN)
        if not items:
            return
        # Jars of sweets and a model train on the window's sill.
        sweets = [REDBUD, "ffd640", "7fc6e8", "f28c3c", "9be07a"]
        for k in range(5):
            jx = x0 + 0.25 + k * 0.17
            m.cylinder((jx, 0.6, front - 0.12), 0.06, 0.16, sweets[k], sides=8)
            m.cylinder((jx, 0.76, front - 0.12), 0.045, 0.03, "c0c8cc", sides=8)
        tx = x1 - 1.35
        m.span((tx - 0.02, tx + 1.2), (0.6, 0.62), (front - 0.16, front - 0.08), IRON)
        m.span((tx + 0.0, tx + 0.34), (0.62, 0.8), (front - 0.15, front - 0.09), RED)
        m.cylinder((tx + 0.06, 0.8, front - 0.12), 0.025, 0.08, IRON, sides=6)
        m.span((tx + 0.24, tx + 0.34), (0.8, 0.88), (front - 0.15, front - 0.09), IRON)
        for cx_, col in ((tx + 0.42, GREEN), (tx + 0.82, BUTTER)):
            m.span((cx_, cx_ + 0.34), (0.63, 0.78), (front - 0.15, front - 0.09), col)
            m.span((cx_ - 0.01, cx_ + 0.35), (0.78, 0.8), (front - 0.155, front - 0.085), WHITE)
        # "Balls, Snacks, Cards" painted on the glass.
        m.words("Balls, Snacks, Cards", ((x0 + x1) / 2, 1.78, front - 0.21), 0.15, GOLD, 0.006, max_width=x1 - x0 - 0.3)

    display(-hx + 0.17, d0 - 0.21, True)
    display(d1 + 0.21, hx - 0.17, False)
    # The recessed doorway: limestone floor, green side panels, a lit transom.
    m.span((d0 - 0.03, d1 + 0.03), (0.0, 0.03), (c["wall"], front + 0.05), LIMESTONE)
    for sx in ((d0 - 0.21, d0 - 0.03), (d1 + 0.03, d1 + 0.21)):
        m.span(sx, (0.0, 2.42), (c["wall"] - 0.04, front - 0.25), GREEN_DARK)
    m.span((d0 - 0.03, d1 + 0.03), (DOOR_TALL + 0.02, 2.42), (c["wall"] - 0.04, c["wall"] - 0.01), GREEN)
    m.span((d0 + 0.05, d1 - 0.05), (DOOR_TALL + 0.07, 2.36), (c["wall"] - 0.01, c["wall"] + 0.005), WINDOW, GLOW)
    m.span((d0 - 0.21, d1 + 0.21), (2.42, 2.52), (c["wall"] - 0.04, front - 0.05), GREEN_DARK)
    # A brass bell on a curled bracket over the door.
    bx = d1 - 0.12
    m.span((bx - 0.015, bx + 0.015), (2.2, 2.42), (c["wall"] + 0.1, c["wall"] + 0.13), IRON)
    m.cylinder((bx, 2.05, c["wall"] + 0.115), 0.08, 0.14, BRASS, top=0.03, sides=10)
    m.ball((bx, 2.04, c["wall"] + 0.115), 0.02, BRASS, detail=6)
    # A green-and-cream striped awning over the shopfront (above head height, out over the step).
    def awning() -> None:
        stripes = 14
        x0, x1 = -hx + 0.1, hx - 0.1
        for k in range(stripes):
            sx0 = x0 + (x1 - x0) * k / stripes
            sx1 = x0 + (x1 - x0) * (k + 1) / stripes
            col = GREEN if k % 2 == 0 else "f3ead2"
            m.span((sx0, sx1), (-0.02, 0.0), (0.0, 1.0), col)
            m.span((sx0, sx1), (-0.22, 0.0), (1.0, 1.02), col)
        for ax in (x0 + 0.05, x1 - 0.05):
            m.span((ax - 0.015, ax + 0.015), (-0.02, 0.0), (0.0, 1.0), IRON)
    m.tilted(18.0, (0.0, 2.48, front), lambda: m.moved((0.0, 2.48, front), awning))
    # Two gooseneck lamps over the sign band.
    for lx in (-1.6, 1.6):
        m.rod((lx, 3.18, front + 0.08), (lx, 3.32, front + 0.3), 0.018, IRON)
        m.rod((lx, 3.32, front + 0.3), (lx, 3.22, front + 0.45), 0.018, IRON)
        m.cylinder((lx, 3.1, front + 0.45), 0.12, 0.13, GREEN, top=0.03, sides=10)
        m.ball((lx, 3.1, front + 0.45), 0.05, WINDOW, detail=6, slot=GLOW)
    # The west wall's faded painted sign, "GOODS", and a downpipe at the east corner.
    m.span((-hx - 0.012, -hx), (3.2, 4.4), (-1.6, 1.4), "c9a07a")
    m.words("GOODS", (-hx - 0.012, 3.8, -0.1), 0.78, "efe2c4", 0.008, max_width=2.6, turn=-90.0)
    m.cylinder((hx + 0.05, 0.0, back + 0.15), 0.05, u_top, "4a4a48", sides=6)
    # On the flat roof: tar seams, a roof hatch, two vent pipes (the camera looks down on it).
    for k in range(5):
        z = back + 0.5 + k * 0.75
        m.span((-hx + 0.22, hx - 0.22), (u_top + 0.02, u_top + 0.028), (z - 0.02, z + 0.02), "57524d")
    m.span((-1.9, -1.2), (u_top, u_top + 0.22), (-1.2, -0.5), "8a8580")
    m.span((-1.95, -1.15), (u_top + 0.22, u_top + 0.26), (-1.25, -0.45), "6b6560")
    for (vx_, vz_) in ((0.6, -1.4), (-0.4, 0.9)):
        m.cylinder((vx_, u_top, vz_), 0.07, 0.4, "9a9590", sides=6)
        m.cylinder((vx_, u_top + 0.4, vz_), 0.12, 0.08, "6b6560", top=0.02, sides=6)
    # A chimney stack on the roof at the back.
    m.span((1.9, 2.5), (u_top, 5.55), (back + 0.2, back + 0.75), BRICK)
    m.span((1.85, 2.55), (5.55, 5.63), (back + 0.15, back + 0.8), LIMESTONE)
    body = m.finish()

    def leaf(d: Model, w: float) -> None:
        d.span((0.0, w), (0.0, DOOR_TALL), (0.0, DOOR_THICK), GREEN)
        d.span((0.09, w - 0.09), (0.85, DOOR_TALL - 0.1), (DOOR_THICK, DOOR_THICK + 0.01), WINDOW, GLOW)
        d.span((0.09, w - 0.09), (0.1, 0.75), (DOOR_THICK, DOOR_THICK + 0.012), GREEN_DARK)
        d.words("OPEN", (w / 2, 1.55, DOOR_THICK + 0.01), 0.14, RED, 0.008, max_width=w - 0.3)
        d.span((w - 0.16, w - 0.1), (0.85, 1.15), (DOOR_THICK + 0.01, DOOR_THICK + 0.04), BRASS)
    return [body, door_model(c, leaf)]


# ================================================================ the Greenhouse (the gym)
def greenhouse() -> list:
    c = CONTRACT["greenhouse"]
    m = Model("Greenhouse", seed=12)
    hx, back, front = 3.92, -3.82, 1.2         # the long glass hall
    base, eave, ridge = 0.8, 2.95, 4.15
    vx = 1.2                                     # the domed porch: x -vx..vx, from front to the door wall
    dz0, dz1 = c["door_x"] - c["half"], c["door_x"] + c["half"]
    wall = c["wall"]
    # ---- the brick base with a limestone cap, a planting bed inside
    m.span((-hx, hx), (0.0, base), (back, front), BRICK)
    m.span((-hx - 0.04, hx + 0.04), (base, base + 0.06), (back - 0.04, front + 0.04), LIMESTONE)
    m.span((-hx + 0.15, hx - 0.15), (base + 0.06, base + 0.07), (back + 0.15, front - 0.15), "5e4430")
    for i in range(18):
        bx, bz = -hx + 0.25 + (i % 9) * 0.92, back + 0.1 + (i // 9) * (front - back - 0.2)
        m.span((bx - 0.12, bx + 0.12), (0.25 + 0.2 * (i % 2), 0.32 + 0.2 * (i % 2)), (bz - 0.004, bz + 0.004), BRICK_DARK)
    # ---- glass walls and the white iron frame
    gb = base + 0.06
    m.span((-hx + 0.05, hx - 0.05), (gb, eave), (front - 0.07, front - 0.05), GLASS_GREEN, GLASS)
    m.span((-hx + 0.05, hx - 0.05), (gb, eave), (back + 0.05, back + 0.07), GLASS_GREEN, GLASS)
    m.span((-hx + 0.05, -hx + 0.07), (gb, eave), (back + 0.07, front - 0.07), GLASS_GREEN, GLASS)
    m.span((hx - 0.07, hx - 0.05), (gb, eave), (back + 0.07, front - 0.07), GLASS_GREEN, GLASS)
    posts_x = [-hx + 0.04 + i * (2 * hx - 0.08) / 8 for i in range(9)]
    for px in posts_x:
        for pz in (front - 0.06, back + 0.06):
            m.span((px - 0.04, px + 0.04), (gb, eave), (pz - 0.04, pz + 0.04), WHITE)
    for k in range(1, 6):
        pz = back + (front - back) * k / 6
        for px in (-hx + 0.06, hx - 0.06):
            m.span((px - 0.04, px + 0.04), (gb, eave), (pz - 0.04, pz + 0.04), WHITE)
    for ry in (1.9, eave - 0.04):
        m.span((-hx, hx), (ry, ry + 0.06), (front - 0.1, front - 0.02), WHITE)
        m.span((-hx, hx), (ry, ry + 0.06), (back + 0.02, back + 0.1), WHITE)
        m.span((-hx + 0.02, -hx + 0.1), (ry, ry + 0.06), (back, front), WHITE)
        m.span((hx - 0.1, hx - 0.02), (ry, ry + 0.06), (back, front), WHITE)
    # ---- the long pitched glass roof, its rafters, gable glass, the lantern and its verdigris ridge
    mid = (back + front) / 2
    m.roof((-hx, hx), (back - 0.08, front + 0.08), eave, ridge, 0.02, GLASS_GREEN, along="x", slot=GLASS)
    for px in posts_x:
        for e in (back - 0.08, front + 0.08):
            m.rod((px, eave + 0.03, e), (px, ridge + 0.03, mid), 0.03, WHITE, sides=4)
    for gx in (-hx + 0.06, hx - 0.06):
        m.side_plate([(back + 0.07, eave), (front - 0.07, eave), (mid, ridge - 0.04)], gx - 0.01, gx + 0.01, GLASS_GREEN, GLASS)
        m.rod((gx, eave, back + 0.07), (gx, ridge, mid), 0.035, WHITE, sides=4)
        m.rod((gx, eave, front - 0.07), (gx, ridge, mid), 0.035, WHITE, sides=4)
        m.rod((gx, eave, mid), (gx, ridge, mid), 0.03, WHITE, sides=4)
    lx = hx - 0.9
    m.span((-lx, lx), (ridge - 0.05, ridge + 0.45), (mid - 0.42, mid - 0.4), GLASS_GREEN, GLASS)
    m.span((-lx, lx), (ridge - 0.05, ridge + 0.45), (mid + 0.4, mid + 0.42), GLASS_GREEN, GLASS)
    for k in range(7):
        px = -lx + k * 2 * lx / 6
        for pz in (mid - 0.41, mid + 0.41):
            m.span((px - 0.03, px + 0.03), (ridge - 0.05, ridge + 0.45), (pz - 0.03, pz + 0.03), WHITE)
    for e in (-lx, lx):
        m.span((e - 0.02, e + 0.02), (ridge, ridge + 0.45), (mid - 0.41, mid + 0.41), WHITE)
    m.roof((-lx - 0.08, lx + 0.08), (mid - 0.52, mid + 0.52), ridge + 0.45, ridge + 0.72, 0.04, VERDIGRIS, along="x")
    m.span((-lx - 0.1, lx + 0.1), (ridge + 0.72, ridge + 0.8), (mid - 0.04, mid + 0.04), VERDIGRIS_DARK)
    for fx in (-lx - 0.05, lx + 0.05):
        m.cylinder((fx, ridge + 0.78, mid), 0.035, 0.22, VERDIGRIS_DARK, top=0.01, sides=6)
    # ---- the domed porch: a brick base, frosted side panes (they hide the hall), a glass dome
    m.span((-vx, dz0 - 0.1), (0.0, base), (front, wall - 0.04), BRICK)
    m.span((dz1 + 0.1, vx), (0.0, base), (front, wall - 0.04), BRICK)
    m.span((dz0 - 0.1, dz1 + 0.1), (0.0, base), (front, c["wall"] - c["hall"] - 0.04), BRICK)
    span_round_hall(m, c, (-vx - 0.04, vx + 0.04), (base, base + 0.06), (front, wall), LIMESTONE)
    frost = "c6e3d0"
    for sx in ((-vx, -vx + 0.05), (vx - 0.05, vx)):
        m.span(sx, (base + 0.06, eave), (front, wall - 0.05), frost)
    m.span((-vx, dz0 - 0.1), (base + 0.06, eave), (wall - 0.08, wall - 0.04), frost)
    m.span((dz1 + 0.1, vx), (base + 0.06, eave), (wall - 0.08, wall - 0.04), frost)
    m.span((dz0 - 0.1, dz1 + 0.1), (DOOR_TALL + 0.05, eave), (wall - 0.08, wall - 0.04), frost)
    for px in (-vx, -vx / 2 - 0.2, dz0 - 0.07, dz1 + 0.07, vx / 2 + 0.2, vx):
        m.span((px - 0.045, px + 0.045), (0.0 if abs(px) < 0.8 else base, eave), (wall - 0.1, wall), WHITE)
    for pz in (front + 0.5, front + 1.3):
        for px in (-vx, vx):
            m.span((px - 0.045, px + 0.045), (base, eave), (pz - 0.045, pz + 0.045), WHITE)
    m.span((-vx - 0.05, vx + 0.05), (eave - 0.05, eave + 0.05), (front, wall + 0.02), WHITE)
    # The door's step and the porch floor.
    m.span((dz0 - 0.15, dz1 + 0.15), (0.0, 0.04), (wall, c["footprint"][2] / 2 - 0.02), "b7ab95")
    hall(m, c, top=DOOR_TALL + 0.04)
    m.span((dz0 - 0.08, dz1 + 0.08), (DOOR_TALL + 0.06, 2.16), (wall - 0.04, wall + 0.004), WINDOW, GLOW)
    for (lx_, lz_) in ((-2.4, -1.2), (0.0, -1.6), (2.4, -1.2), (-1.2, 0.3), (1.2, 0.3)):
        roof_y = ridge - (ridge - eave) * abs(lz_ - (back + front) / 2) / ((front - back) / 2)
        m.rod((lx_, roof_y, lz_), (lx_, 2.55, lz_), 0.008, IRON, sides=3)
        m.cylinder((lx_, 2.5, lz_), 0.1, 0.06, BRASS, top=0.04, sides=8)
        m.ball((lx_, 2.42, lz_), 0.08, WINDOW, detail=6, slot=GLOW)
    # The arch over the door with its two signs.
    m.span((-0.95, 0.95), (2.18, 2.5), (wall, wall + 0.05), GREEN)
    m.words("Garden Gym", (0.0, 2.34, wall + 0.05), 0.2, GOLD, 0.02, max_width=1.7)
    m.span((-0.6, 0.6), (2.53, 2.72), (wall, wall + 0.04), WHITE)
    m.words("Leader: Hazel", (0.0, 2.625, wall + 0.04), 0.11, GREEN, 0.012, max_width=1.1)
    dome_z = (front + wall) / 2 - 0.05
    m.cylinder((0.0, eave + 0.05, dome_z), vx - 0.05, 0.22, WHITE, sides=16)
    m.dome((0.0, eave + 0.27, dome_z), vx - 0.08, GLASS_GREEN, rings=4, sides=16, slot=GLASS)
    for k in range(8):
        a = 2 * math.pi * k / 8
        prev = None
        for r in range(5):
            b = (math.pi / 2) * r / 4
            p = (math.cos(a) * math.cos(b) * (vx - 0.06), eave + 0.27 + math.sin(b) * (vx - 0.06),
                 dome_z + math.sin(a) * math.cos(b) * (vx - 0.06))
            if prev is not None:
                m.rod(prev, p, 0.022, WHITE, sides=4)
            prev = p
    top = eave + 0.27 + vx - 0.08
    m.cylinder((0.0, top - 0.02, dome_z), 0.12, 0.12, VERDIGRIS, sides=8)
    m.cylinder((0.0, top + 0.1, dome_z), 0.02, 0.55, IRON, sides=5)
    # The leaf-shaped weathervane.
    m.plate([(-0.25, top + 0.48), (-0.1, top + 0.56), (0.12, top + 0.58), (0.3, top + 0.52), (0.12, top + 0.44), (-0.1, top + 0.44)],
            dome_z - 0.01, dome_z + 0.01, VERDIGRIS_DARK)
    m.rod((-0.25, top + 0.51, dome_z), (0.36, top + 0.51, dome_z), 0.01, IRON, sides=4)
    for k, (dx, dz) in enumerate(((0.22, 0.0), (-0.22, 0.0), (0.0, 0.22), (0.0, -0.22))):
        m.rod((0.0, top + 0.3, dome_z), (dx, top + 0.3, dome_z + dz), 0.008, IRON, sides=4)
    # ---- plants inside, pressed to the glass: a palm, big-leaf clumps, a banana, ferns
    soil = base + 0.07
    m.cylinder((-2.6, soil, -1.6), 0.09, 1.7, "8a7356", top=0.06, sides=6)
    m.leaf_fan((-2.6, soil + 1.7, -1.6), 9, 1.0, 0.28, LEAF, droop=0.9, seed=3, rise=0.6)
    m.cylinder((2.5, soil, -2.4), 0.07, 1.2, "8a7356", top=0.05, sides=6)
    m.leaf_fan((2.5, soil + 1.2, -2.4), 7, 0.9, 0.34, LEAF_LIGHT, droop=0.6, seed=4)
    for (px, pz, r, col) in ((-3.3, 0.55, 0.55, LEAF_DARK), (-1.0, -3.1, 0.6, LEAF), (0.8, 0.6, 0.45, LEAF_LIGHT),
                             (3.2, 0.4, 0.55, LEAF), (1.2, -3.2, 0.5, LEAF_DARK), (-1.8, 0.7, 0.4, LEAF_LIGHT),
                             (3.3, -1.0, 0.45, LEAF_DARK), (0.0, -1.2, 0.5, LEAF)):
        m.ball((px, soil + r * 0.7, pz), r, col, squash=(1.0, 0.85, 1.0), detail=8, lumpy=0.12, smooth=False)
    for (px, pz) in ((-0.2, 0.5), (1.9, -0.6), (-3.2, -2.9)):
        m.leaf_fan((px, soil + 0.1, pz), 6, 0.6, 0.22, LEAF_LIGHT, droop=0.8, seed=int(px * 10))
    for (px, pz, col) in ((-1.6, 0.85, REDBUD), (0.5, 0.85, "ffd640"), (2.6, 0.75, "f28c3c"), (-2.9, 0.8, BLOSSOM)):
        for k in range(3):
            m.ball((px + 0.12 * k - 0.12, soil + 0.75 + 0.1 * (k % 2), pz), 0.06, col, detail=6, smooth=False)
    # Vines climbing the front posts and along the eave.
    for px in posts_x[::2]:
        for k in range(6):
            y = gb + 0.15 + k * (eave - gb - 0.2) / 5
            m.ball((px + 0.06 * math.sin(k * 2.1), y, front + 0.0), 0.075, LEAF if k % 2 else LEAF_DARK, detail=5,
                   squash=(1.2, 0.8, 0.6), smooth=False)
    for k in range(14):
        x = -hx + 0.3 + k * (2 * hx - 0.6) / 13
        m.ball((x, eave + 0.02, front - 0.01), 0.08, LEAF_LIGHT if k % 3 else LEAF, detail=5, squash=(1.4, 0.7, 0.7), smooth=False)
    # Ivy growing out through one cracked pane (the east front pane).
    cx, cy = 2.85, 1.45
    for (a, b) in (((-0.18, 0.22), (0.0, 0.0)), ((0.0, 0.0), (0.2, 0.15)), ((0.0, 0.0), (0.05, -0.25))):
        m.rod((cx + a[0], cy + a[1], front - 0.04), (cx + b[0], cy + b[1], front - 0.04), 0.006, "f6fbf8", sides=4)
    for k in range(7):
        m.ball((cx + 0.08 * math.cos(k), cy - 0.05 * k + 0.1, front + 0.03 + 0.03 * k), 0.06, LEAF_DARK, detail=5,
               squash=(1.2, 0.5, 1.0), smooth=False)
    # Terracotta pots stacked by the door, seedlings, a watering can.
    for (px, pz, n) in ((1.75, 3.3, 3), (2.2, 3.55, 2), (-1.85, 3.4, 2)):
        for k in range(n):
            m.cylinder((px, k * 0.17, pz), 0.17 - 0.012 * k, 0.16, TERRACOTTA, top=0.2 - 0.012 * k, sides=10)
        m.cylinder((px, n * 0.17 - 0.03, pz), 0.17, 0.02, EARTH_DARK, sides=10)
        for s in range(4):
            m.ball((px + 0.07 * math.cos(s * 1.6), n * 0.17 + 0.03, pz + 0.07 * math.sin(s * 1.6)), 0.04, LEAF_LIGHT,
                   detail=5, squash=(1.0, 0.5, 1.0), smooth=False)
    m.cylinder((-2.35, 0.0, 3.25), 0.13, 0.26, VERDIGRIS, sides=10)
    m.rod((-2.25, 0.18, 3.25), (-2.0, 0.3, 3.25), 0.02, VERDIGRIS, sides=5)
    m.rod((-2.45, 0.27, 3.25), (-2.25, 0.27, 3.25), 0.015, VERDIGRIS_DARK, sides=4)
    body = m.finish()

    def leaf(d: Model, w: float) -> None:
        d.span((0.0, w), (0.0, DOOR_TALL), (0.0, DOOR_THICK), WHITE)
        d.span((0.08, w / 2 - 0.03), (0.35, DOOR_TALL - 0.1), (DOOR_THICK, DOOR_THICK + 0.01), "a9cdb8")
        d.span((w / 2 + 0.03, w - 0.08), (0.35, DOOR_TALL - 0.1), (DOOR_THICK, DOOR_THICK + 0.01), "a9cdb8")
        d.span((0.08, w - 0.08), (0.08, 0.3), (DOOR_THICK, DOOR_THICK + 0.012), GREEN)
        for hxx in (w / 2 - 0.1, w / 2 + 0.1):
            d.span((hxx - 0.015, hxx + 0.015), (0.9, 1.2), (DOOR_THICK + 0.01, DOOR_THICK + 0.04), BRASS)
        d.plate([(w / 2 - 0.12, 1.55), (w / 2, 1.75), (w / 2 + 0.12, 1.55), (w / 2, 1.4)], DOOR_THICK + 0.01,
                DOOR_THICK + 0.02, LEAF_LIGHT)
    return [body, door_model(c, leaf)]


# ================================================================ the Porch House (the inn: home)
def porch_house() -> list:
    c = CONTRACT["porch-house"]
    m = Model("PorchHouse", seed=13)
    hx, back, front = 2.6, -2.15, c["wall"]          # the house's walls; the porch runs to 2.2
    porch_front, porch_top = 2.2, 0.12
    wall_top, ridge = 3.8, 5.5
    d0, d1 = c["door_x"] - c["half"], c["door_x"] + c["half"]
    hall_back = c["wall"] - c["hall"]
    # ---- a brick foundation, the siding walls round the hall
    span_round_hall(m, c, (-hx - 0.03, hx + 0.03), (0.0, 0.32), (back - 0.03, front - 0.05), BRICK)
    m.span((-hx, d0 - 0.05), (0.32, wall_top), (back, front), BUTTER)
    m.span((d1 + 0.05, hx), (0.32, wall_top), (back, front), BUTTER)
    m.span((d0 - 0.05, d1 + 0.05), (0.32, wall_top), (back, hall_back - 0.03), BUTTER)
    m.span((d0 - 0.05, d1 + 0.05), (2.25, wall_top), (hall_back - 0.03, front), BUTTER)
    hall(m, c, top=2.2)
    # Lap siding: thin boards along the front and the two sides.
    for k in range(12):
        y = 0.45 + k * 0.28
        for xs in ((-hx, d0 - 0.06), (d1 + 0.06, hx)) if y < 2.25 else ((-hx, hx),):
            m.span(xs, (y, y + 0.03), (front, front + 0.014), BUTTER_DARK)
        m.span((-hx - 0.014, -hx), (y, y + 0.03), (back, front), BUTTER_DARK)
        m.span((hx, hx + 0.014), (y, y + 0.03), (back, front), BUTTER_DARK)
    for (xs, zs) in (((-hx - 0.04, -hx + 0.08), (front - 0.08, front + 0.03)), ((hx - 0.08, hx + 0.04), (front - 0.08, front + 0.03)),
                     ((-hx - 0.04, -hx + 0.08), (back - 0.03, back + 0.08)), ((hx - 0.08, hx + 0.04), (back - 0.03, back + 0.08))):
        m.span(xs, (0.3, wall_top), zs, WHITE)
    # ---- windows: ground floor, upstairs, the sides, the round attic window
    window(m, (-1.75, -0.75), (0.95, 2.05), front + 0.014, WHITE, shutters=GREEN, bars=1)
    window(m, (-1.55, -0.85), (2.75, 3.45), front + 0.014, WHITE, shutters=GREEN)
    window(m, (0.55, 1.25), (2.75, 3.45), front + 0.014, WHITE, shutters=GREEN)
    window(m, (1.75, 2.25), (1.2, 2.0), front + 0.014, WHITE)
    side_window(m, (-1.2, -0.3), (1.0, 2.0), hx + 0.014, WHITE, 1.0)
    side_window(m, (-1.2, -0.3), (2.7, 3.4), hx + 0.014, WHITE, 1.0)
    side_window(m, (0.0, 0.8), (1.0, 2.0), -hx - 0.014, WHITE, -1.0)
    # ---- the steep front gable: fish-scale shingles, a round attic window, white bargeboards
    gz = front
    m.plate([(-hx - 0.02, wall_top), (hx + 0.02, wall_top), (0.0, ridge - 0.05)], gz - 0.05, gz, BUTTER)
    m.plate([(-hx - 0.02, wall_top), (hx + 0.02, wall_top), (0.0, ridge - 0.05)], back - 0.0, back + 0.05, BUTTER)
    m.span((-hx - 0.04, hx + 0.04), (wall_top - 0.08, wall_top + 0.04), (gz, gz + 0.06), WHITE)
    scale_cols = ["f6dc8a", "e9c56a", "f2d07a"]
    rows = 7
    for r in range(rows):
        y0 = wall_top + 0.06 + r * 0.21
        half_w = hx * (1.0 - (y0 + 0.19 - wall_top) / (ridge - wall_top)) - 0.05
        n = int(half_w * 2 / 0.24)
        if n < 1:
            continue
        for k in range(n):
            sx = -half_w + 0.12 + k * (2 * half_w - 0.24) / max(n - 1, 1) + (0.06 if r % 2 else 0.0)
            if abs(sx) > half_w - 0.08:
                continue
            if r in (2, 3, 4) and abs(sx) < 0.45:
                continue
            outline = [(sx - 0.11, y0 + 0.2)] + [(sx - 0.11 * math.cos(math.pi * t / 4), y0 + 0.2 - 0.11 - 0.09 * math.sin(math.pi * t / 4))
                                                 for t in range(0, 5, 2)] + [(sx + 0.11, y0 + 0.2)]
            m.plate(outline, gz, gz + 0.02 + 0.004 * (k % 2), scale_cols[(r + k) % 3])
    m.disc((0.0, 4.32, gz), 0.36, 0.04, WHITE, sides=16)
    m.disc((0.0, 4.32, gz + 0.03), 0.28, 0.02, WINDOW, sides=16, slot=GLOW)
    m.span((-0.012, 0.012), (4.05, 4.6), (gz + 0.04, gz + 0.06), WHITE)
    m.span((-0.28, 0.28), (4.308, 4.332), (gz + 0.04, gz + 0.06), WHITE)
    # The roof: slate, its ridge running north-south, the gable at the front.
    over = 0.25
    m.roof((-hx - over, hx + over), (back - 0.2, front + 0.25), wall_top - over * (ridge - wall_top) / hx, ridge + 0.02, 0.1,
           SLATE, along="z")
    for k in range(6):
        f = (k + 1) / 7
        for side in (-1, 1):
            x0, y0 = side * (hx + over), wall_top - over * (ridge - wall_top) / hx
            px, py = x0 + (0.0 - x0) * f, y0 + (ridge + 0.02 - y0) * f
            m.rod((px, py + 0.105, back - 0.2), (px, py + 0.105, front + 0.25), 0.012, SLATE_DARK, sides=3)
    m.span((-0.06, 0.06), (ridge + 0.05, ridge + 0.13), (back - 0.22, front + 0.27), SLATE_DARK)
    for side in (-1, 1):
        m.rod((side * (hx + over), wall_top - over * (ridge - wall_top) / hx - 0.02, front + 0.28), (0.0, ridge, front + 0.28), 0.05,
              WHITE, sides=4)
    m.ball((0.0, ridge + 0.05, front + 0.3), 0.08, WHITE, detail=6)
    # ---- the brick chimney on the west
    m.span((-2.95, -2.6), (0.0, 6.05), (-1.0, -0.35), BRICK)
    m.span((-2.99, -2.56), (6.05, 6.15), (-1.04, -0.31), BRICK_DARK)
    for k in range(5):
        m.span((-2.955, -2.95), (0.6 + k * 1.1, 0.67 + k * 1.1), (-0.9, -0.45), BRICK_DARK)
    # ---- the deep porch on turned posts, its rail, roof, swing, rocking chairs, ferns and mat
    m.span((-hx - 0.1, hx + 0.1), (0.0, porch_top), (front, porch_front), "c9b49a")
    for k in range(10):
        z = front + 0.06 + k * (porch_front - front - 0.12) / 9
        m.span((-hx - 0.08, hx + 0.08), (porch_top, porch_top + 0.004), (z - 0.004, z + 0.004), "a8957c")
    m.span((d0 - 0.1, d1 + 0.1), (0.0, 0.06), (porch_front, porch_front + 0.2), LIMESTONE)
    posts = (-hx, -0.85, 1.75, hx)
    beam_y = 2.42
    for px in posts:
        m.cylinder((px, porch_top, porch_front - 0.12), 0.09, 0.3, WHITE, sides=8, smooth=False)
        m.cylinder((px, porch_top + 0.3, porch_front - 0.12), 0.055, 0.6, WHITE, sides=8)
        m.ball((px, porch_top + 0.95, porch_front - 0.12), 0.085, WHITE, detail=8)
        m.cylinder((px, porch_top + 1.0, porch_front - 0.12), 0.05, beam_y - porch_top - 1.2, WHITE, sides=8)
        m.cylinder((px, beam_y - 0.2, porch_front - 0.12), 0.08, 0.2, WHITE, sides=8, smooth=False)
    m.span((-hx - 0.1, hx + 0.1), (beam_y, beam_y + 0.22), (porch_front - 0.22, porch_front - 0.02), WHITE)
    m.quad_slab([(-hx - 0.2, beam_y + 0.22, porch_front + 0.18), (hx + 0.2, beam_y + 0.22, porch_front + 0.18),
                 (hx + 0.2, 2.86, front + 0.01), (-hx - 0.2, 2.86, front + 0.01)], 0.07, SLATE)
    m.quad_slab([(-hx - 0.1, beam_y + 0.2, porch_front - 0.02), (hx + 0.1, beam_y + 0.2, porch_front - 0.02),
                 (hx + 0.1, 2.83, front + 0.012), (-hx - 0.1, 2.83, front + 0.012)], 0.01, "e8e0cf")
    # The porch sign on the beam, over the steps.
    m.span((c["door_x"] - 0.62, c["door_x"] + 0.62), (beam_y + 0.0, beam_y + 0.2), (porch_front - 0.02, porch_front + 0.01), GREEN)
    m.words("Porch House", (c["door_x"], beam_y + 0.1, porch_front + 0.01), 0.12, BUTTER, 0.012, max_width=1.1)
    m.span((c["door_x"] - 0.48, c["door_x"] + 0.48), (beam_y - 0.24, beam_y - 0.06), (porch_front - 0.1, porch_front - 0.08), WHITE)
    m.words("Home sweet home", (c["door_x"], beam_y - 0.15, porch_front - 0.08), 0.08, GREEN, 0.008, max_width=0.86)
    for hx_ in (c["door_x"] - 0.42, c["door_x"] + 0.42):
        m.rod((hx_, beam_y - 0.06, porch_front - 0.09), (hx_, beam_y, porch_front - 0.09), 0.006, IRON, sides=3)
    # The rail with its balusters, left of the steps and right of them.
    for (x0, x1) in ((-hx + 0.08, -0.93), (-0.77, d0 - 0.25), (d1 + 0.45, 1.67), (1.83, hx - 0.08)):
        if x1 - x0 < 0.1:
            continue
        m.span((x0, x1), (porch_top + 0.78, porch_top + 0.84), (porch_front - 0.16, porch_front - 0.08), WHITE)
        m.span((x0, x1), (porch_top + 0.08, porch_top + 0.12), (porch_front - 0.15, porch_front - 0.09), WHITE)
        n = max(int((x1 - x0) / 0.14), 1)
        for k in range(n):
            bx = x0 + (k + 0.5) * (x1 - x0) / n
            m.span((bx - 0.018, bx + 0.018), (porch_top + 0.12, porch_top + 0.78), (porch_front - 0.14, porch_front - 0.1), WHITE)
    # The porch swing, on chains from the porch ceiling.
    sx, sz = -1.75, front + 0.42
    m.span((sx - 0.6, sx + 0.6), (0.46, 0.5), (sz - 0.2, sz + 0.2), WOOD)
    for k in range(5):
        m.span((sx - 0.6, sx + 0.6), (0.56 + k * 0.09, 0.61 + k * 0.09), (sz - 0.22, sz - 0.19), WOOD)
    for ax in (sx - 0.6, sx + 0.6):
        m.span((ax - 0.025, ax + 0.025), (0.46, 0.72), (sz - 0.2, sz + 0.2), WOOD_DARK)
        m.rod((ax, 0.72, sz + 0.18), (ax, 2.8, sz), 0.008, IRON, sides=3)
        m.rod((ax, 1.0, sz - 0.2), (ax, 2.8, sz), 0.008, IRON, sides=3)
    m.span((sx - 0.5, sx - 0.05), (0.5, 0.52), (sz - 0.18, sz + 0.12), "a58bc4")
    # Two rocking chairs, a quilt over one.
    for (rx, quilt) in ((2.2, True), (-0.55, False)):
        rz = front + 0.55
        m.span((rx - 0.24, rx + 0.24), (0.44, 0.48), (rz - 0.22, rz + 0.2), WOOD)
        for k in range(4):
            m.span((rx - 0.24 + k * 0.15, rx - 0.2 + k * 0.15), (0.48, 1.05), (rz - 0.24, rz - 0.2), WOOD)
        m.span((rx - 0.26, rx + 0.26), (1.02, 1.08), (rz - 0.25, rz - 0.19), WOOD_DARK)
        for lx in (rx - 0.22, rx + 0.22):
            m.span((lx - 0.02, lx + 0.02), (porch_top + 0.08, 0.44), (rz - 0.18, rz - 0.14), WOOD_DARK)
            m.span((lx - 0.02, lx + 0.02), (porch_top + 0.08, 0.68), (rz + 0.14, rz + 0.18), WOOD_DARK)
            m.span((lx - 0.025, lx + 0.025), (0.66, 0.7), (rz - 0.2, rz + 0.22), WOOD_DARK)
            m.turned(90.0, (lx, 0.0, rz), lambda lx=lx: m.arch(lx, porch_top + 0.5, 0.44, 0.48, rz - 0.02, rz + 0.02, WOOD_DARK,
                                                              sides=5, start=math.pi * 1.25, end=math.pi * 1.75))
        if quilt:
            for k in range(4):
                m.span((rx - 0.25 + k * 0.125, rx - 0.125 + k * 0.125), (0.49, 0.5), (rz - 0.2, rz + 0.22), [RED, BUTTER, "7fb6e0", WHITE][k])
            m.span((rx - 0.25, rx + 0.25), (0.2, 0.5), (rz + 0.22, rz + 0.235), RED)
            m.span((rx - 0.25, rx + 0.25), (0.5, 0.95), (rz - 0.19, rz - 0.18), "7fb6e0")
    # The "Welcome" mat at the door, and a hanging fern either side of the steps.
    mx = c["door_x"]
    m.span((mx - 0.38, mx + 0.38), (porch_top, porch_top + 0.012), (front + 0.15, front + 0.6), "8a5a36")
    m.tilted(-90.0, (mx, porch_top + 0.012, front + 0.375),
             lambda: m.words("Welcome", (mx, porch_top + 0.012, front + 0.375), 0.11, "f3ead2", 0.006, max_width=0.62))
    for fx in (d0 - 0.2, d1 + 0.2):
        fz = porch_front - 0.5
        for k in range(3):
            a = 2 * math.pi * k / 3
            m.rod((fx + 0.1 * math.cos(a), 1.95, fz + 0.1 * math.sin(a)), (fx, 2.42, fz), 0.005, IRON, sides=3)
        m.cylinder((fx, 1.82, fz), 0.11, 0.14, TERRACOTTA, top=0.13, sides=8)
        m.leaf_fan((fx, 1.95, fz), 6, 0.36, 0.12, LEAF, droop=1.6, seed=int(fx * 100), rise=0.3)
    body = m.finish()

    def leaf(d: Model, w: float) -> None:
        panel_door(d, w, GREEN, GREEN_DARK, BRASS)
    return [body, door_model(c, leaf)]


# ================================================================ Mountain Clinic (medical)
def mountain_clinic() -> list:
    c = CONTRACT["mountain-clinic"]
    m = Model("MountainClinic", seed=14)
    hx, back, front = 2.6, -2.9, 2.0
    eave, ridge = 3.0, 4.5
    bx = 1.1                                    # the entrance bay: x -bx..bx out to the door wall
    wall = c["wall"]
    d0, d1 = c["door_x"] - c["half"], c["door_x"] + c["half"]
    hall_back = wall - c["hall"]
    clap = "f2eee4"
    # ---- a limestone plinth and the clapboard walls
    span_round_hall(m, c, (-hx - 0.04, hx + 0.04), (0.0, 0.25), (back - 0.04, front + 0.04), LIMESTONE)
    m.span((-hx, hx), (0.25, eave), (back, front), WHITE)
    for k in range(11):
        y = 0.4 + k * 0.24
        m.span((-hx, -bx), (y, y + 0.03), (front, front + 0.014), clap)
        m.span((bx, hx), (y, y + 0.03), (front, front + 0.014), clap)
        m.span((-hx - 0.014, -hx), (y, y + 0.03), (back, front), clap)
        m.span((hx, hx + 0.014), (y, y + 0.03), (back, front), clap)
    # ---- the entrance bay, round the hall, with its flat roof and the round heart sign on top
    span_round_hall(m, c, (-bx - 0.04, bx + 0.04), (0.0, 0.18), (front, wall - 0.02), LIMESTONE)
    m.span((-bx, d0 - 0.05), (0.18, eave), (front, wall), WHITE)
    m.span((d1 + 0.05, bx), (0.18, eave), (front, wall), WHITE)
    m.span((d0 - 0.05, d1 + 0.05), (DOOR_TALL + 0.1, eave), (hall_back - 0.03, wall), WHITE)
    m.span((d0 - 0.05, d1 + 0.05), (0.18, eave), (front - 0.3, hall_back - 0.03), WHITE)
    hall(m, c, top=DOOR_TALL + 0.08)
    m.span((-bx - 0.06, bx + 0.06), (eave, eave + 0.16), (front - 0.05, wall + 0.06), VERDIGRIS_DARK)
    m.span((-bx, bx), (2.5, 2.98), (wall, wall + 0.03), BLUE)
    m.words("Clinic", (0.0, 2.74, wall + 0.03), 0.3, WHITE, 0.02, max_width=1.6)
    # The round sign: a white heart with a green leaf on a blue disc.
    sy, sz = eave + 0.75, wall - 0.12
    m.span((-0.06, 0.06), (eave + 0.16, sy - 0.4), (sz - 0.06, sz), IRON)
    m.disc((0.0, sy, sz), 0.6, 0.06, WHITE, sides=20)
    m.disc((0.0, sy, sz + 0.04), 0.52, 0.04, BLUE, sides=20)
    m.heart((0.0, sy - 0.02), 0.5, sz + 0.08, sz + 0.1, WHITE)
    m.plate([(0.05, sy + 0.18), (0.18, sy + 0.38), (0.3, sy + 0.42), (0.26, sy + 0.28), (0.14, sy + 0.18)], sz + 0.1, sz + 0.12, LEAF_LIGHT)
    # ---- the standing-seam verdigris roof (ridge east-west), its seams, the gable ends
    for gx in (-hx, hx):
        m.side_plate([(back, eave), (front, eave), ((back + front) / 2, ridge - 0.02)], gx - 0.0 if gx < 0 else gx - 0.04,
                     gx + 0.04 if gx < 0 else gx, WHITE)
    over = 0.2
    mid = (back + front) / 2
    slope = (ridge - eave) / ((front - back) / 2)
    m.roof((-hx - over, hx + over), (back - over, front + over), eave - over * slope, ridge + 0.02, 0.06, VERDIGRIS, along="x")
    for k in range(15):
        x = -hx - over + 0.15 + k * (2 * (hx + over) - 0.3) / 14
        for e in (back - over, front + over):
            m.rod((x, eave - over * slope + 0.06, e), (x, ridge + 0.08, mid), 0.016, VERDIGRIS_DARK, sides=3)
    m.span((-hx - over, hx + over), (ridge + 0.05, ridge + 0.13), (mid - 0.06, mid + 0.06), VERDIGRIS_DARK)
    for e in (back - over, front + over):
        m.span((-hx - over, hx + over), (eave - over * slope - 0.06, eave - over * slope + 0.02),
               (e - 0.03 if e > 0 else e - 0.0, e + 0.0 if e > 0 else e + 0.03), WHITE)
    # ---- the small square cupola with a lit lantern on the ridge
    cz = mid
    m.span((-0.38, 0.38), (ridge - 0.2, ridge + 0.55), (cz - 0.38, cz + 0.38), WHITE)
    for side in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        for k in range(4):
            y = ridge + 0.05 + k * 0.11
            if side[1]:
                m.span((-0.26, 0.26), (y, y + 0.04), (cz + side[1] * 0.38, cz + side[1] * 0.4), "c9d6d4")
            else:
                m.span((side[0] * 0.38, side[0] * 0.4) if side[0] > 0 else (-0.4, -0.38), (y, y + 0.04), (cz - 0.26, cz + 0.26), "c9d6d4")
    m.span((-0.46, 0.46), (ridge + 0.55, ridge + 0.62), (cz - 0.46, cz + 0.46), WHITE)
    m.cylinder((0.0, ridge + 0.62, cz), 0.6, 0.45, VERDIGRIS, top=0.02, sides=4, smooth=False)
    m.span((-0.08, 0.08), (ridge + 1.0, ridge + 1.2), (cz - 0.08, cz + 0.08), WINDOW, GLOW)
    m.cylinder((0.0, ridge + 1.2, cz), 0.11, 0.12, VERDIGRIS_DARK, top=0.01, sides=4, smooth=False)
    # ---- wide windows with blue shutters, front and sides
    for wx in (-1.85, 1.85):
        window(m, (wx - 0.42, wx + 0.42), (0.95, 2.2), front + 0.014, WHITE, shutters=BLUE, bars=1, frame=0.06)
    side_window(m, (-2.3, -1.2), (0.95, 2.2), hx + 0.014, WHITE, 1.0, shutters=BLUE)
    side_window(m, (-0.4, 0.7), (0.95, 2.2), hx + 0.014, WHITE, 1.0, shutters=BLUE)
    side_window(m, (-2.3, -1.2), (0.95, 2.2), -hx - 0.014, WHITE, -1.0, shutters=BLUE)
    side_window(m, (-0.4, 0.7), (0.95, 2.2), -hx - 0.014, WHITE, -1.0, shutters=BLUE)
    # Glass panes either side of the door in the bay.
    for (x0, x1) in ((-bx + 0.12, d0 - 0.12), (d1 + 0.12, bx - 0.12)):
        m.span((x0, x1), (0.5, DOOR_TALL), (wall - 0.02, wall + 0.005), "bcd9e6")
    # ---- the deep entrance canopy, cantilevered 1.2 m out past the door (no posts)
    cy = 2.32
    cw = 1.55
    m.span((-cw, cw), (cy, cy + 0.12), (front, wall + 1.2), WHITE)
    m.span((-cw, cw), (cy + 0.12, cy + 0.15), (front, wall + 1.2), VERDIGRIS)
    for k in range(9):
        sx_ = -cw + 0.15 + k * (2 * cw - 0.3) / 8
        m.span((sx_ - 0.012, sx_ + 0.012), (cy + 0.15, cy + 0.18), (front, wall + 1.2), VERDIGRIS_DARK)
    m.span((-cw - 0.02, cw + 0.02), (cy - 0.02, cy + 0.17), (wall + 1.18, wall + 1.22), WHITE)
    for k in range(3):
        m.disc((-0.8 + k * 0.8, cy - 0.005, wall + 0.6), 0.08, 0.01, WINDOW, sides=8, slot=GLOW)
    # A bench and a potted fern under the canopy, a ramp with a white rail beside the step.
    m.span((-2.4, -1.4), (0.42, 0.47), (front + 0.15, front + 0.55), WOOD)
    m.span((-2.4, -1.4), (0.55, 0.85), (front + 0.12, front + 0.16), WOOD)
    for lx in (-2.32, -1.48):
        m.span((lx - 0.03, lx + 0.03), (0.0, 0.42), (front + 0.18, front + 0.52), IRON)
    m.cylinder((-1.25, 0.0, front + 0.5), 0.17, 0.32, TERRACOTTA, top=0.2, sides=10)
    m.leaf_fan((-1.25, 0.32, front + 0.5), 8, 0.45, 0.14, LEAF, droop=1.2, seed=7, rise=0.6)
    m.quad_slab([(bx + 0.02, 0.18, front + 0.05), (2.5, 0.0, front + 0.05), (2.5, 0.0, front + 0.9), (bx + 0.02, 0.18, front + 0.9)],
                0.02, LIMESTONE_DARK)
    for px in (bx + 0.1, 1.8, 2.45):
        h = 0.18 * (2.5 - px) / (2.5 - bx)
        m.cylinder((px, h, front + 0.86), 0.025, 0.85, WHITE, sides=6)
    m.rod((bx + 0.1, 1.05, front + 0.86), (2.45, 0.87, front + 0.86), 0.025, WHITE, sides=6)
    body = m.finish()

    def leaf(d: Model, w: float) -> None:
        d.span((0.0, w), (0.0, DOOR_TALL), (0.0, DOOR_THICK), "9aa4aa")
        for (x0, x1) in ((0.05, w / 2 - 0.01), (w / 2 + 0.01, w - 0.05)):
            d.span((x0, x1), (0.08, DOOR_TALL - 0.06), (DOOR_THICK, DOOR_THICK + 0.008), "bcd9e6")
        # The heart decal across the two panes, and the door's words.
        d.heart((w / 2, 1.12), 0.24, DOOR_THICK + 0.008, DOOR_THICK + 0.014, RED)
        d.words("Rest and heal", (w / 2, 1.55, DOOR_THICK + 0.008), 0.08, BLUE, 0.006, max_width=w - 0.2)
        d.span((w / 2 - 0.012, w / 2 + 0.012), (0.08, DOOR_TALL - 0.06), (DOOR_THICK, DOOR_THICK + 0.012), "7b858b")
    return [body, door_model(c, leaf)]


BUILDERS = {
    "depot-store": depot_store,
    "greenhouse": greenhouse,
    "porch-house": porch_house,
    "mountain-clinic": mountain_clinic,
}


def main() -> None:
    a = args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.blend_dir, exist_ok=True)
    only = [n for n in a.only.split(",") if n]
    failed = []
    for name, build in BUILDERS.items():
        if only and name not in only:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        obs = build()
        bpy.context.view_layer.update()
        c = CONTRACT[name]
        lo, hi = bounds([obs[0]])
        print("HEARTH-BOUNDS %s x %.2f..%.2f up %.2f..%.2f z %.2f..%.2f" % (name, lo[0], hi[0], lo[1], hi[1], lo[2], hi[2]))
        total = export(obs, os.path.join(a.out, name + ".glb"), os.path.join(a.blend_dir, name + ".blend"))
        if not BUDGET[0] <= total <= BUDGET[1]:
            failed.append("%s has %d triangles, outside %s" % (name, total, BUDGET))
        fx, fz = c["footprint"][0] / 2, c["footprint"][2] / 2
        if lo[0] < -fx - 0.05 or hi[0] > fx + 0.05 or lo[2] < -fz - 0.05:
            failed.append("%s reaches outside its footprint sideways or at the back" % name)
    if failed:
        raise SystemExit("build_hearth_buildings: " + "; ".join(failed))


main()
