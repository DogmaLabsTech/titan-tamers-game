"""Builds Cinder Hollow's landmarks in headless Blender.

Run from the repo root, Blender 4.2 or newer (made with 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/story/places/cinder-hollow/blender/build_landmarks.py -- \
      --out assets/story/places/cinder-hollow/landmarks --blend-dir <scratch folder>

Origins at the foot, middle of the footprint; fronts face south (+z in Godot). Moving parts are
their own GLB or objects so the place can turn them: carousel-ride (the mounts and poles: its own GLB,
turned about y by the kit's "spin"). The clock tower, the depot and the Star Dome are build_marks.py's.
Lit windows, bulbs and furnace glow are on the "Glow" material.
"""

import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hollow_kit as K  # noqa: E402
from hollow_kit import hexc  # noqa: E402

import build_trees as leaves  # noqa: E402  (scripts/story/blender: hollow_kit puts it on the path)


def arch_window(p, x, y, z, w, h, frame=K.CREAM, glass=None, glow=False, depth=0.05, light=(K.LAMP, K.LAMP_DEEP)):
    """A tall window with a half-round top, facing south, its sill at height y, on wall face z. `glow`: lit at
    night in `light`'s colours (foot, top), a "Beam" a hair before the glass: a "Glow" pane that big would be a
    white block (hollow_kit.py, FIRE_HOT)."""
    p.gbox((w + 0.12, h + 0.1, depth), (x, y + h / 2, z + depth / 2), frame)
    p.gcyl(w / 2 + 0.06, w / 2 + 0.06, depth, (x, y + h, z), frame, sides=10, axis="south")
    low, high = (glass, glass) if glass is not None else (K.PANE_LOW, K.PANE_TOP)
    front = z + depth + 0.004
    p.gpane((x, y + h / 2, front), (w / 2, 0, 0), (0, h / 2, 0), low, high)
    p.garch((x, y + h, front), w / 2, high)
    if glow:
        for k in (1, 2):  # two layers: one "Beam" alone is dimmer than a lit window
            p.gpane((x, y + h / 2, front + 0.003 * k), (w / 2, 0, 0), (0, h / 2, 0), light[0], light[1], glow="Beam")
            p.garch((x, y + h, front + 0.003 * k), w / 2, light[1], glow="Beam")
    if w >= 0.7:  # iron bars
        p.gbox((0.04, h + w / 2 - 0.02, 0.02), (x, y + (h + w / 2) / 2, front + 0.012), K.IRON)
        for k in (0.5, 1.0):
            p.gbox((w, 0.04, 0.02), (x, y + h * k, front + 0.012), K.IRON)


def carousel(name):
    """The carousel pavilion (static part): a round limestone deck, a striped canopy on an iron
    crown, gold finial, ember bulbs round the rim, a mirror band and an organ box. 5.6 m across."""
    p = K.KPiece(name)
    p.gcyl(2.8, 2.8, 0.3, (0, 0, 0), K.STONE, sides=24)
    p.gcyl(2.6, 2.6, 0.04, (0, 0.3, 0), K.WOOD_LIGHT, sides=24)
    p.gcyl(0.45, 0.45, 3.2, (0, 0.3, 0), K.CREAM, sides=12)
    # mirror band round the centre post
    p.gcyl(0.62, 0.62, 0.7, (0, 2.6, 0), K.GOLD, sides=12)
    for i in range(12):
        a = i * 2 * math.pi / 12
        p.gbox((0.25, 0.5, 0.02), (0.63 * math.cos(a), 2.95, 0.63 * math.sin(a)), hexc("C8D8DC"),
               turn_deg=-math.degrees(a) + 90)
    # outer posts (iron) holding the canopy
    for i in range(12):
        a = i * 2 * math.pi / 12 + math.pi / 12
        p.gcyl(0.06, 0.06, 3.1, (2.55 * math.cos(a), 0.3, 2.55 * math.sin(a)), K.IRON, sides=6)
    # rim band with bulbs
    p.gcyl(2.85, 2.85, 0.4, (0, 3.35, 0), K.MAPLE, sides=24)
    p.gcyl(2.9, 2.9, 0.08, (0, 3.75, 0), K.GOLD, sides=24)
    for i in range(24):
        a = i * 2 * math.pi / 24
        col = K.MAPLE if i % 2 else K.CREAM
        p.gbox((0.75, 0.3, 0.03), (2.88 * math.cos(a), 3.2, 2.88 * math.sin(a)), col, turn_deg=-math.degrees(a) + 90)
        p.gcyl(0.05, 0.0, 0.1, (2.92 * math.cos(a), 3.48, 2.92 * math.sin(a)), K.EMBER, sides=4, glow="ember")
    # striped cone roof
    for i in range(16):
        a0 = i * 2 * math.pi / 16
        a1 = (i + 1) * 2 * math.pi / 16
        col = K.MAPLE if i % 2 else K.CREAM
        bm = K.bmesh.new()
        v = [bm.verts.new(K.g(2.95 * math.cos(a0), 3.82, 2.95 * math.sin(a0))),
             bm.verts.new(K.g(2.95 * math.cos(a1), 3.82, 2.95 * math.sin(a1))),
             bm.verts.new(K.g(0.0, 5.0, 0.0))]
        bm.faces.new(v)
        p.add_two_tone(bm, col, col, 0, 1)
    p.gcyl(0.35, 0.2, 0.3, (0, 4.9, 0), K.GOLD, sides=8)
    p.gball(0.16, (0, 5.3, 0), K.GOLD, detail=1)
    p.gcyl(0.03, 0.0, 0.35, (0, 5.4, 0), K.GOLD, sides=4)
    # pennant on the top
    p.gprism([(0.0, 5.6), (0.0, 5.75), (0.35, 5.67)], 0.01, 0.0, K.MAPLE)
    # organ box (west of the post, facing out)
    p.gbox((0.6, 0.7, 0.4), (-0.75, 0.65, 0.0), K.MAPLE, turn_deg=90)
    for k in range(5):
        p.gcyl(0.04, 0.04, 0.25 + 0.06 * k, (-0.95, 1.0, -0.16 + k * 0.08), K.BRASS, sides=5)
    # two steps up at the east gap and south
    for a in (0.0, math.pi / 2):
        p.gbox((1.0, 0.15, 0.5), (3.0 * math.cos(a), 0.075, 3.0 * math.sin(a)), K.STONE_DARK,
               turn_deg=-math.degrees(a) + 90)
    return p.finish()


def titan_mount(p, x, z, y, kind, face_deg):
    """A tiny carved titan mount on a brass pole: kind 0 Cinderpup (ember pup), 1 Bubbo (teal
    blob), 2 Gustling (cream bird)."""
    p.gcyl(0.03, 0.03, 2.9, (x, 0.34, z), K.BRASS, sides=5)
    body = [K.EMBER, K.TEAL, K.CREAM][kind]
    accent = [K.MAPLE, hexc("8ED0D8"), K.GOLD][kind]
    p.gball(0.28, (x, y, z), body, detail=1, stretch=(1.0, 1.5) if face_deg % 180 == 0 else (1.5, 1.0), squash=0.8)
    hx = x + 0.32 * math.sin(math.radians(face_deg))
    hz = z + 0.32 * math.cos(math.radians(face_deg))
    p.gball(0.18, (hx, y + 0.25, hz), body, detail=1)
    if kind == 0:
        p.gcyl(0.06, 0.0, 0.16, (hx - 0.08, y + 0.38, hz), accent, sides=4)
        p.gcyl(0.06, 0.0, 0.16, (hx + 0.08, y + 0.38, hz), accent, sides=4)
    elif kind == 1:
        p.gball(0.08, (hx, y + 0.45, hz), accent, detail=0)
    else:
        p.gbox((0.5, 0.05, 0.2), (x, y + 0.1, z), accent)
    p.gbox((0.3, 0.05, 0.25), (x, y + 0.22, z), K.MAPLE)  # saddle


def carousel_ride(name):
    """The turning part: six titan mounts on brass poles round the post (turns about y at the
    carousel's middle; each mount bobs)."""
    p = K.KPiece(name)
    for i in range(6):
        a = i * 2 * math.pi / 6
        x, z = 1.75 * math.cos(a), 1.75 * math.sin(a)
        face = -math.degrees(a) + 180
        titan_mount(p, x, z, 1.05 + 0.25 * (i % 2), i % 3, face)
    p.gcyl(2.05, 2.05, 0.04, (0, 0.34, 0), K.WOOD, sides=20)
    return p.finish()


def platform(name):
    """The depot platform outside the wall: planks on a stone edge, iron posts, a teal canopy, a
    bench, a lamp and a buffer stop. 8.0 x 1.2 m, canopy 3.2 m."""
    p = K.KPiece(name)
    p.gbox((8.0, 0.5, 1.2), (0, 0.25, 0), K.STONE_DARK)
    p.gbox((8.0, 0.06, 1.2), (0, 0.53, 0), K.WOOD)
    p.gbox((8.0, 0.04, 0.12), (0, 0.55, 0.55), K.GOLD)
    for x in (-3.5, -1.2, 1.2, 3.5):
        p.gcyl(0.06, 0.06, 2.6, (x, 0.56, -0.3), K.IRON, sides=6)
    p.gbox((8.4, 0.1, 1.8), (0, 3.2, 0), K.TEAL, tilt=K.Matrix.Rotation(math.radians(6), 4, "X"))
    for k in range(18):
        p.gbox((0.2, 0.18, 0.04), (-4.1 + k * 0.48, 3.05, 0.92), K.CREAM if k % 2 else K.TEAL)
    p.gbox((1.4, 0.08, 0.4), (-2.3, 1.0, -0.3), K.WOOD_LIGHT)
    p.gbox((1.4, 0.4, 0.05), (-2.3, 1.25, -0.5), K.WOOD_LIGHT)
    p.gcyl(0.05, 0.05, 1.8, (2.3, 0.56, 0.2), K.IRON, sides=6)
    p.gball(0.14, (2.3, 2.5, 0.2), K.GOLD, glow=True)
    p.gbox((0.3, 0.6, 1.0), (-4.15, 0.8, 0), hexc("8A2A1E"))
    return p.finish()


def engine(name):
    """A little steam engine and tender along x (engine east), 7.0 m, 3.0 m tall."""
    p = K.KPiece(name)
    # engine
    p.gcyl(0.6, 0.6, 3.0, (-0.6, 1.5, 0), K.IRON, sides=12, axis="x")
    p.gcyl(0.62, 0.62, 0.1, (2.3, 1.5, 0), K.BRASS, sides=12, axis="x")
    p.gbox((1.5, 1.6, 1.5), (-1.2, 1.9, 0), K.IRON)
    p.gbox((1.7, 0.12, 1.7), (-1.2, 2.75, 0), K.SOOT)
    for z in (0.76, -0.76):
        p.gbox((0.6, 0.5, 0.02), (-1.2, 2.2, z), K.GOLD, glow=True)
    p.gcyl(0.2, 0.32, 0.9, (1.8, 2.0, 0), K.IRON, sides=10)
    p.gcyl(0.35, 0.35, 0.12, (1.8, 2.9, 0), K.SOOT, sides=10)
    p.gball(0.28, (0.6, 2.15, 0), K.BRASS, detail=1, squash=0.8)
    p.gcyl(0.07, 0.07, 0.25, (0.0, 2.1, 0), K.BRASS, sides=6)
    p.gcyl(0.12, 0.08, 0.15, (0.0, 2.35, 0), K.BRASS, sides=6)  # bell
    p.gbox((4.4, 0.25, 1.4), (0.2, 0.85, 0), hexc("6A2A22"))
    for x in (-1.3, 0.0, 1.3):
        for z in (0.72, -0.78):
            p.gcyl(0.5 if x < 1 else 0.38, 0.5 if x < 1 else 0.38, 0.06, (x, 0.5 if x < 1 else 0.38, z),
                   hexc("8A2A1E"), sides=12, axis="south")
    p.gbeam((-1.3, 0.5, 0.79), (1.3, 0.45, 0.79), 0.06, K.IRON_LIGHT, sides=4)
    # cow-catcher
    p.gcyl(0.62, 0.04, 0.7, (2.3, 0.42, 0), K.MAPLE, sides=4, axis="x")
    p.gcyl(0.15, 0.15, 0.12, (2.32, 1.85, 0), K.GOLD, sides=8, axis="x", glow=True)
    # tender
    p.gbox((2.2, 1.3, 1.5), (-3.1, 1.2, 0), K.IRON)
    p.gbox((2.0, 0.3, 1.3), (-3.1, 1.95, 0), K.COAL)
    p.gbox((2.3, 0.1, 1.55), (-3.1, 1.6, 0), K.BRASS)
    for x in (-3.8, -2.4):
        for z in (0.72, -0.78):
            p.gcyl(0.35, 0.35, 0.06, (x, 0.35, z), hexc("8A2A1E"), sides=10, axis="south")
    return p.finish()


def rails(name):
    """4 m of track along x: two iron rails on soot sleepers on grey ballast."""
    p = K.KPiece(name)
    p.gbox((4.0, 0.12, 2.0), (0, 0.06, 0), hexc("7A7570"))
    for k in range(7):
        p.gbox((0.22, 0.08, 1.8), (-1.72 + k * 0.57, 0.16, 0), K.SOOT)
    for z in (-0.55, 0.55):
        p.gbox((4.0, 0.1, 0.08), (0, 0.25, z), K.IRON_LIGHT)
    return p.finish()


def signal_post(name):
    p = K.KPiece(name)
    p.gcyl(0.08, 0.06, 3.4, (0, 0, 0), K.IRON, sides=6)
    p.gbox((0.9, 0.18, 0.05), (0.4, 3.0, 0), K.MAPLE)
    p.gbox((0.15, 0.18, 0.06), (0.75, 3.0, 0.005), K.CREAM)
    p.gcyl(0.08, 0.08, 0.08, (0, 3.25, 0.04), K.EMBER, sides=8, axis="south", glow="ember")
    p.gbox((0.6, 0.6, 0.6), (0, 0.3, 0), hexc("7A7570"))
    return p.finish()


def embers(p, x, y, z, seed=0, count=7, rise=1.6):
    """Sparks drifting up from a stack's or chimney's lip at (x, y, z): small Glow bits in ember and gold,
    thinning as they rise (Cinder Hollow's night is embers)."""
    rng = random.Random(seed)
    for k in range(count):
        t = (k + rng.random()) / count
        r = 0.08 + 0.35 * t
        a = rng.uniform(0.0, 2 * math.pi)
        p.gball(0.06 * (1.0 - 0.6 * t), (x + r * math.cos(a), y + 0.15 + rise * t, z + r * math.sin(a)),
                K.EMBER if k % 2 else K.GOLD, detail=0, glow="ember")


def mill(name):
    """The Mill Works: a long red-brick works with arched windows that glow at dusk, a bell cupola,
    a water wheel on a race (west end), and two soot-brick smokestacks with iron bands and a light
    band near the top. 11 x 6 m, walls 6 m, stacks 14 m. Origin at the works' middle; the stacks
    stand behind it at x -3.5 and +3.5, z -4.5."""
    p = K.KPiece(name)
    w, d, h = 11.0, 6.0, 6.0
    p.gbox((w + 0.3, 0.5, d + 0.3), (0, 0.25, 0), K.STONE_DARK)
    p.gbox((w, h - 0.5, d), (0, 0.5 + (h - 0.5) / 2, 0), K.BRICK)
    p.gbox((w + 0.1, 0.25, d + 0.1), (0, h, 0), K.SOOT)
    p.gbox((w + 0.04, 0.12, d + 0.04), (0, 3.2, 0), K.BRICK_DARK)
    for x in (-4.2, -2.8, -1.4, 0.0, 1.4, 2.8, 4.2):
        # the furnace (west, fx below) and the sliding door (east, x 2.0) stand where four of them would be
        if min(abs(x + 2.1), abs(x - 2.0)) > 1.0:
            arch_window(p, x, 1.0, d / 2, 0.8, 1.4, frame=K.STONE, glow=True, light=(K.FIRE_HOT, K.FIRE))
        arch_window(p, x, 3.7, d / 2, 0.7, 1.2, frame=K.STONE, glow=(int(x * 10) % 28 == 0),
                    light=(K.FIRE, K.FIRE_DEEP))
    # pilasters
    for x in (-5.5, -3.5, -2.1, -0.7, 0.7, 2.1, 3.5, 5.5):
        p.gbox((0.3, h - 0.5, 0.15), (x, 0.5 + (h - 0.5) / 2, d / 2 + 0.07), K.BRICK_DARK)
    # sawtooth-ish roof: three low ridges
    for k in range(3):
        x0 = -w / 2 + k * w / 3
        p.groof(x0, x0 + w / 3, d / 2 + 0.2, -d / 2 - 0.2, h + 0.1, h + 1.2, hexc("4A3A36"))
    # bell cupola
    p.gbox((1.0, 1.0, 1.0), (0, h + 1.6, 0), K.CREAM)
    p.gcyl(0.2, 0.1, 0.3, (0, h + 1.4, 0.0), K.BRASS, sides=8)
    p.gcyl(0.8, 0.0, 0.8, (0, h + 2.1, 0), K.COPPER, sides=4)
    # big sliding door
    p.gbox((2.0, 2.6, 0.08), (2.0, 1.8, d / 2 + 0.05), K.IRON)
    p.gbox((2.0, 0.1, 0.09), (2.0, 1.8, d / 2 + 0.06), K.IRON_LIGHT)
    # ivy card on the west front
    ivy = random.Random(3)
    for k in range(13):
        up = 0.5 + 0.34 * k
        p.gball(ivy.uniform(0.24, 0.42), (-5.35 + ivy.uniform(0.0, 0.75) * (1.0 - k / 16.0), up, d / 2 + 0.1),
                K.mix(hexc("4A5A26"), hexc("8A3A1E"), ivy.random() * 0.7), detail=0, stretch=(1.0, 0.45), wobble=0.2,
                seed=ivy.randrange(999))
    # water wheel on its race (west end)
    p.gbox((1.0, 0.6, d), (-w / 2 - 0.6, 0.3, 0), K.STONE_DARK)
    p.gbox((0.8, 0.05, d), (-w / 2 - 0.6, 0.55, 0), K.TEAL)
    p.gcyl(1.6, 1.6, 0.5, (-w / 2 - 0.85, 1.9, 0.5), K.WOOD_DARK, sides=14, axis="x")
    p.gcyl(1.35, 1.35, 0.52, (-w / 2 - 0.86, 1.9, 0.5), K.WOOD, sides=14, axis="x")
    p.gcyl(0.25, 0.25, 0.6, (-w / 2 - 0.9, 1.9, 0.5), K.IRON, sides=8, axis="x")
    # the two stacks: 8 sides, iron bands, a lighter band near the top, glowing lip
    for sx in (-3.5, 3.5):
        base = (sx, 0, -4.5)
        p.gbox((1.8, 1.4, 1.8), (sx, 0.7, -4.5), K.STONE_DARK)
        p.gcyl(0.75, 0.5, 12.6, (sx, 1.4, -4.5), K.SOOT, sides=8)
        for y in (4.0, 8.0, 11.0):
            r = 0.75 - 0.25 * (y - 1.4) / 12.6
            p.gcyl(r + 0.04, r + 0.04, 0.18, (sx, y, -4.5), K.IRON, sides=8)
        p.gcyl(0.56, 0.54, 0.6, (sx, 12.4, -4.5), K.BRICK_LIGHT, sides=8)
        p.gcyl(0.6, 0.6, 0.25, (sx, 13.8, -4.5), K.IRON, sides=8)
        p.gcyl(0.45, 0.45, 0.05, (sx, 14.02, -4.5), K.EMBER, sides=8, glow="ember")
        embers(p, sx, 14.1, -4.5, seed=int(sx * 10))
        # the fire below lights the stack's head, its smoke and the sky round it
        p.halo((sx, 14.2, -4.0), 3.6, K.FIRE)
        p.halo((sx, 14.3, -3.9), 1.3, K.FIRE_HOT)
        p.gfan((sx, 15.6, -4.5), (1.3, 0, 0), (0, 3.4, 0), K.FIRE, sides=10)
    # the open furnace by the sliding door: firebricks round a mouth full of fire, its light on the wall
    fx = -2.1
    p.gbox((2.0, 2.3, 0.5), (fx, 1.15, d / 2 + 0.2), K.STONE_DARK)
    p.gcyl(1.0, 1.0, 0.5, (fx, 2.1, d / 2 - 0.05), K.STONE_DARK, sides=12, axis="south")
    p.gbox((1.3, 1.5, 0.04), (fx, 0.95, d / 2 + 0.45), K.COAL)
    p.garch((fx, 1.7, d / 2 + 0.472), 0.65, K.COAL)
    for k in range(5):  # live coals on the sill
        p.gball(0.13, (fx - 0.46 + k * 0.23, 0.3, d / 2 + 0.5), K.EMBER if k % 2 else K.OAK, detail=0)
    for k in (1, 2):
        p.gpane((fx, 0.95, d / 2 + 0.476 + 0.004 * k), (0.65, 0, 0), (0, 0.75, 0), K.FIRE_HOT, K.FIRE, glow="Beam")
        p.garch((fx, 1.7, d / 2 + 0.476 + 0.004 * k), 0.65, K.FIRE, glow="Beam")
    p.gfan((fx, 0.7, d / 2 + 0.49), (0.55, 0, 0), (0, 0.75, 0), K.FIRE_HOT, sides=10)
    p.gfan((fx, 1.3, d / 2 + 0.6), (2.4, 0, 0), (0, 1.3, 0), K.FIRE_DEEP, sides=14)
    # the name board on the front over the door
    p.gbox((3.0, 0.5, 0.06), (0, 5.45, d / 2 + 0.18), K.CREAM)
    p.gtext("Mill Works", 0.28, (0, 5.45, d / 2 + 0.213), K.BRICK_DARK)
    return p.finish()


def fire_tower(name):
    """The fire tower on the crest: four iron lattice legs, zigzag stairs, a small cab with windows
    (Glow at night) and a red roof with a flag. 3 x 3 m, 12 m."""
    p = K.KPiece(name)
    top = 9.6
    for sx in (-1, 1):
        for sz in (-1, 1):
            p.gbeam((sx * 1.5, 0, sz * 1.5), (sx * 0.9, top, sz * 0.9), 0.14, K.IRON, sides=4)
            p.gbox((0.5, 0.3, 0.5), (sx * 1.5, 0.15, sz * 1.5), K.STONE)
    for k in range(5):
        y0 = k * top / 5
        y1 = (k + 1) * top / 5
        r0 = 1.5 - 0.6 * y0 / top
        r1 = 1.5 - 0.6 * y1 / top
        for sx in (-1, 1):
            p.gbeam((sx * r0, y0 + 0.2, -r0), (sx * r1, y1, r1), 0.06, K.IRON, sides=3)
            p.gbeam((-r0, y0 + 0.2, sx * r0), (r1, y1, sx * r1), 0.06, K.IRON, sides=3)
        p.gbox((2 * r1, 0.06, 0.06), (0, y1, r1), K.IRON)
        p.gbox((2 * r1, 0.06, 0.06), (0, y1, -r1), K.IRON)
        # zigzag stair flight inside
        s = 1 if k % 2 == 0 else -1
        p.gbeam((-s * 0.6, y0 + 0.1, 0.2), (s * 0.6, y1, 0.2), 0.35, K.WOOD_DARK, sides=4)
    p.gbox((2.4, 0.15, 2.4), (0, top, 0), K.WOOD_DARK)
    p.gbox((2.2, 0.9, 2.2), (0, top + 0.6, 0), K.CREAM)
    for i in range(4):
        a = i * 90
        dx, dz = math.sin(math.radians(a)), math.cos(math.radians(a))
        p.gbox((1.8 if i % 2 == 0 else 0.04, 0.7, 0.04 if i % 2 == 0 else 1.8),
               (1.11 * dx, top + 1.35, 1.11 * dz), K.PANE_TOP)
        p.gpane((1.135 * dx, top + 1.35, 1.135 * dz), (0.9 * dz, 0, -0.9 * dx), (0, 0.35, 0), K.LAMP, K.LAMP_DEEP,
                glow="Beam")
    for x in (-1.1, 1.1):
        for z in (-1.1, 1.1):
            p.gbox((0.1, 0.8, 0.1), (x, top + 1.45, z), K.IRON)
    p.gcyl(1.9, 0.0, 1.1, (0, top + 1.85, 0), K.MAPLE, sides=4)
    p.gcyl(0.03, 0.03, 0.9, (0, top + 2.9, 0), K.IRON, sides=4)
    p.gprism([(0.0, top + 3.4), (0.0, top + 3.75), (0.55, top + 3.58)], 0.01, 0.0, K.GOLD)
    return p.finish()


def wolf_watch(name):
    """The Wolf Watch deck on its rocks: weathered planks, an iron rail, a little roof shelter, a
    paw-print board and a brass scope on a post. 4 x 3 m, deck at 1.2 m. Front (the view) faces +z."""
    p = K.KPiece(name)
    p.gball(1.8, (0, 0, 0), K.ROCK, detail=1, squash=0.6, wobble=0.15, seed=7, floor=0.0, stretch=(1.2, 0.9))
    for x in (-1.8, 1.8):
        for z in (-1.3, 1.3):
            p.gcyl(0.1, 0.1, 1.2, (x, 0, z), K.WOOD_DARK, sides=6)
    p.gbox((4.0, 0.12, 3.0), (0, 1.2, 0), hexc("8C7A66"))
    for k in range(10):
        p.gbox((0.02, 0.01, 3.0), (-1.8 + k * 0.4, 1.265, 0), K.WOOD_DARK)
    for (w, d, x, z) in ((4.0, 0.06, 0, 1.47), (0.06, 3.0, -1.97, 0), (0.06, 3.0, 1.97, 0)):
        p.gbox((w, 0.06, d), (x, 2.1, z), K.IRON)
        p.gbox((w, 0.04, d), (x, 1.65, z), K.IRON)
    for x in (-1.95, -0.65, 0.65, 1.95):
        p.gbox((0.06, 0.9, 0.06), (x, 1.7, 1.47), K.IRON)
    # shelter at the back
    for x in (-1.8, -0.2):
        for z in (-1.4, -0.4):
            p.gbox((0.1, 1.9, 0.1), (x, 2.2, z), K.WOOD_DARK)
    p.groof(-2.1, 0.1, -0.1, -1.7, 3.1, 3.6, hexc("5A4A3A"))
    # scope on a post
    p.gcyl(0.05, 0.05, 1.0, (1.2, 1.26, 1.1), K.IRON, sides=6)
    p.gcyl(0.08, 0.1, 0.45, (1.2, 2.3, 0.9), K.BRASS, sides=8, axis="south")
    # the name board with paw prints
    p.gbox((0.9, 0.6, 0.05), (-0.9, 2.3, 1.5), K.WOOD_LIGHT)
    p.gtext("Wolf Watch", 0.1, (-0.9, 2.5, 1.528), K.SOOT)
    for i, (x, y) in enumerate(((-1.15, 2.25), (-1.0, 2.4), (-0.85, 2.4), (-0.7, 2.25))):
        p.gcyl(0.04, 0.04, 0.01, (x, y, 1.53), K.WOOD_DARK, sides=6, axis="south")
    p.gcyl(0.09, 0.09, 0.01, (-0.92, 2.15, 1.53), K.WOOD_DARK, sides=8, axis="south")
    # steps down at the back-east
    for k in range(4):
        p.gbox((0.9, 0.08, 0.35), (2.45, 1.05 - k * 0.3, -0.6 + k * 0.32), K.WOOD)
    return p.finish()


def footbridge(name):
    """A limestone arch footbridge over the creek; it runs along z (the trail), 3.4 m wide (x) by
    4.0 m long, parapets 1.0 m. Keystone, lichen, a date stone."""
    p = K.KPiece(name)
    n = 8
    for k in range(n):
        z0 = -2.0 + 4.0 * k / n
        z1 = -2.0 + 4.0 * (k + 1) / n
        zm = (z0 + z1) / 2
        y = 0.35 * math.cos(zm / 2.0 * math.pi / 2)
        p.gbox((2.6, 0.18, z1 - z0 + 0.02), (0, y, zm), K.STONE)
        for sx in (-1.45, 1.45):
            p.gbox((0.3, 0.7, z1 - z0 + 0.02), (sx, y + 0.35, zm), K.STONE if k % 2 else K.STONE_DARK)
    # arch faces
    p.gbox((3.2, 0.5, 0.25), (0, -0.15, 0), K.STONE_DARK)  # pier under the arch (in the water)
    p.gbox((0.35, 0.35, 0.12), (1.45, 0.95, 0.0), K.STONE_DARK)  # date stone on the parapet
    for z in (-1.6, 0.4, 1.4):
        p.gball(0.18, (-1.45, 0.75, z), K.MOSS, detail=0, squash=0.4)
    return p.finish()


def cinderpup_statue(name):
    """The bronze Cinderpup on a limestone plinth with a plaque and flowers. 1.2 x 1.2 m, 2.2 m."""
    p = K.KPiece(name)
    bronze = hexc("8C5A2E")
    p.gbox((1.2, 0.25, 1.2), (0, 0.125, 0), K.STONE_DARK, bevel=0.03)
    p.gbox((0.9, 0.9, 0.9), (0, 0.7, 0), K.STONE)
    p.gbox((1.0, 0.1, 1.0), (0, 1.2, 0), K.STONE_DARK)
    p.gbox((0.5, 0.25, 0.03), (0, 0.75, 0.46), K.BRASS)
    # the pup: sitting, head up, flame tail
    p.gball(0.32, (0, 1.55, -0.05), bronze, detail=1, squash=1.1, stretch=(0.9, 1.0))
    p.gball(0.25, (0, 2.0, 0.1), bronze, detail=1)
    p.gball(0.1, (0, 1.95, 0.33), hexc("D8A060"), detail=0)  # the worn shiny nose
    for x in (-0.13, 0.13):
        p.gcyl(0.08, 0.0, 0.22, (x, 2.15, 0.05), bronze, sides=4)
        p.gcyl(0.07, 0.07, 0.3, (x, 1.25, 0.18), bronze, sides=6)
    p.gcyl(0.12, 0.0, 0.5, (0, 1.4, -0.4), bronze, sides=5)
    for i, x in enumerate((-0.35, -0.15, 0.25, 0.4)):
        p.gball(0.07, (x, 0.3, 0.6), [K.MAPLE, K.GOLD, hexc("F2E6F0"), K.OAK][i], detail=0)
    return p.finish()


def town_wall(name):
    """A 2 m piece of the town wall: a 0.7 m limestone base with a moss line, black iron railings on
    top to 1.4 m, a stone post with a round cap at its west end (pieces join end to end). Budget 80."""
    p = K.KPiece(name)
    p.gbox((2.0, 0.7, 0.4), (0, 0.35, 0), K.STONE)
    p.gbox((0.5, 1.45, 0.5), (-1.0, 0.725, 0), K.STONE_DARK)
    p.gcyl(0.28, 0.0, 0.22, (-1.0, 1.45, 0), K.STONE, sides=4)
    p.gbox((1.5, 0.05, 0.05), (0.0, 1.35, 0), K.IRON)
    for k in range(3):
        p.gbox((0.04, 0.65, 0.04), (-0.4 + k * 0.45, 1.02, 0), K.IRON)
    return p.finish()


def flatboat(name):
    p = K.KPiece(name)
    p.gbox((5.0, 0.5, 2.0), (0, 0.25, 0), K.WOOD, bevel=0.06)
    p.gbox((4.8, 0.05, 1.8), (0, 0.5, 0), K.WOOD_LIGHT)
    p.gbox((1.8, 1.0, 1.4), (-0.8, 1.0, 0), K.WOOD_DARK)
    p.groof(-1.9, 0.3, 0.8, -0.8, 1.5, 1.85, K.WOOD)
    p.gbox((0.4, 0.3, 0.02), (-0.8, 1.1, 0.71), K.GOLD, glow=True)
    p.gbeam((2.0, 0.6, 0), (3.6, 0.2, 0.0), 0.08, K.WOOD_DARK)
    for (x, z) in ((1.2, 0.5), (1.6, -0.4)):
        p.gcyl(0.25, 0.25, 0.5, (x, 0.52, z), K.WOOD, sides=8)
    p.gcyl(0.2, 0.2, 0.1, (0.9, 0.52, -0.6), hexc("C9A870"), sides=8)
    return p.finish()



# ---------------------------------------------------------------- Ash Trail's own ground

## The trail's corners: place.gd's "wild_path" (tests/story/test_hollow_fixes.gd keeps them the same).
TRAIL_CORNERS = [(0.0, -16.0), (0.0, -22.0), (-3.0, -27.4), (2.8, -32.0), (-3.0, -39.2), (2.6, -44.2),
                 (-0.6, -49.4), (0.5, -54.0)]
CLAY_SHOULDER = hexc("4E3221")
LEAF_BROWN = hexc("6A4428")
LEAF_GOLD = hexc("B8862E")
LEAF_RUST = hexc("8E3A1E")
LITTER = [K.OAK, LEAF_RUST, LEAF_GOLD, LEAF_BROWN, LEAF_BROWN, CLAY_SHOULDER]


def _noise(x, z, seed=0.0):
    """A smooth made-up noise in -1..1 (sums of sines: no library, the same every build)."""
    return (math.sin(x * 1.7 + z * 0.9 + seed) * 0.5 + math.sin(x * 3.9 - z * 2.3 + seed * 2.1) * 0.3
            + math.sin(x * 7.3 + z * 6.1 + seed * 0.7) * 0.2)


def _shade(colour, k):
    return tuple(min(1.0, max(0.0, c * k)) for c in colour)


def trail(name):
    """What lies on Ash Trail, along TRAIL_CORNERS (place.gd's wild_path), its origin at the place's middle
    (place.gd puts it at (0, 0), unturned): roots across the trail, flat step stones where it turns and climbs,
    half-sunk log water bars, fallen leaves, and small mossy rocks and leaf piles along its edges. The red clay under
    them is the game's own painted path (earth_path.gdshader), its edge ragged with the grass that hangs over it."""
    p = K.KPiece(name)
    rng = random.Random(1218)
    dirs = []
    for (ax, az), (bx, bz) in zip(TRAIL_CORNERS, TRAIL_CORNERS[1:]):
        ln = math.hypot(bx - ax, bz - az)
        dirs.append(((bx - ax) / ln, (bz - az) / ln, ln))
    _trail_things(p, rng, dirs)
    return p.finish()


def _along(i, t, dirs):
    """The point `t` m along stretch i, and its direction and normal."""
    dx, dz, _ln = dirs[i]
    ax, az = TRAIL_CORNERS[i]
    return ax + dx * t, az + dz * t, dx, dz, -dz, dx


## A fallen leaf's outline (along, across), its stalk end first: lobed like an oak's or a maple's.
LEAF_SHAPES = (((-1.0, 0.0), (-0.45, 0.3), (0.1, 0.42), (0.55, 0.26), (1.0, 0.0), (0.5, -0.3), (0.05, -0.4), (-0.5, -0.26)),
               ((-0.9, 0.0), (-0.35, 0.72), (0.0, 0.34), (0.42, 0.74), (0.5, 0.24), (1.0, 0.0), (0.5, -0.24), (0.42, -0.74),
                (0.0, -0.34), (-0.35, -0.72)))


def _lay(p, bm, colour):
    """Adds a part that lies open on the ground, its faces kept the way they look: up (KPiece.add turns an open sheet's
    faces as it likes, and the game culls the ones turned down)."""
    me = K.bpy.data.meshes.new("part")
    bm.to_mesh(me)
    bm.free()
    attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    attr.data.foreach_set("color", [*colour, 1.0] * len(me.loops))
    ob = K.bpy.data.objects.new("part", me)
    K.bpy.context.collection.objects.link(ob)
    p.parts.append((ob, None))


def _leaf(p, x, y, z, size, ang, colour, shape=0):
    """One fallen leaf lying on the ground: a lobed outline, its tip and sides curled up a little."""
    import bmesh
    bm = bmesh.new()
    c, sn = math.cos(ang), math.sin(ang)
    outline = LEAF_SHAPES[shape]
    middle = bm.verts.new(K.g(x, y, z))
    rim = []
    for u, v in outline:
        px, pz = u * size, v * size * 0.8
        rim.append(bm.verts.new(K.g(x + px * c - pz * sn, y + size * 0.16 * abs(v) + size * 0.08 * max(u, 0.0), z + px * sn + pz * c)))
    for k in range(len(rim)):
        face = bm.faces.new((middle, rim[k], rim[(k + 1) % len(rim)]))
        face.normal_update()
        if face.normal.z < 0.0:
            face.normal_flip()
    _lay(p, bm, colour)


def _step_stone(p, x, z, long, wide, turn, colour, rng):
    """A flat stone pressed into the trail: a hewn outline of its own, a worn bevel, barely proud of the clay."""
    import bmesh
    bm = bmesh.new()
    sides = 9
    c, sn = math.cos(turn), math.sin(turn)
    rings = []
    wobble = [rng.uniform(0.86, 1.1) for _ in range(sides)]
    for grow, y in ((1.0, 0.012), (0.95, 0.05), (0.84, 0.062)):
        ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            # nearer a rounded box than an oval
            r = grow * wobble[k] / max(abs(math.cos(a)) ** 3 + abs(math.sin(a)) ** 3, 0.01) ** (1 / 3)
            px, pz = math.cos(a) * r * long / 2, math.sin(a) * r * wide / 2
            ring.append(bm.verts.new(K.g(x + px * c - pz * sn, y, z + px * sn + pz * c)))
        rings.append(ring)
    for low, high in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((low[k], low[(k + 1) % sides], high[(k + 1) % sides], high[k]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    if max(bm.faces, key=lambda f: f.calc_area()).normal.z < 0.0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bmesh.ops.triangulate(bm, faces=list(bm.faces))
    _lay(p, bm, colour)


def _trail_things(p, rng, dirs):
    """Roots, step stones, water bars, edge rocks and leaf piles on and by the trail."""
    root_col = hexc("5A3A24")
    # roots across the trail: they wander in from one side, thinning to nothing, and dip under the clay on the way
    for (i, t, lean) in ((0, 3.2, 0.5), (1, 2.0, -0.6), (1, 5.4, 0.4), (2, 4.6, -0.3), (3, 2.4, 0.5),
                         (3, 6.8, -0.4), (4, 3.6, 0.3), (5, 2.2, -0.5)):
        px, pz, dx, dz, nx, nz = _along(i, t, dirs)
        side = 1.0 if i % 2 else -1.0
        reach = rng.uniform(1.7, 2.6)
        prev = None
        steps = 11
        for k in range(steps + 1):
            f = k / steps
            s = side * (1.75 - reach * f)
            w = 0.2 * math.sin(f * 5.2 + i) + 0.07 * math.sin(f * 13.0 + t)
            thick = 0.085 * (1.0 - f) ** 0.7 + 0.012
            pt = (px + nx * s + dx * (lean * s * 0.35 + w), 0.022 + thick * 0.12 + 0.018 * math.sin(f * 7.0 + i), pz + nz * s + dz * (lean * s * 0.35 + w))
            if prev is not None:
                p.gbeam(prev, pt, thick, _shade(root_col, 0.9 + 0.25 * (k % 2)), sides=4)
            prev = pt
    # flat step stones where the trail turns and climbs (three across, just past each bend)
    for i in range(1, len(dirs)):
        for (t, s) in ((0.9, -0.6), (1.1, 0.55), (1.9, 0.0)):
            px, pz, dx, dz, nx, nz = _along(i, t, dirs)
            x, z = px + nx * s, pz + nz * s
            turn = math.atan2(nz, nx) + math.radians(rng.uniform(-16, 16))
            _step_stone(p, x, z, rng.uniform(0.56, 0.72), rng.uniform(0.38, 0.5), turn,
                        _shade(K.mix(K.ROCK_DARK, K.ROCK, rng.uniform(0.0, 0.6)), 0.8), rng)
    # half-sunk log water bars slanting across the long stretches
    for (i, t) in ((3, 4.4), (4, 5.0)):
        px, pz, dx, dz, nx, nz = _along(i, t, dirs)
        a = (px - nx * 1.35 - dx * 0.4, 0.05, pz - nz * 1.35 - dz * 0.4)
        b = (px + nx * 1.35 + dx * 0.4, 0.05, pz + nz * 1.35 + dz * 0.4)
        p.gbeam(a, b, 0.17, K.WOOD_DARK, sides=6)
        # the pale cut ends: a short stub at each end along the log, square to it
        ux, uz = (b[0] - a[0]), (b[2] - a[2])
        ul = math.hypot(ux, uz)
        ux, uz = ux / ul * 0.02, uz / ul * 0.02
        p.gbeam(b, (b[0] + ux, 0.05, b[2] + uz), 0.165, K.WOOD_LIGHT, sides=6)
        p.gbeam(a, (a[0] - ux, 0.05, a[2] - uz), 0.165, K.WOOD_LIGHT, sides=6)
    # fallen leaves: small flat cards scattered over the trail, thicker at its edges than its worn middle
    leaf_cols = [K.OAK, LEAF_RUST, LEAF_GOLD, K.MAPLE, LEAF_BROWN]
    for i, (dx, dz, ln) in enumerate(dirs):
        for k in range(int(ln * 9)):
            t = rng.uniform(0.0, ln)
            off = rng.choice((-1.0, 1.0)) * (1.85 - abs(rng.gauss(0.0, 0.55)))
            px, pz, _dx, _dz, nx, nz = _along(i, t, dirs)
            x, z = px + nx * off, pz + nz * off
            size = rng.uniform(0.06, 0.12)
            _leaf(p, x, 0.034 + rng.uniform(0.0, 0.008), z, size, rng.uniform(0.0, 2 * math.pi),
                  _shade(rng.choice(leaf_cols), rng.uniform(0.75, 1.0)), rng.randrange(2))
    # mossy rocks and leaf piles along the edges, in ones and twos
    for i, (dx, dz, ln) in enumerate(dirs):
        n = int(ln / 2.4)
        for k in range(n):
            t = (k + 0.5) * ln / n + rng.uniform(-0.4, 0.4)
            side = 1.0 if (k + i) % 2 else -1.0
            px, pz, dx_, dz_, nx, nz = _along(i, t, dirs)
            off = side * rng.uniform(1.95, 2.3)
            x, z = px + nx * off, pz + nz * off
            r = rng.uniform(0.2, 0.34)
            if rng.random() < 0.6:
                p.gball(r, (x, 0.0, z), _shade(K.mix(K.ROCK, K.ROCK_DARK, rng.random()), 0.75), detail=0, squash=0.6,
                        wobble=0.2, seed=rng.randrange(999), floor=0.0)
                p.gball(r * 0.55, (x, r * 0.45, z), _shade(K.MOSS, 0.8), detail=0, squash=0.3, seed=rng.randrange(999))
            else:
                for c in range(3):
                    p.gball(r * 0.8, (x + rng.uniform(-0.2, 0.2), 0.0, z + rng.uniform(-0.2, 0.2)),
                            rng.choice(LITTER), detail=0, squash=0.25, wobble=0.3, seed=rng.randrange(999), floor=0.0)


# ---------------------------------------------------------------- the hills outside the wall

HILL_GRASS = (hexc("5E5A26"), hexc("767036"), hexc("8C8440"))


STRATA = (hexc("64553F"), hexc("4C4030"), hexc("75664C"), hexc("3E3428"))
FOREST = (hexc("4E2410"), hexc("5C2E12"), hexc("402010"), hexc("543A14"), hexc("30341A"))
PINE = (hexc("1C3226"), hexc("24402E"), hexc("162820"))


def _facets(p, points, faces, colours):
    """An open surface with one colour a face (crisp facets: a colour blended from point to point reads as a
    blurry smudge from the game's camera), every face turned up."""
    me = K.bpy.data.meshes.new("part")
    me.from_pydata([tuple(K.g(*pt)) for pt in points], [], faces)
    me.update()
    for poly in me.polygons:
        if poly.normal.z < 0.0:
            poly.flip()
    attr = me.color_attributes.new("Color", "FLOAT_COLOR", "CORNER")
    out = []
    for poly, colour in zip(me.polygons, colours):
        out += [*colour, 1.0] * poly.loop_total
    attr.data.foreach_set("color", out)
    ob = K.bpy.data.objects.new("part", me)
    K.bpy.context.collection.objects.link(ob)
    p.parts.append((ob, None))


def hill(name, length, width, height, seed, trees=40, round_hill=False):
    """A wooded ridge outside the wall (scenery, never walked), `length` along z, `width` across x, its crest up
    to `height`: the side facing the town (+x) breaks off in limestone bluffs with bands of strata, the crest
    line rises and dips with spurs and gullies down its sides, dark autumn woods climb it and pines stand along
    the top. One colour a facet, so it keeps its shape from high above. Origin at its foot's middle."""
    p = K.KPiece(name)
    rng = random.Random(seed)
    nx, nz = 10, max(8, int(length / 1.9))
    if round_hill:
        nz = 10

    def outline(v):
        """How much of the width is left at v (-1..1 along): the foot wanders, the ends run out."""
        end = max(0.0, 1.0 - abs(v) ** 3.2) ** 0.5
        return end * (1.0 + 0.12 * _noise(v * 4.0, seed * 1.7, 3.0))

    def height_at(x, z):
        v = z / (length / 2.0)
        if abs(v) >= 1.0:
            return 0.0
        half = width / 2.0 * max(outline(v), 0.001)
        crest = (-0.12 + 0.16 * _noise(v * 3.0, 1.0, seed)) * half
        u = (x - crest) / ((half - crest) if x > crest else (half + crest))
        if abs(u) >= 1.0:
            return 0.0
        ridge = height * (0.74 + 0.26 * _noise(v * 3.4 + 0.7, 2.0, seed)) * max(0.0, 1.0 - abs(v) ** 2.4)
        if u > 0.0:  # the bluff side: a shoulder, a cliff, a slope of fallen stones
            fall = 1.0 - 0.22 * (u / 0.4) if u < 0.4 else (0.78 - 0.46 * (u - 0.4) / 0.16 if u < 0.56
                                                            else 0.32 * (1.0 - (u - 0.56) / 0.44) ** 1.2)
        else:
            fall = (1.0 - abs(u) ** 1.5)
        gully = 1.0 - 0.2 * max(0.0, _noise(v * 9.0, u * 1.5, seed + 5.0)) * abs(u)
        return max(0.0, ridge * fall * gully)

    us = [-1.0, -0.8, -0.58, -0.36, -0.14, 0.08, 0.3, 0.46, 0.58, 0.78, 1.0]
    points, faces, colours = [], [], []
    for j in range(nz + 1):
        v = -1.0 + 2.0 * j / nz
        for i, u in enumerate(us):
            jv = v + (rng.uniform(-0.3, 0.3) / nz if 0 < j < nz else 0.0)
            ju = u + (rng.uniform(-0.03, 0.03) if 0 < i < nx else 0.0)
            x, z = ju * width / 2.0 * outline(jv), jv * length / 2.0
            points.append((x, height_at(x, z) if 0 < i < nx else -0.05, z))
    for j in range(nz):
        for i in range(nx):
            a, b = j * (nx + 1) + i, j * (nx + 1) + i + 1
            d, e = a + nx + 1, b + nx + 1
            for tri in (((a, b, e), (a, e, d)) if (i + j) % 2 else ((a, b, d), (b, e, d))):
                pts = [K.Vector(points[k]) for k in tri]
                normal = (pts[1] - pts[0]).cross(pts[2] - pts[0])
                if normal.length < 1e-6:
                    continue
                steep = abs(normal.normalized().y)
                mid = sum(pts, K.Vector()) / 3.0
                if steep < 0.6 and mid.x > 0.0:
                    c = STRATA[int(mid.y / 0.55 + rng.random() * 0.6) % len(STRATA)]
                elif mid.y < height * 0.1 and mid.x > 0.0 and rng.random() < 0.5:
                    c = K.mix(K.ROCK_DARK, HILL_GRASS[0], 0.4)
                else:
                    c = K.mix(rng.choice(FOREST), hexc("2E3016"), 0.4 + 0.25 * rng.random())
                    c = _shade(c, 0.75 + 0.5 * min(1.0, mid.y / height))
                faces.append(tri)
                colours.append(_shade(c, rng.uniform(0.9, 1.1)))
    # the woods: pines along the crest, autumn crowns down both sides in drifts, none on the cliffs
    wood, tries = [], 0
    while len(wood) < trees and tries < trees * 30:
        tries += 1
        v, u = rng.uniform(-0.82, 0.82), rng.uniform(-0.7, 0.78)
        if 0.36 < u < 0.64 or _noise(v * 5.0, u * 3.0, seed + 9.0) < -0.25:
            continue
        x, z = u * width / 2.0 * outline(v), v * length / 2.0
        y = height_at(x, z)
        if y < 0.15:
            continue
        pine = abs(u + 0.12) < 0.22 or rng.random() < 0.15
        wood.append((x, z, y - 0.2, rng.uniform(0.62, 0.95), "pine" if pine else rng.choice(("orange", "orange", "red", "gold"))))
    _facets(p, points, faces, colours)
    for k in range(5):  # boulders fallen from the bluff
        v = rng.uniform(-0.7, 0.7)
        x, z = 0.82 * width / 2.0 * outline(v), v * length / 2.0
        p.gball(rng.uniform(0.35, 0.75), (x, height_at(x, z), z), K.mix(K.ROCK, K.ROCK_DARK, rng.random()), detail=0,
                squash=0.7, wobble=0.25, seed=rng.randrange(999))
    return [p.finish(), leaves.far_wood("Leaves", seed, wood)]


def hill_long(name):
    return hill(name, length=32.0, width=15.0, height=6.4, seed=3, trees=52)


def hill_ridge(name):
    return hill(name, length=24.0, width=13.0, height=7.6, seed=12, trees=42)


def hill_round(name):
    return hill(name, length=16.0, width=15.0, height=6.0, seed=8, trees=30, round_hill=True)


# ---------------------------------------------------------------- the Ember River's banks and lights

## The river's middle line (x, z from the place's middle) and its width: place.gd's terrain "rivers"[0] (change
## both together; tests/story/test_hollow_night.gd checks they match).
RIVER_POINTS = [(25.4, 32.0), (25.1, 26.0), (25.9, 20.0), (27.0, 14.0), (27.2, 8.0), (26.4, 2.0), (25.5, -4.0),
                (25.6, -10.0), (26.6, -16.0), (27.5, -22.0), (27.3, -28.0), (26.3, -34.0), (25.5, -40.0),
                (25.8, -46.0), (26.9, -52.0), (27.6, -58.0), (27.2, -64.0), (26.2, -72.0)]
RIVER_WIDTH = 9.0


def _river_x(z):
    for (xa, za), (xb, zb) in zip(RIVER_POINTS, RIVER_POINTS[1:]):
        if za >= z >= zb:
            return xa + (xb - xa) * (za - z) / (za - zb)
    return RIVER_POINTS[0][0] if z > RIVER_POINTS[0][1] else RIVER_POINTS[-1][0]


def river_lights(name):
    """the Ember River's own shores and its night: gravel bars, boulders and reeds breaking both banks' straight
    edges, old mooring posts with ember lanterns in the water, and the mills', the forge's and the lanterns'
    fire lying on the water in long broken streaks ("Beam": at night only). Origin: the place's middle."""
    p = K.KPiece(name)
    rng = random.Random(31)
    points, faces, colours = [], [], []
    for side in (-1, 1):
        z = 30.0
        while z > -70.0:
            long, wide = rng.uniform(3.0, 7.0), rng.uniform(0.6, 1.5)
            x = _river_x(z) + side * (RIVER_WIDTH / 2.0 + 0.15)
            first = len(points)
            sides = 9
            points.append((x, 0.07, z))
            for i in range(sides):
                a = 2.0 * math.pi * i / sides
                k = rng.uniform(0.8, 1.15)
                points.append((x + wide * k * math.cos(a), 0.03, z + long / 2.0 * k * math.sin(a)))
            bar = rng.choice((hexc("5E5038"), hexc("52482F"), hexc("4E4C24")))
            for i in range(sides):
                faces.append((first, first + 1 + i, first + 1 + (i + 1) % sides))
                colours.append(_shade(bar, rng.uniform(0.95, 1.05)))
            for _ in range(rng.randint(1, 3)):
                p.gball(rng.uniform(0.2, 0.5), (x - side * rng.uniform(-0.6, 0.9), 0.08, z + rng.uniform(-long, long) / 3.0),
                        K.mix(K.ROCK, K.ROCK_DARK, rng.random()), detail=0, squash=0.65, wobble=0.2, seed=rng.randrange(999))
            if rng.random() < 0.6:  # a tuft of reeds
                rx, rz = x - side * 0.3, z + long * 0.4
                for _ in range(5):
                    ax, az, h = rx + rng.uniform(-0.35, 0.35), rz + rng.uniform(-0.35, 0.35), rng.uniform(0.7, 1.2)
                    first = len(points)
                    points += [(ax - 0.06, 0.0, az), (ax + 0.06, 0.0, az), (ax + rng.uniform(-0.15, 0.15), h, az - 0.1)]
                    faces.append((first, first + 1, first + 2))
                    colours.append(_shade(hexc("8A8A3A"), rng.uniform(0.75, 1.2)))
            z -= long + rng.uniform(1.0, 4.5)
    _facets(p, points, faces, colours)
    posts = [(14.0, -1), (-6.5, -1), (-17.0, 1), (-29.0, -1), (-43.0, 1)]
    for z, side in posts:
        x = _river_x(z) + side * 2.7
        p.gcyl(0.16, 0.13, 1.5, (x, 0.0, z), K.WOOD_DARK, sides=6)
        p.gcyl(0.2, 0.2, 0.1, (x, 1.05, z), K.IRON, sides=6)
        p.gbox((0.26, 0.34, 0.26), (x, 1.68, z), K.EMBER)
        p.gcyl(0.24, 0.03, 0.2, (x, 1.86, z), K.IRON, sides=4)
        p.halo((x, 1.7, z + 0.2), 0.9, K.FIRE_HOT, sides=10)
        streaks(p, rng, x, z + 0.5, 3.6, 0.65, K.FIRE)
    # the mills' fire on the near water, then the forge's, fading out to midstream
    for z0, z1, count in ((-10.0, -30.0, 5), (6.0, -10.0, 4)):
        for k in range(count):
            z = z0 + (z1 - z0) * (k + 0.5) / count
            x = _river_x(z) - RIVER_WIDTH / 2.0 + rng.uniform(1.2, 2.6)
            streaks(p, rng, x, z + 1.5, 4.4, 1.3, K.FIRE)
    return p.finish()


def streaks(p, rng, x, z, long, wide, colour):
    """A light's reflection on moving water: short bright bars across it, widest and strongest near the light,
    broken and fading towards the camera (south)."""
    count = int(long / 0.34)
    for k in range(count):
        t = (k + 0.5) / count
        w = wide * (0.55 + 0.45 * math.sin(math.pi * min(1.0, t * 1.4))) * rng.uniform(0.55, 1.1)
        dx = rng.uniform(-0.22, 0.22) * wide
        c = K.mix(K.DARK, colour, (1.0 - t) ** 0.7 * rng.uniform(0.6, 1.0))
        zz = z + long * t
        # two layers: one is too weak to turn blue water orange
        for up in (0.14, 0.147):
            p.gmesh([(x + dx - w, up, zz), (x + dx, up, zz - 0.13), (x + dx + w, up, zz), (x + dx, up, zz + 0.13)],
                    [(0, 2, 1), (0, 3, 2)], [K.mix(K.DARK, c, 0.35), c, K.mix(K.DARK, c, 0.35), c], glow="Beam")


def forge_lights(name):
    """The firelight on the ground round Cinder Hollow's fires, seen at night only ("Beam", one draw for all): the
    Forge Gym's on its yard and path, the Mill Works' furnace on its yard, its windows along the wall, the
    carousel's bulbs on the green; and the slag: two low heaps by the mill, cracked and glowing. Origin: the
    place's middle (the spots below are place.gd's)."""
    p = K.KPiece(name)
    # the Forge Gym (8.6, -9.5): the furnace window and the open door on the yard
    p.pool(8.6, -3.2, 4.6, 3.4, K.mix(K.DARK, K.FIRE, 0.95))
    p.pool(8.6, -4.3, 2.0, 2.2, K.mix(K.DARK, K.FIRE_HOT, 0.8), up=0.17)
    # the Mill Works (13.6, -21, scaled 0.92): its furnace mouth west of the door, its windows
    p.pool(11.7, -16.9, 3.4, 2.2, K.mix(K.DARK, K.FIRE, 0.75))
    p.pool(15.4, -17.3, 3.6, 1.6, K.mix(K.DARK, K.FIRE_DEEP, 0.9), up=0.17)
    # the carousel (-9.6, -12.3)
    p.pool(-9.6, -12.0, 4.6, 4.4, K.mix(K.DARK, K.LAMP_DEEP, 0.6))
    rng = random.Random(17)
    for (x, z, r) in ((18.2, -17.6, 0.7), (7.1, -19.6, 0.55)):
        p.gball(r, (x, 0.0, z), K.COAL, detail=1, squash=0.55, wobble=0.2, seed=int(r * 100), floor=0.0)
        for k in range(6):  # the cracks
            a = rng.uniform(0.0, 2.0 * math.pi)
            d = r * rng.uniform(0.15, 0.6)
            cx, cz, up = x + d * math.cos(a), z + d * math.sin(a), r * 0.55 * math.sqrt(max(0.0, 1.0 - (d / r) ** 2)) + 0.05
            p.gfan((cx, up, cz), (r * 0.3, 0, 0.1), (0.08, 0, -r * 0.14), K.FIRE_HOT, sides=6)
        p.pool(x, z + 0.2, r * 2.6, r * 2.2, K.mix(K.DARK, K.FIRE, 0.7), up=0.15)
    return p.finish()


BUILDERS = {
    "carousel": carousel, "carousel-ride": carousel_ride, "platform": platform,
    "engine": engine, "rails": rails, "signal-post": signal_post,
    "mill": mill, "fire-tower": fire_tower,
    "wolf-watch": wolf_watch, "footbridge": footbridge, "cinderpup-statue": cinderpup_statue,
    "town-wall": town_wall, "flatboat": flatboat, "trail": trail,
    "hill-long": hill_long, "hill-ridge": hill_ridge, "hill-round": hill_round,
    "river-lights": river_lights, "forge-lights": forge_lights,
}
BUDGETS = K.budgets("landmarks")

if __name__ == "__main__":
    K.run(BUILDERS, BUDGETS, split=True)
