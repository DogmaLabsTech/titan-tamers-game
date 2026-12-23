"""Builds Cinder Hollow's four enterable buildings' OUTSIDES in headless
Blender: the Forge Town Shop, the Forge Gym, the Stage Inn (the "home" building) and Mapledale House
(the medical centre). The rooms inside are the shared ones: each keeps its building.json footprint (x, z),
door and room; only the height (footprint y) is this model's.

Run from the repo root, Blender 4.2 or newer (made with 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/story/places/cinder-hollow/blender/build_buildings.py -- \
      --out assets/story/places/cinder-hollow/buildings --blend-dir <scratch folder>
Writes <out>/<building>/outside.glb and <out>/<building>/building.json (a copy of
assets/story/buildings/<building>/building.json with this model's height).

The building contract (scripts/story/blender/build_shop.py's header): origin at the footprint's
middle on the ground, door facing +z (south). The door is its own mesh "Door", its origin on the hinge
(the doorway's west side, on the inside face of the shut door), built along +x; it swings about y
into a dark hall at least TownLayout's hall depth deep (min(door width + 0.05, wall + z/2 - 0.3)).
The front wall's outer face stands at building.json's door z. Window glass and lamps are on "Glow".
Nothing stands in the doorway strip (door x +- half the door's width) from the hall's back to the
footprint's front edge.
"""

import json
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hollow_kit as K  # noqa: E402
from hollow_kit import hexc  # noqa: E402

ROOF_SLATE = hexc("4E4248")
SHINGLE = hexc("6A4A3A")
CLAPBOARD = hexc("EEE8DA")
WHITE_BRICK = hexc("ECE6DA")
SHUTTER_BLACK = hexc("2A2C30")

BUDGETS = K.budgets("buildings")
HEIGHTS = {"shop": 6.3, "gym": 7.5, "home": 7.0, "medical": 6.7}


def load_json(name):
    path = os.path.join(K.REPO, "assets", "story", "buildings", name, "building.json")
    with open(path) as f:
        return json.load(f)


def hall_depth(width, wall, size_z):
    return min(width + 0.05, wall + size_z / 2.0 - 0.3)


def front_with_door(p, x0, x1, wall, door_x, door_w, door_top, y0, top, color, thick=0.2):
    """The front wall from x0 to x1 (outer face at z=wall, `thick` deep) with a doorway gap."""
    left, right = door_x - door_w / 2.0 - 0.02, door_x + door_w / 2.0 + 0.02
    zc = wall - thick / 2.0
    if left > x0:
        p.gbox((left - x0, top - y0, thick), ((x0 + left) / 2, (y0 + top) / 2, zc), color)
    if x1 > right:
        p.gbox((x1 - right, top - y0, thick), ((right + x1) / 2, (y0 + top) / 2, zc), color)
    p.gbox((right - left, top - door_top, thick), (door_x, (door_top + top) / 2, zc), color)


def hall(p, door_x, door_w, door_top, wall, depth, y0, thick=0.2):
    """The dark hall behind the doorway: floor, both sides, ceiling and back, all HALL_DARK."""
    left, right = door_x - door_w / 2.0 - 0.02, door_x + door_w / 2.0 + 0.02
    back = wall - depth - 0.12
    zc = (wall - thick + back) / 2.0
    d = (wall - thick) - back + 0.02
    p.gbox((right - left, 0.02, d), (door_x, y0 + 0.01, zc), K.HALL_DARK)
    for x in (left - 0.03, right + 0.03):
        p.gbox((0.06, door_top - y0 + 0.1, d), (x, (y0 + door_top) / 2, zc), K.HALL_DARK)
    p.gbox((right - left + 0.12, 0.06, d), (door_x, door_top + 0.03, zc), K.HALL_DARK)
    p.gbox((right - left + 0.12, door_top - y0 + 0.1, 0.06), (door_x, (y0 + door_top) / 2, back - 0.03), K.HALL_DARK)
    return back - 0.06


def door_frame(p, door_x, door_w, door_top, wall, y0, color, depth=0.06):
    left, right = door_x - door_w / 2.0 - 0.02, door_x + door_w / 2.0 + 0.02
    for x in (left - 0.06, right + 0.06):
        p.gbox((0.12, door_top - y0, depth), (x, (y0 + door_top) / 2, wall + depth / 2), color)
    p.gbox((right - left + 0.24, 0.14, depth), (door_x, door_top + 0.07, wall + depth / 2), color)


def pane(p, centre, across, up, light=(K.LAMP, K.LAMP_DEEP), glow=True):
    """A window's glass: the sky in it by day; at night the lamplight inside, strongest low down (a "Beam" a
    hair before it: K.LAMP is warm, a "Glow" pane this big would be a white block)."""
    out = K.Vector(across).cross(K.Vector(up)).normalized()
    p.gpane(centre, across, up, K.PANE_LOW, K.PANE_TOP)
    if glow:  # two layers: one "Beam" alone is dimmer than a lit window
        for k in (1, 2):
            p.gpane(tuple(K.Vector(centre) + out * 0.003 * k), across, up, light[0], light[1], glow="Beam")


FORGE_LIGHT = (K.FIRE_HOT, K.FIRE)


def window(p, x, y, w, h, wall, frame=K.CREAM, glow=True, sill=True, panes=True, depth=0.05, light=(K.LAMP, K.LAMP_DEEP)):
    """A window on a south face at z=wall: frame, glass (lit at night), muntins, a stone sill."""
    p.gbox((w + 0.14, h + 0.14, depth), (x, y, wall + depth / 2), frame)
    pane(p, (x, y, wall + depth + 0.004), (w / 2, 0, 0), (0, h / 2, 0), light, glow)
    if panes:
        p.gbox((0.04, h, depth), (x, y, wall + depth / 2 + 0.016), frame)
        p.gbox((w, 0.04, depth), (x, y + h * 0.1, wall + depth / 2 + 0.016), frame)
    if sill:
        p.gbox((w + 0.25, 0.07, 0.14), (x, y - h / 2 - 0.08, wall + 0.07), K.STONE)


def side_window(p, x_face, y, z, w, h, sign, frame=K.CREAM, glow=True, light=(K.LAMP, K.LAMP_DEEP)):
    """A window on an east (sign +1) or west (sign -1) face at x=x_face."""
    p.gbox((0.04, h + 0.14, w + 0.14), (x_face + sign * 0.02, y, z), frame)
    pane(p, (x_face + sign * 0.042, y, z), (0, 0, -sign * w / 2), (0, h / 2, 0), light, glow)


def half_disc(p, x, y, r, south, depth, color, glow=False, n=10):
    """A half-round (fanlight) shape standing on the line y, its flat edge at the bottom."""
    pts = [(x + r * math.cos(math.pi * k / n), y + r * math.sin(math.pi * k / n)) for k in range(n + 1)]
    p.gprism(pts, depth, south, color, glow=glow)


def fanlight(p, x, y, r, south):
    """The lit half-round glass over a door: dark glass, and the lamplight on it (a "Beam", as in pane())."""
    half_disc(p, x, y, r, south, 0.02, K.PANE_LOW)
    for k in (1, 2):
        half_disc(p, x, y, r, south + 0.004 * k, 0.02, K.LAMP, glow="Beam")


def door_leaf(name, width, height, color, knob=K.BRASS, panels=None, rivets=False, glass=False):
    """The door: built from its hinge (origin) along +x, its outer face 0.06 m south of the hinge."""
    d = K.KPiece(name)
    t = 0.06
    d.gbox((width, height, t), (width / 2, height / 2, t / 2), color)
    if panels:
        for (px, py, pw, ph) in panels:
            d.gbox((pw, ph, 0.015), (px, py, t + 0.007), K.mix(color, (0, 0, 0), 0.25))
    if glass:
        pane(d, (width / 2, height * 0.75, t + 0.008), (width * 0.275, 0, 0), (0, height * 0.125, 0))
    if rivets:
        for i in range(5):
            for x in (0.08, width - 0.08):
                d.gbox((0.04, 0.04, 0.02), (x, 0.25 + i * (height - 0.5) / 4, t + 0.01), K.IRON_LIGHT)
        d.gbox((width - 0.1, 0.06, 0.02), (width / 2, height * 0.5, t + 0.01), K.IRON_LIGHT)
    d.gball(0.04, (width - 0.12, height * 0.48, t + 0.04), knob, detail=0)
    return d.finish()


# ---------------------------------------------------------------- the Forge Town Shop

def shop(info):
    """A corner five-and-dime: two storeys of red brick, a tall stepped false front, a rounded corner
    turret on the east, big display windows (sweets and tamer balls), a maple-and-cream awning, a gold
    rooftop board, a brass bell bracket over the door and a fading ghost sign on the west wall."""
    p = K.KPiece("ShopOutside")
    fx, fz = info["footprint"][0] / 2, info["footprint"][2] / 2
    door_x, wall = info["door"]
    door_w, door_top, y0 = 1.06, 2.25, 0.25
    depth = hall_depth(door_w, wall, info["footprint"][2])
    hx = fx - 0.15
    back = -fz + 0.15
    top = 4.6
    # plinth and the body (behind the hall)
    p.gbox((2 * fx, y0, 2 * fz), (0, y0 / 2, 0), K.STONE_DARK)
    hall_back = hall(p, door_x, door_w, door_top, wall, depth, y0)
    p.gbox((2 * hx, top - y0, hall_back - back), (0, (top + y0) / 2, (hall_back + back) / 2), K.BRICK)
    for x in (-hx + 0.1, hx - 0.1):
        p.gbox((0.2, top - y0, wall - hall_back), (x, (top + y0) / 2, (wall + hall_back) / 2), K.BRICK)
    front_with_door(p, -hx, hx - 0.5, wall, door_x, door_w, door_top, y0, top, K.BRICK)
    # brick string courses and a stone cornice
    for y in (0.9, 2.6):
        p.gbox((2 * hx + 0.04, 0.1, 0.04), (0, y, wall + 0.02), K.BRICK_DARK)
    p.gbox((2 * hx + 0.1, 0.18, 0.3), (0, top - 0.05, wall - 0.05), K.STONE)
    # the stepped false front over the street
    steps = [(-hx, top), (-hx, 5.1), (-1.9, 5.1), (-1.9, 5.6), (-0.9, 5.6), (-0.9, 6.05), (0.9, 6.05),
             (0.9, 5.6), (1.9, 5.6), (1.9, 5.1), (hx - 0.5, 5.1), (hx - 0.5, top)]
    p.gprism(steps, 0.25, wall, K.BRICK)
    p.gprism([(-0.95, 6.05), (0.95, 6.05), (0.95, 6.18), (-0.95, 6.18)], 0.32, wall + 0.04, K.STONE)
    for x0, x1, y in ((-hx, -1.9, 5.1), (-1.9, -0.9, 5.6), (0.9, 1.9, 5.6), (1.9, hx - 0.5, 5.1)):
        p.gbox((x1 - x0 + 0.06, 0.1, 0.32), ((x0 + x1) / 2, y + 0.05, wall - 0.1), K.STONE)
    # rooftop board "SHOP" on the false front
    p.gbox((1.7, 0.5, 0.06), (0, 5.55, wall + 0.05), K.CREAM)
    p.gtext("SHOP", 0.3, (0, 5.55, wall + 0.083), K.MAPLE)
    p.gbox((1.8, 0.06, 0.07), (0, 5.82, wall + 0.05), K.GOLD)
    p.gbox((1.8, 0.06, 0.07), (0, 5.28, wall + 0.05), K.GOLD)
    # flat roof behind it, a chimney at the back
    p.gbox((2 * hx, 0.12, wall - back), (0, top + 0.06, (wall + back) / 2), ROOF_SLATE)
    p.gbox((0.6, 1.3, 0.6), (-2.0, top + 0.65, back + 0.6), K.BRICK_DARK)
    p.gbox((0.7, 0.1, 0.7), (-2.0, top + 1.3, back + 0.6), K.SOOT)
    # the rounded corner turret (east), up past the false front's shoulder
    tx, tz, tr = hx - 0.55, wall - 0.55, 0.5
    p.gcyl(tr, tr, 5.0 - y0, (tx, y0, tz), K.BRICK, sides=12)
    p.gcyl(tr + 0.05, tr + 0.05, 0.12, (tx, 2.6, tz), K.STONE, sides=12)
    p.gcyl(tr + 0.08, tr + 0.08, 0.15, (tx, 5.0, tz), K.STONE, sides=12)
    p.gcyl(tr + 0.08, 0.0, 1.0, (tx, 5.15, tz), K.COPPER, sides=12)
    p.gball(0.07, (tx, 6.17, tz), K.GOLD, detail=0)
    for (a, y) in ((-30, 1.5), (-30, 3.5), (20, 3.5)):
        r = math.radians(a)
        out = K.Vector((math.sin(r), 0.0, math.cos(r)))
        at = K.Vector((tx, y, tz)) + out * (tr + 0.01)
        p.gbox((0.48, 0.88, 0.04), tuple(at), K.CREAM, turn_deg=a)
        pane(p, tuple(at + out * 0.025), (0.2 * math.cos(r), 0.0, -0.2 * math.sin(r)), (0.0, 0.4, 0.0))
    # display window west of the door: jars of sweets and a row of tamer balls
    wx0, wx1 = -hx + 0.25, door_x - door_w / 2 - 0.35
    wcx, ww = (wx0 + wx1) / 2, wx1 - wx0
    window(p, wcx, 1.5, ww, 1.4, wall, frame=K.CREAM, panes=False)
    p.gbox((ww, 0.06, 0.25), (wcx, 0.83, wall + 0.1), K.WOOD)
    rng = random.Random(3)
    for k in range(6):
        x = wx0 + 0.25 + k * (ww - 0.5) / 5
        p.gcyl(0.1, 0.1, 0.3, (x, 0.86, wall + 0.12), [K.MAPLE, K.GOLD, hexc("D8A0C0"), K.TEAL][k % 4], sides=6)
        p.gcyl(0.06, 0.06, 0.05, (x, 1.16, wall + 0.12), K.CREAM, sides=6)
    for k in range(7):
        x = wx0 + 0.2 + k * (ww - 0.4) / 6
        p.gball(0.085, (x, 1.95, wall + 0.1), K.MAPLE, detail=0)
        p.gbox((0.17, 0.02, 0.02), (x, 1.95, wall + 0.17), K.CREAM)
    # upper windows
    for x in (-2.2, -0.75, 0.75):
        window(p, x, 3.55, 0.75, 1.05, wall)
    # the awning over the window and the door (maple and cream stripes)
    ax0, ax1 = -hx + 0.1, door_x + door_w / 2 + 0.25
    n = 10
    for i in range(n):
        x = ax0 + (ax1 - ax0) * (i + 0.5) / n
        p.gbox(((ax1 - ax0) / n + 0.005, 0.04, 0.5), (x, 2.55, wall + 0.25), K.MAPLE if i % 2 == 0 else K.CREAM,
               tilt=K.Matrix.Rotation(math.radians(-22), 4, "X"))
        p.gbox(((ax1 - ax0) / n + 0.005, 0.16, 0.03), (x, 2.38, wall + 0.5), K.MAPLE if i % 2 == 0 else K.CREAM)
    # the door: frame, brass bell bracket, step
    door_frame(p, door_x, door_w, door_top, wall, y0, K.CREAM)
    p.gbox((0.04, 0.04, 0.35), (door_x + 0.2, door_top + 0.25, wall + 0.17), K.BRASS)
    p.gcyl(0.08, 0.04, 0.14, (door_x + 0.2, door_top + 0.06, wall + 0.32), K.BRASS, sides=6)
    p.gbox((door_w + 0.5, 0.12, 0.3), (door_x, 0.06, min(wall + 0.15, fz - 0.15)), K.STONE)
    # window lettering board "Treats and balls" under the awning
    p.gbox((ww * 0.8, 0.22, 0.03), (wcx, 2.32, wall + 0.03), K.SOOT)
    p.gtext("Treats and balls", 0.12, (wcx, 2.32, wall + 0.048), K.GOLD)
    # the ghost sign on the west wall: a pale panel, a smiling titan (circles) and a word band
    gx = -hx - 0.005
    p.gbox((0.02, 1.4, 2.4), (gx, 3.3, (wall + back) / 2), K.mix(K.BRICK, K.CREAM, 0.45))
    p.gbox((0.02, 0.9, 0.9), (gx - 0.004, 3.4, (wall + back) / 2 + 0.6), K.mix(K.EMBER, K.CREAM, 0.45))
    p.gbox((0.02, 0.12, 0.4), (gx - 0.008, 3.2, (wall + back) / 2 + 0.6), K.mix(K.BRICK, K.CREAM, 0.15))
    p.gbox((0.02, 0.3, 1.1), (gx - 0.004, 3.3, (wall + back) / 2 - 0.55), K.mix(K.GOLD, K.CREAM, 0.4))
    # side windows (east, behind the turret) and downpipe
    side_window(p, hx, 3.5, -0.8, 0.7, 1.0, 1)
    side_window(p, hx, 1.6, -0.8, 0.7, 1.0, 1)
    p.gbox((0.08, top, 0.08), (-hx + 0.08, top / 2, wall + 0.06), K.IRON)
    body = p.finish()
    leaf = door_leaf("Door", door_w, door_top - y0, K.MAPLE, panels=[(door_w / 2, 0.45, door_w * 0.6, 0.5)],
                     glass=True)
    return body, leaf, (door_x - door_w / 2, y0, wall - 0.08 - 0.06)


# ---------------------------------------------------------------- the Forge Gym

## The gym's name board (on the lintel, over the doors' rail at 2.75 m) and the furnace window over it.
BOARD_Y = 3.05
FURNACE_Y = 4.08

def gym(info):
    """A foundry hall: soot-brick lower walls, red brick above, an iron-trussed sawtooth roof with
    glowing skylights in its slopes, a round brick chimney with an iron band (back left), iron
    sliding doors pushed open round a riveted door with a glowing gap, a round furnace window over it
    and an anvil sign hanging from chains."""
    p = K.KPiece("Gym")
    fx, fz = info["footprint"][0] / 2, info["footprint"][2] / 2
    door_x, wall = info["door"]
    door_w, door_top, y0 = 1.32, 2.5, 0.15
    depth = hall_depth(door_w, wall, info["footprint"][2])
    hx = fx - 0.15
    back = -fz + 0.15
    low, top = 2.5, 5.0
    p.gbox((2 * fx, y0, 2 * fz), (0, y0 / 2, 0), K.STONE_DARK)
    hall_back = hall(p, door_x, door_w, door_top, wall, depth, y0)
    # body: soot below, brick above
    p.gbox((2 * hx, low - y0, hall_back - back), (0, (low + y0) / 2, (hall_back + back) / 2), K.SOOT)
    p.gbox((2 * hx, top - low, wall - back), (0, (top + low) / 2, (wall + back) / 2 - 0.1), K.BRICK)
    for x in (-hx + 0.1, hx - 0.1):
        p.gbox((0.2, low - y0, wall - hall_back), (x, (low + y0) / 2, (wall + hall_back) / 2), K.SOOT)
    front_with_door(p, -hx, hx, wall, door_x, door_w, door_top, y0, low, K.SOOT)
    p.gbox((2 * hx, top - low, 0.2), (0, (top + low) / 2, wall - 0.1), K.BRICK)
    p.gbox((2 * hx + 0.06, 0.14, 0.06), (0, low, wall + 0.03), K.STONE)
    # brick pilasters and the side walls' arched windows
    for x in (-hx + 0.15, -2.2, 2.2, hx - 0.15):
        p.gbox((0.35, top - y0, 0.14), (x, (top + y0) / 2, wall + 0.07), K.BRICK_DARK)
    for x in (-3.15, 3.15):
        p.gcyl(0.57, 0.57, 0.05, (x, 4.35, wall), K.STONE, sides=12, axis="south")
        window(p, x, 3.7, 1.0, 1.3, wall, frame=K.STONE, light=FORGE_LIGHT)
        p.garch((x, 4.35, wall + 0.054), 0.5, K.PANE_TOP)
        for k in (1, 2):
            p.garch((x, 4.35, wall + 0.054 + 0.003 * k), 0.5, K.FIRE, glow="Beam")
        p.gfan((x, 3.9, wall + 0.12), (0.93, 0, 0), (0, 1.35, 0), K.FIRE_DEEP, sides=12, core=0.5, mid=0.5)
        for dx in (-0.25, 0.0, 0.25):  # iron bars: a works' window, not one bright sheet
            p.gbox((0.035, 1.3, 0.03), (x + dx, 3.7, wall + 0.07), K.IRON)
        for dy in (-0.33, 0.0, 0.33, 0.65):
            p.gbox((1.0, 0.035, 0.03), (x, 3.7 + dy, wall + 0.07), K.IRON)
    for z in (-2.5, -0.5, 1.5):
        for sgn in (-1, 1):
            side_window(p, sgn * hx, 3.7, z, 1.0, 1.3, sgn, frame=K.STONE, light=FORGE_LIGHT)
    # the round furnace window over the door, ember (raised over the name board on the lintel)
    p.gcyl(0.75, 0.75, 0.08, (door_x, FURNACE_Y, wall), K.IRON, sides=16, axis="south")
    p.gcyl(0.62, 0.62, 0.1, (door_x, FURNACE_Y, wall + 0.005), hexc("5A2A1C"), sides=16, axis="south")
    # the furnace roaring behind it: a fire's light over the whole round, hottest low in the middle
    p.gfan((door_x, FURNACE_Y, wall + 0.108), (0.62, 0, 0), (0, 0.62, 0), K.FIRE, sides=16, core=0.97, mid=0.75)
    p.gfan((door_x, FURNACE_Y - 0.2, wall + 0.112), (0.42, 0, 0), (0, 0.38, 0), K.FIRE_HOT, sides=10)
    p.gfan((door_x, FURNACE_Y, wall + 0.2), (1.5, 0, 0), (0, 1.15, 0), K.FIRE_DEEP, sides=16, core=0.45, mid=0.55)
    for a in range(0, 180, 45):
        p.gbox((1.24, 0.05, 0.03), (door_x, FURNACE_Y, wall + 0.1), K.IRON,
               tilt=K.Matrix.Rotation(math.radians(a), 4, "Y"))
    # the sliding iron doors pushed open on their rail, and a glowing gap round the doorway
    p.gbox((2 * hx - 0.3, 0.1, 0.1), (0, door_top + 0.25, wall + 0.12), K.IRON)
    for sgn in (-1, 1):
        x = door_x + sgn * (door_w / 2 + 0.85)
        p.gbox((1.5, door_top - y0 + 0.1, 0.08), (x, (door_top + y0) / 2 + 0.05, wall + 0.08), K.IRON)
        for i in range(4):
            p.gbox((1.4, 0.05, 0.02), (x, y0 + 0.3 + i * 0.6, wall + 0.13), K.IRON_LIGHT)
        for i in range(5):
            for xx in (x - 0.65, x + 0.65):
                p.gbox((0.04, 0.04, 0.02), (xx, y0 + 0.2 + i * 0.5, wall + 0.13), K.IRON_LIGHT)
    for x in (door_x - door_w / 2 - 0.06, door_x + door_w / 2 + 0.06):
        p.gbox((0.05, door_top - y0, 0.04), (x, (door_top + y0) / 2, wall + 0.02), K.EMBER)
        p.gpane((x, (door_top + y0) / 2, wall + 0.045), (0.05, 0, 0), (0, (door_top - y0) / 2, 0), K.FIRE_HOT, K.FIRE, glow="Beam")
    p.gbox((door_w + 0.17, 0.05, 0.04), (door_x, door_top + 0.03, wall + 0.02), K.EMBER)
    p.gpane((door_x, door_top + 0.03, wall + 0.045), (door_w / 2 + 0.08, 0, 0), (0, 0.04, 0), K.FIRE, K.FIRE, glow="Beam")
    # sawtooth roof: three teeth; each slope rises from the south to a glazed north face (as real
    # sawtooth roofs do), with a row of skylights (Glow) set in each slope so the camera sees them
    span = wall - back - 0.1
    tooth = span / 3
    rise = 1.7
    ang = math.atan2(rise, tooth)
    L = math.hypot(rise, tooth)
    for k in range(3):
        zs = wall - k * tooth
        zn = zs - tooth
        p.gbox((2 * hx + 0.1, 0.1, L), (0, top + rise / 2, (zs + zn) / 2), ROOF_SLATE,
               tilt=K.Matrix.Rotation(ang, 4, "X"))
        for i in range(4):
            x = -hx + (i + 0.5) * (2 * hx) / 4
            # each skylight: an iron curb, six small panes between bars, the hall's firelight in them (the
            # front ones hotter: the furnace is under them)
            up = K.Vector((0.0, rise / L, -tooth / L))
            out = K.Vector((0.0, tooth / L, rise / L))
            mid = K.Vector((x, top + rise / 2, (zs + zn) / 2)) + out * 0.052
            p.gbox((1.32, 0.05, L * 0.55 + 0.12), tuple(mid), K.IRON, tilt=K.Matrix.Rotation(ang, 4, "X"))
            low = K.mix(K.FIRE_DEEP, K.FIRE_HOT, 0.8 - 0.35 * ((i + k) % 2) - 0.1 * k)
            pane(p, tuple(mid + out * 0.03), (0.6, 0, 0), tuple(up * L * 0.275), (low, K.mix(K.DARK, low, 0.6)))
            for dx in (-0.2, 0.2):
                p.gbox((0.05, 0.03, L * 0.55), tuple(mid + out * 0.035 + K.Vector((dx, 0, 0))), K.IRON,
                       tilt=K.Matrix.Rotation(ang, 4, "X"))
            p.gbox((1.2, 0.03, 0.05), tuple(mid + out * 0.035), K.IRON, tilt=K.Matrix.Rotation(ang, 4, "X"))
        p.gbox((2 * hx, rise, 0.08), (0, top + rise / 2, zn + 0.04), hexc("6A6458"))
        p.gbox((2 * hx + 0.14, 0.1, 0.14), (0, top + rise, zn), K.IRON)
        # the iron truss showing on each end
        for sgn in (-1, 1):
            x = sgn * (hx + 0.06)
            p.gbeam((x, top, zn), (x, top + rise, zn), 0.1, K.IRON, sides=4)
            p.gbeam((x, top, zs), (x, top + rise, zn), 0.1, K.IRON, sides=4)
            p.gbeam((x, top, (zs + zn) / 2), (x, top + rise * 0.5, (zs + zn) / 2), 0.06, K.IRON, sides=4)
            p.gbeam((x, top, zn), (x, top, zs), 0.1, K.IRON, sides=4)
        # end walls of each tooth (triangles of brick)
        for sgn in (-1, 1):
            bm = K.bmesh.new()
            x = sgn * hx
            v = [bm.verts.new(K.g(x, top, zs)), bm.verts.new(K.g(x, top + rise, zn)), bm.verts.new(K.g(x, top, zn))]
            bm.faces.new(v)
            p.add_two_tone(bm, K.BRICK, K.BRICK, 0, 1)
    # the round chimney (back left), 11 m, with an iron band and a glowing top
    cx, cz = -hx + 0.75, back + 0.75
    p.gbox((1.3, 1.0, 1.3), (cx, top + 0.5, cz), K.SOOT)
    p.gcyl(0.6, 0.45, 11.0 - top - 1.0, (cx, top + 1.0, cz), K.BRICK, sides=12)
    for y in (7.5, 9.6):
        p.gcyl(0.62 - 0.02 * (y - 6), 0.62 - 0.02 * (y - 6), 0.18, (cx, y, cz), K.IRON, sides=12)
    p.gcyl(0.52, 0.52, 0.2, (cx, 10.9, cz), K.SOOT, sides=12)
    p.gcyl(0.38, 0.38, 0.04, (cx, 11.1, cz), K.EMBER, sides=12, glow="ember")
    # firelight on the chimney's throat and down its shoulders
    p.gfan((cx, 10.3, cz + 0.6), (0.8, 0, 0), (0, 0.85, 0), K.FIRE, sides=12)
    # the anvil sign on chains from an iron arm (east of the door), "Bram" on its face
    ax = door_x + door_w / 2 + 1.9
    az = fz - 0.08
    p.gbox((0.06, 0.06, az - wall), (ax, 3.2, (az + wall) / 2), K.IRON)
    for dx in (-0.25, 0.25):
        p.gbeam((ax + dx, 2.75, az - 0.05), (ax, 3.18, az - 0.05), 0.02, K.IRON, sides=3)
    p.gbox((0.75, 0.16, 0.1), (ax, 2.68, az - 0.05), K.IRON_LIGHT)
    p.gbox((0.3, 0.16, 0.1), (ax, 2.52, az - 0.05), K.IRON_LIGHT)
    p.gbox((0.55, 0.12, 0.1), (ax, 2.38, az - 0.05), K.IRON_LIGHT)
    p.gcyl(0.08, 0.0, 0.3, (ax + 0.37, 2.68, az - 0.05), K.IRON_LIGHT, sides=4, axis="x")
    p.gtext("Bram", 0.1, (ax, 2.68, az + 0.003), K.GOLD)
    # the gym's name board on the door's lintel, just over the doors' rail: low enough that the
    # game camera sees it below the HUD's top row
    p.gbox((2.4, 0.42, 0.06), (door_x, BOARD_Y, wall + 0.14), K.SOOT)
    p.gtext("Forge Gym", 0.26, (door_x, BOARD_Y, wall + 0.173), K.GOLD, glow=True)
    p.gbox((2.5, 0.05, 0.07), (door_x, BOARD_Y + 0.22, wall + 0.14), K.GOLD)
    p.gbox((2.5, 0.05, 0.07), (door_x, BOARD_Y - 0.22, wall + 0.14), K.GOLD)
    body = p.finish()
    leaf = door_leaf("Door", door_w, door_top - y0, K.IRON, knob=K.BRASS, rivets=True)
    return body, leaf, (door_x - door_w / 2, y0, wall - 0.08 - 0.06)


# ---------------------------------------------------------------- the Stage Inn (home)

def inn(info):
    """After the old stagecoach inn: a limestone ground floor, white clapboard above, two long porches
    across the front (turned posts and railings), teal shutters, two brick end chimneys, a shingle
    roof, a coach sign, lanterns by the door, a boot scraper and a welcome mat."""
    p = K.KPiece("Cottage")
    fx, fz = info["footprint"][0] / 2, info["footprint"][2] / 2
    door_x, wall = info["door"]
    door_w, door_top, y0 = 0.96, 2.15, 0.12
    depth = hall_depth(door_w, wall, info["footprint"][2])
    hx = fx - 0.42
    back = -fz + 0.25
    ground, eave = 2.6, 5.4
    p.gbox((2 * fx, y0, 2 * fz), (0, y0 / 2, 0), K.STONE_DARK)
    hall_back = hall(p, door_x, door_w, door_top, wall, depth, y0)
    p.gbox((2 * hx, ground - y0, hall_back - back), (0, (ground + y0) / 2, (hall_back + back) / 2), K.STONE)
    for x in (-hx + 0.1, hx - 0.1):
        p.gbox((0.2, ground - y0, wall - hall_back), (x, (ground + y0) / 2, (wall + hall_back) / 2), K.STONE)
    front_with_door(p, -hx, hx, wall, door_x, door_w, door_top, y0, ground, K.STONE)
    # stone courses on the ground floor
    for y in (0.8, 1.5, 2.2):
        p.gbox((2 * hx + 0.02, 0.03, 0.02), (0, y, wall + 0.01), K.STONE_DARK)
    # clapboard upper floors (stepped boards)
    p.gbox((2 * hx, eave - ground, wall - back), (0, (eave + ground) / 2, (wall + back) / 2), CLAPBOARD)
    for k in range(13):
        y = ground + 0.12 + k * (eave - ground - 0.2) / 12
        p.gbox((2 * hx + 0.03, 0.025, 0.03), (0, y, wall + 0.015), hexc("D6CEBE"))
    # gable roof, ridge along x, shingles
    ridge = 6.65
    p.groof(-hx - 0.3, hx + 0.3, wall + 0.35, back - 0.2, eave - 0.05, ridge, SHINGLE)
    p.groof_rows(-hx - 0.3, hx + 0.3, wall + 0.35, back - 0.2, eave - 0.05, ridge, hexc("7E5A48"), K.SOOT, rows=6)
    for k in range(5):
        y = eave + 0.15 + k * 0.25
        zf = wall + 0.35 - (y - eave) / (ridge - eave) * (wall + 0.35 - (wall + back) / 2)
        p.gbox((2 * hx + 0.6, 0.03, 0.05), (0, y + 0.02, zf + 0.01), hexc("5A3E30"),
               tilt=K.Matrix.Rotation(math.radians(-50), 4, "X"))
    # gable ends (clapboard triangles) under the roof
    for sgn in (-1, 1):
        bm = K.bmesh.new()
        x = sgn * hx
        v = [bm.verts.new(K.g(x, eave, wall)), bm.verts.new(K.g(x, ridge - 0.1, (wall + back) / 2)),
             bm.verts.new(K.g(x, eave, back))]
        bm.faces.new(v)
        p.add_two_tone(bm, CLAPBOARD, CLAPBOARD, 0, 1)
    # two brick end chimneys
    for sgn in (-1, 1):
        x = sgn * (hx + 0.12)
        p.gbox((0.5, 7.0 - 0.2, 0.7), (x, (7.0 - 0.2) / 2, (wall + back) / 2), K.BRICK)
        p.gbox((0.6, 0.12, 0.8), (x, 6.86, (wall + back) / 2), K.SOOT)
    # windows with teal shutters: ground (stone), first and second floors
    def shuttered(x, y, w, h):
        window(p, x, y, w, h, wall, frame=K.CREAM)
        for s in (-1, 1):
            p.gbox((w * 0.5, h + 0.1, 0.05), (x + s * (w / 2 + w * 0.3), y, wall + 0.04), K.TEAL)
    for x in (-1.9, -0.6):
        shuttered(x, 1.45, 0.7, 1.1)
    if hx - 0.35 > door_x + door_w / 2 + 0.6:
        shuttered(hx - 0.35, 1.45, 0.45, 1.1)
    for x in (-1.9, -0.6, 0.7, 1.95):
        shuttered(x, 3.35, 0.7, 1.05)
        shuttered(x, 4.75, 0.6, 0.7)
    # the two porches: ground deck (low, walkable), posts, first-floor balcony with railing, roof
    pz0, pz1 = wall, fz - 0.05
    p.gbox((2 * hx + 0.3, 0.06, pz1 - pz0), (0, y0 + 0.03, (pz0 + pz1) / 2), K.WOOD)  # deck
    post_xs = [-hx, -1.25, -0.05 if door_x - door_w / 2 - 0.15 > -0.05 else -0.3, door_x + door_w / 2 + 0.55, hx]
    for x in post_xs:
        p.gcyl(0.08, 0.08, 4.9 - y0, (x, y0, pz1 - 0.12), CLAPBOARD, sides=8)
        for y in (0.5, 1.3, 3.1):
            p.gcyl(0.11, 0.11, 0.12, (x, y, pz1 - 0.12), CLAPBOARD, sides=8)
    # ground-floor railings, open at the doorway strip
    gap0, gap1 = door_x - door_w / 2 - 0.1, door_x + door_w / 2 + 0.1
    for (x0, x1) in ((-hx, gap0), (gap1, hx)):
        if x1 - x0 < 0.2:
            continue
        p.gbox((x1 - x0, 0.06, 0.06), ((x0 + x1) / 2, 0.9, pz1 - 0.12), CLAPBOARD)
        for k in range(int((x1 - x0) / 0.25)):
            p.gbox((0.04, 0.7, 0.04), (x0 + 0.12 + k * 0.25, 0.5, pz1 - 0.12), CLAPBOARD)
    # first-floor balcony
    p.gbox((2 * hx + 0.3, 0.12, pz1 - pz0 + 0.05), (0, ground, (pz0 + pz1) / 2), K.WOOD)
    p.gbox((2 * hx + 0.3, 0.06, 0.06), (0, ground + 0.95, pz1 - 0.12), CLAPBOARD)
    for k in range(int((2 * hx) / 0.25)):
        p.gbox((0.04, 0.9, 0.04), (-hx + 0.12 + k * 0.25, ground + 0.5, pz1 - 0.12), CLAPBOARD)
    # porch roof
    p.gbox((2 * hx + 0.5, 0.1, pz1 - pz0), (0, 4.95, (pz0 + pz1) / 2 - 0.02), SHINGLE,
           tilt=K.Matrix.Rotation(math.radians(-12), 4, "X"))
    # the door: frame, fanlight, lanterns either side, welcome mat, boot scraper
    door_frame(p, door_x, door_w, door_top, wall, y0, K.CREAM)
    half_disc(p, door_x, door_top + 0.14, door_w / 2 + 0.06, wall + 0.07, 0.06, K.CREAM)
    fanlight(p, door_x, door_top + 0.16, door_w / 2 - 0.04, wall + 0.08)
    for s in (-1, 1):
        x = door_x + s * (door_w / 2 + 0.3)
        p.gbox((0.04, 0.04, 0.2), (x, 2.0, wall + 0.1), K.IRON)
        p.gbox((0.16, 0.24, 0.16), (x, 1.85, wall + 0.2), K.IRON)
        p.gbox((0.12, 0.18, 0.17), (x, 1.85, wall + 0.2), K.EMBER, glow="ember")
    p.gbox((door_w, 0.012, 0.5), (door_x, y0 + 0.065, wall + 0.3), hexc("8A3A2A"))
    p.gbox((0.3, 0.12, 0.04), (door_x - door_w / 2 - 0.35, y0 + 0.1, wall + 0.25), K.IRON)
    # the hanging coach sign (a painted coach) on an arm from the west-most door-side post
    sx = post_xs[2]
    p.gbox((0.7, 0.05, 0.05), (sx - 0.35, 2.35, pz1 - 0.05), K.IRON)
    p.gbox((0.6, 0.45, 0.05), (sx - 0.4, 2.0, pz1 - 0.05), K.CREAM)
    p.gbox((0.4, 0.2, 0.02), (sx - 0.4, 2.0, pz1 - 0.02), K.MAPLE)
    for dx in (-0.12, 0.12):
        p.gcyl(0.06, 0.06, 0.02, (sx - 0.4 + dx, 1.88, pz1 - 0.02), K.SOOT, sides=6, axis="south")
    # the inn's name board on the balcony fascia
    p.gbox((1.6, 0.3, 0.05), (-1.2, ground - 0.2, pz1 + 0.02), K.TEAL)
    p.gtext("Stage Inn", 0.18, (-1.2, ground - 0.2, pz1 + 0.048), K.CREAM)
    body = p.finish()
    leaf = door_leaf("Door", door_w, door_top - y0, K.TEAL, panels=[(door_w / 2, 0.5, door_w * 0.6, 0.6),
                                                                    (door_w / 2, 1.4, door_w * 0.6, 0.6)])
    return body, leaf, (door_x - door_w / 2, y0, wall - 0.08 - 0.06)


# ---------------------------------------------------------------- Mapledale House (medical)

def medical(info):
    """A white mansion: white-painted brick, a portico of four tall cream columns under a triangle
    pediment round a projecting entrance with a fanlight over the teal door, black shutters, a hipped
    roof with a small cupola and a gold leaf weathervane, the round heart-and-leaf sign."""
    p = K.KPiece("Body")
    fx, fz = info["footprint"][0] / 2, info["footprint"][2] / 2
    door_x, wall = info["door"]
    door_w, door_top, y0 = 1.08, 2.3, 0.2
    depth = hall_depth(door_w, wall, info["footprint"][2])
    hx = fx - 0.2
    back = -fz + 0.25
    body_front = 1.4
    eave = 4.7
    p.gbox((2 * fx, y0, 2 * fz), (0, y0 / 2, 0), K.STONE)
    # main house
    p.gbox((2 * hx, eave - y0, body_front - back), (0, (eave + y0) / 2, (body_front + back) / 2), WHITE_BRICK)
    for y in (0.6, 2.55):
        p.gbox((2 * hx + 0.04, 0.1, 0.04), (0, y, body_front + 0.02), K.STONE)
    # the entrance (vestibule) projecting to the door wall
    vx = door_w / 2 + 0.4
    hall_back = hall(p, door_x, door_w, door_top, wall, depth, y0)
    for s in (-1, 1):
        p.gbox((vx - door_w / 2 - 0.02, 3.2 - y0, wall - body_front),
               (door_x + s * (door_w / 2 + 0.02 + (vx - door_w / 2 - 0.02) / 2), (3.2 + y0) / 2, (wall + body_front) / 2),
               WHITE_BRICK)
    p.gbox((2 * vx, 3.2 - door_top - 0.6, 0.25), (door_x, (3.2 + door_top + 0.6) / 2, wall - 0.125), WHITE_BRICK)
    p.gbox((2 * vx, 0.2, wall - body_front), (door_x, 3.3, (wall + body_front) / 2), K.STONE)
    # fanlight over the door (Glow), its wall piece round it
    half_disc(p, door_x, door_top + 0.14, door_w / 2 + 0.08, wall + 0.02, 0.04, K.CREAM)
    fanlight(p, door_x, door_top + 0.16, door_w / 2 - 0.02, wall + 0.03)
    for a in (-50, 0, 50):
        r = math.radians(a)
        p.gbeam((door_x, door_top + 0.16, wall + 0.03),
                (door_x + (door_w / 2 - 0.04) * math.sin(r), door_top + 0.16 + (door_w / 2 - 0.04) * math.cos(r),
                 wall + 0.03), 0.02, K.CREAM, sides=3)
    door_frame(p, door_x, door_w, door_top, wall, y0, K.CREAM, depth=0.04)
    # four tall columns on bases, holding the pediment (clear of the doorway strip)
    col_z = wall - 0.2
    for x in (-hx + 0.3, -vx - 0.35, vx + 0.35, hx - 0.3):
        p.gbox((0.42, 0.2, 0.42), (x, y0 + 0.1, col_z), K.STONE)
        p.gcyl(0.16, 0.13, 3.6, (x, y0 + 0.2, col_z), K.CREAM, sides=10)
        p.gbox((0.4, 0.16, 0.4), (x, 4.08, col_z), K.CREAM)
    # entablature and pediment
    p.gbox((2 * hx + 0.1, 0.4, wall - body_front + 0.04), (0, 4.36, (wall + body_front) / 2 + 0.0), K.CREAM)
    p.gprism([(-hx - 0.05, 4.56), (hx + 0.05, 4.56), (0, 5.55)], wall - body_front + 0.02, wall + 0.02, K.CREAM)
    # the tympanum is set back 6 cm inside the pediment's frame, the round sign in it
    p.gprism([(-hx + 0.3, 4.62), (hx - 0.3, 4.62), (0, 5.4)], 0.02, wall + 0.025, K.WHITE)
    p.gcyl(0.36, 0.36, 0.01, (0, 5.0, wall + 0.026), K.GOLD, sides=12, axis="south")
    p.gcyl(0.32, 0.32, 0.01, (0, 5.0, wall + 0.03), K.CREAM, sides=12, axis="south")
    for s in (-1, 1):
        half_disc(p, s * 0.085, 5.04, 0.095, wall + 0.04, 0.005, K.MAPLE, n=6)
    p.gprism([(-0.18, 5.04), (0.18, 5.04), (0, 4.8)], 0.005, wall + 0.04, K.MAPLE)
    p.gprism([(0.02, 5.1), (0.12, 5.26), (0.22, 5.3), (0.14, 5.14)], 0.005, wall + 0.042, K.LEAF_GREEN)
    # windows with black shutters on the main front (either side of the portico)
    for x in (-hx + 0.75, hx - 0.75):
        for y in (1.55, 3.55):
            window(p, x, y, 0.65, 1.2, body_front, frame=K.CREAM)
            for s in (-1, 1):
                p.gbox((0.3, 1.28, 0.05), (x + s * 0.5, y, body_front + 0.04), SHUTTER_BLACK)
    for sgn in (-1, 1):
        for z in (-1.3, 0.3):
            for y in (1.55, 3.55):
                side_window(p, sgn * hx, y, z, 0.6, 1.1, sgn)
    # hipped roof with a cornice and a cupola with a gold leaf weathervane
    p.gbox((2 * hx + 0.2, 0.18, body_front - back + 0.2), (0, eave + 0.04, (body_front + back) / 2), K.CREAM)
    p.groof(-hx - 0.18, hx + 0.18, body_front + 0.25, back - 0.2, eave + 0.13, 5.85, ROOF_SLATE, hip=1.8)
    p.gbox((0.7, 0.55, 0.7), (0, 5.85, (body_front + back) / 2), K.WHITE)
    p.gbox((0.3, 0.32, 0.02), (0.0, 5.9, (body_front + back) / 2 + 0.36), K.GOLD, glow=True)
    p.gcyl(0.55, 0.0, 0.35, (0, 6.12, (body_front + back) / 2), ROOF_SLATE, sides=4)
    p.gcyl(0.015, 0.015, 0.2, (0, 6.45, (body_front + back) / 2), K.GOLD, sides=4)
    p.gprism([(-0.12, 6.56), (0.0, 6.62), (0.16, 6.56), (0.0, 6.5)], 0.01, (body_front + back) / 2, K.GOLD)
    # two chimneys on the hips
    for sgn in (-1, 1):
        p.gbox((0.45, 1.2, 0.45), (sgn * (hx - 0.6), 5.3, back + 0.8), WHITE_BRICK)
        p.gbox((0.55, 0.1, 0.55), (sgn * (hx - 0.6), 5.92, back + 0.8), K.SOOT)
    # front steps (one step, the full portico width minus the doorway strip is flat)
    p.gbox((2 * hx, 0.1, 0.2), (0, y0 - 0.05, fz - 0.1), K.STONE_DARK)
    # the "Medical Center" board over the entrance on the entablature
    p.gbox((2.4, 0.26, 0.02), (0, 4.36, wall + 0.03), K.TEAL)
    p.gtext("Medical Center", 0.14, (0, 4.36, wall + 0.043), K.CREAM)
    body = p.finish()
    leaf = door_leaf("Door", door_w, door_top - y0 - 0.02, K.TEAL, panels=[(door_w / 2, 0.5, door_w * 0.6, 0.6),
                                                                         (door_w / 2, 1.35, door_w * 0.6, 0.6)])
    return body, leaf, (door_x - door_w / 2, y0, wall - 0.08 - 0.06)


BUILD = {"shop": shop, "gym": gym, "home": inn, "medical": medical}


def export(body, leaf, hinge, out_dir, blend_dir, name):
    """The body, its lights as their own mesh (K.split_light: no shadow) and the door."""
    os.makedirs(out_dir, exist_ok=True)
    parts = K.split_light(body)
    leaf.location = K.g(*hinge)
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts + [leaf]:
        part.select_set(True)
    glb = os.path.join(out_dir, "outside.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_apply=False,
                              export_yup=True, export_materials="EXPORT", export_vertex_color="MATERIAL",
                              export_texcoords=False, export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(blend_dir, name + "-outside.blend"))


def main():
    a = K.piece_kit.args()
    os.makedirs(a.blend_dir, exist_ok=True)
    only = os.environ.get("HOLLOW_ONLY", "")
    over = []
    for name, build in BUILD.items():
        if only and name not in only.split(","):
            continue
        K.piece_kit.clear_scene()
        info = load_json(name)
        body, leaf, hinge = build(info)
        count = K.tris(body) + K.tris(leaf)
        size = body.dimensions
        out_dir = os.path.join(a.out, name)
        # measured before export() moves its lights to a node of their own: a halo must not reach out either
        xs = [v.co.x for v in body.data.vertices]
        zs = [-v.co.y for v in body.data.vertices]
        export(body, leaf, hinge, out_dir, a.blend_dir, name)
        info = dict(info)
        info["footprint"] = [info["footprint"][0], HEIGHTS[name], info["footprint"][2]]
        with open(os.path.join(out_dir, "building.json"), "w") as f:
            json.dump(info, f, indent=1)
            f.write("\n")
        fx, fz = info["footprint"][0] / 2, info["footprint"][2] / 2
        if min(xs) < -fx - 0.001 or max(xs) > fx + 0.001 or min(zs) < -fz - 0.001 or max(zs) > fz + 0.001:
            over.append("%s outside its footprint: x %.3f..%.3f z %.3f..%.3f" % (name, min(xs), max(xs), min(zs), max(zs)))
        print("BUILDING %s tris=%d size=%.2fx%.2fx%.2f door=%.2f" % (name, count, size.x, size.y, size.z,
                                                                     leaf.dimensions.x))
        if count > BUDGETS[name]:
            over.append("%s %d > %d" % (name, count, BUDGETS[name]))
    if over:
        print("OVER BUDGET: " + "; ".join(over))
        sys.exit(1)


main()
