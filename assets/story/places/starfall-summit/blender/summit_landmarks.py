"""Builds Starfall Summit's landmarks in headless Blender, as
assets/story/places/starfall-summit/<name>.glb:
- summit-arch: the Highlands gate over the town's north opening;
- star-lookout: the wild area's timber lookout tower with its lit cab;
- cloudtop-ruins: the old hotel's stone footings, a lone chimney and steps to nothing;
- trail-shelter: the three-walled log shelter (open side east);
- garden-loop: the gardens' boardwalk loop round (12, -30) and its deck;
- gap-cairn: the stacked slate marker stone by the main path;
- cloud-sea-south / cloud-sea-side / cloud-sea-wild: the sea of clouds past the edges (the land "falls away":
  scree, then soft cloud mounds over the ground past the hedges; the play camera sees only these);
- town-ground / wild-ground: flat ground details in one mesh each (the square's star mosaic, the
  grassy bank past the fences, spruce needles under the groves, puddles, petals, the spring's rill and stones; the trail and the plants are summit_meadow.py's). Their spots are the place's own (the model's origin is the place's middle).

Run from the repo root, in headless Blender:
  blender -b --factory-startup --python-exit-code 1 -P assets/story/places/starfall-summit/blender/summit_landmarks.py -- \
      --out assets/story/places/starfall-summit --blend-dir <scratch folder> [--only summit-arch]
then assets/story/places/starfall-summit/blender/imports.sh.
"""

import math
import os
import random
import sys

import bmesh

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from summit_kit import *  # noqa: E402,F401,F403
from summit_kit import Model, at, flat_star, lantern, log_x, log_z, roof_ribs, run, star, window, fieldstones, GLOW, GLASS  # noqa: E402

BUDGET = {"cloud-sea-far": (500, 5000), "summit-arch": (600, 2200), "star-lookout": (1500, 4500), "cloudtop-ruins": (800, 3500),
          "trail-shelter": (1000, 3500), "garden-loop": (800, 3500), "gap-cairn": (150, 900),
          "cloud-sea-south": (500, 8000), "cloud-sea-side": (300, 4000), "cloud-sea-wild": (300, 5000),
          "town-ground": (100, 3000), "wild-ground": (300, 6000), "fog-drift": (300, 2500), "star-sparks": (100, 900)}
GROUND = 0.035     # flat ground details lie this high (over the wild path's 0.02 and the marks' 0.03)


def blob(m: Model, centre: tuple, radius: float, hex_code: str, y: float = GROUND, sides: int = 9,
         wobble: float = 0.35, squash: tuple = (1.0, 1.0), turn: float = 0.0) -> None:
    """A flat, ragged round patch lying on the ground (facing up), its middle at centre (x, z)."""
    bm = bmesh.new()
    mid = bm.verts.new(at(centre[0], y, centre[1]))
    ring = []
    c, s = math.cos(turn), math.sin(turn)
    for i in range(sides):
        a = 2 * math.pi * i / sides
        r = radius * (1.0 + m.rng.uniform(-wobble, wobble))
        px, pz = math.cos(a) * r * squash[0], math.sin(a) * r * squash[1]
        ring.append(bm.verts.new(at(centre[0] + px * c - pz * s, y, centre[1] + px * s + pz * c)))
    for i in range(sides):
        f = bm.faces.new((mid, ring[(i + 1) % sides], ring[i]))
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    m.add(bm, hex_code)


def stone(m: Model, centre: tuple, size: float, hex_code: str, sink: float = 0.45) -> None:
    """A flat-topped grey stone poking out of the ground."""
    m.ball((centre[0], size * (0.5 - sink), centre[1]), size, hex_code, squash=(1.0, 0.5, 0.8), detail=6,
           smooth=False, floor=0.0)


# ================================================================ the Highlands gate
def summit_arch() -> list:
    m = Model("SummitArch", seed=31)
    for px in (-2.5, 2.5):
        m.span((px - 0.32, px + 0.32), (0.0, 0.45), (-0.3, 0.3), SLATE)
        fieldstones(m, (px - 0.32, px + 0.32), (0.0, 0.45), 0.3, "south", [SLATE_LIGHT, SLATE_DARK], size=0.2)
        m.cylinder((px, 0.45, 0.0), 0.2, 3.0, TIMBER, sides=8)
        m.cylinder((px, 3.45, 0.0), 0.22, 0.06, TIMBER_DARK, sides=8)
        m.rod((px, 2.4, 0.0), (px * 0.72, 3.0, 0.0), 0.08, TIMBER_DARK, sides=6)
    log_x(m, (-2.95, 2.95), 3.2, 0.0, 0.17, TIMBER, ends=CHINK)
    # the sign board hanging under the beam on two chains, its letters cream on spruce green, tilted to the camera
    def board() -> None:
        m.sign("Summit Trail", (0.0, 2.62, 0.05), 3.3, 0.55, SPRUCE, "f1e6c8", edge=TIMBER_DARK, depth=0.05)
    m.tilted(18.0, (0.0, 2.35, 0.05), board)
    for cx in (-1.4, 1.4):
        m.rod((cx, 3.05, 0.04), (cx, 2.9, 0.06), 0.015, IRON, sides=4)
    # a white blaze on the west post, a tin trail map box on the east post, little stars on the beam's ends
    m.span((-2.56, -2.44), (1.4, 1.7), (0.19, 0.205), WHITE)
    m.span((2.3, 2.7), (1.2, 1.7), (0.18, 0.36), "9aa2ab")
    m.span((2.28, 2.72), (1.7, 1.76), (0.16, 0.38), "7a828b")
    m.span((2.36, 2.64), (1.28, 1.6), (0.36, 0.37), "f1e6c8")
    m.rod((2.4, 1.5, 0.375), (2.6, 1.38, 0.375), 0.008, BARN, sides=3)
    for sx in (-2.95, 2.95):
        star(m, (sx, 3.2), 0.12, 0.17, 0.19, STAR)
    return [m.finish()]


# ================================================================ the lookout tower
def star_lookout() -> list:
    m = Model("StarLookout", seed=32)
    h_cab = 6.8
    legs = [(-1.3, -1.3), (1.3, -1.3), (1.3, 1.3), (-1.3, 1.3)]
    for lx, lz in legs:
        m.span((lx * 1.0 - 0.25, lx * 1.0 + 0.25), (0.0, 0.3), (lz - 0.25, lz + 0.25), SLATE)
        m.rod((lx, 0.3, lz), (lx * 0.72, h_cab, lz * 0.72), 0.1, TIMBER, sides=6)
    # cross braces on each face, three storeys
    for k in range(3):
        y0, y1 = 0.6 + k * 2.05, 0.6 + (k + 1) * 2.05
        s0, s1 = 1.3 - 0.38 * (y0 - 0.3) / (h_cab - 0.3) * 1.0, 1.3 - 0.38 * (y1 - 0.3) / (h_cab - 0.3)
        for f in range(4):
            def brace(a0=s0, a1=s1, b0=y0, b1=y1) -> None:
                m.rod((-a0, b0, a0), (a1, b1, a1), 0.045, TIMBER_DARK, sides=4)
                m.rod((a0, b0, a0), (-a1, b1, a1), 0.045, TIMBER_DARK, sides=4)
                m.rod((-a1, b1, a1), (a1, b1, a1), 0.05, TIMBER, sides=4)
            m.turned(90.0 * f, (0.0, 0.0, 0.0), brace)
    # zigzag stairs inside the legs, with landings
    for k in range(3):
        y0 = 0.3 + k * 2.15
        z_a, z_b = (-0.7, 0.7) if k % 2 == 0 else (0.7, -0.7)
        steps = 8
        for i in range(steps):
            t = i / steps
            m.span((-0.35, 0.35), (y0 + t * 2.0, y0 + t * 2.0 + 0.05), (z_a + (z_b - z_a) * t - 0.11, z_a + (z_b - z_a) * t + 0.11),
                   TIMBER_GREY)
        m.rod((0.38, y0 + 0.9, z_a), (0.38, y0 + 2.9, z_b), 0.025, TIMBER_DARK, sides=4)
        m.span((-0.45, 0.45), (y0 + 2.0, y0 + 2.07), (z_b - 0.35, z_b + 0.35), TIMBER)
    # the cab: a deck with a rail, lit windows all round, a red pyramid roof, a star wind vane, a telescope
    m.span((-1.25, 1.25), (h_cab, h_cab + 0.12), (-1.25, 1.25), TIMBER)
    m.span((-0.95, 0.95), (h_cab + 0.12, h_cab + 0.9), (-0.95, 0.95), TIMBER_GREY)
    for f in range(4):
        def side() -> None:
            m.span((-0.85, 0.85), (h_cab + 0.9, h_cab + 1.8), (0.9, 0.95), WINDOW, GLOW)
            for k in range(4):
                x = -0.85 + k * 1.7 / 3
                m.span((x - 0.04, x + 0.04), (h_cab + 0.9, h_cab + 1.8), (0.95, 0.99), TIMBER_DARK)
            m.span((-1.2, 1.2), (h_cab + 0.6, h_cab + 0.66), (1.17, 1.23), TIMBER)
            for k in range(7):
                x = -1.2 + k * 0.4
                m.span((x - 0.03, x + 0.03), (h_cab + 0.12, h_cab + 0.6), (1.17, 1.23), TIMBER_DARK)
        m.turned(90.0 * f, (0.0, 0.0, 0.0), side)
    m.span((-0.98, 0.98), (h_cab + 1.8, h_cab + 1.9), (-0.98, 0.98), TIMBER_DARK)
    m.cylinder((0.0, h_cab + 1.9, 0.0), 1.55, 1.0, BARN, top=0.08, sides=4)
    m.rod((0.0, h_cab + 2.85, 0.0), (0.0, h_cab + 3.4, 0.0), 0.02, IRON, sides=4)
    star(m, (0.0, h_cab + 3.3), 0.17, -0.01, 0.01, STAR)
    m.sign("Lookout", (0.0, h_cab + 0.5, 0.96), 1.2, 0.3, "f1e6c8", BARN, edge=TIMBER_DARK, depth=0.03)
    m.rod((0.5, h_cab + 1.35, 0.95), (0.95, h_cab + 1.7, 1.6), 0.07, BRASS, sides=8)
    m.rod((0.95, h_cab + 1.7, 1.6), (1.0, h_cab + 1.73, 1.68), 0.09, BRASS, sides=8)
    lantern(m, (-1.05, h_cab + 0.6, 1.05), 0.8)
    return [m.finish()]


# ================================================================ the old hotel's ruins
def cloudtop_ruins() -> list:
    m = Model("CloudtopRuins", seed=33)
    cols = [SLATE, SLATE_LIGHT, SLATE_DARK, "8c95a1"]
    # the footings: low broken walls round a 5.4 x 4.4 rectangle, gaps where they fell
    runs = [((-2.7, -2.2), (-2.2, 0.0), 0.55), ((-2.2, 0.0), (-2.2, -2.2), 0.3), ((0.6, 2.7), (-2.2, -2.2), 0.7),
            ((2.7, 2.7), (-2.2, 0.4), 0.45), ((2.7, 2.7), (1.2, 2.2), 0.25), ((-0.8, 2.7), (2.2, 2.2), 0.35),
            ((-2.7, -2.7), (-2.2, 2.2), 0.6)]
    for (x0, x1), (z0, z1), h in runs:
        n = max(int(max(abs(x1 - x0), abs(z1 - z0)) / 0.42), 1)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            hh = h * m.rng.uniform(0.55, 1.15)
            xa, xb = x0 + (x1 - x0) * t0, x0 + (x1 - x0) * t1
            za, zb = z0 + (z1 - z0) * t0, z0 + (z1 - z0) * t1
            m.span((min(xa, xb) - 0.2, max(xa, xb) + 0.2), (0.0, hh), (min(za, zb) - 0.2, max(za, zb) + 0.2),
                   m.rng.choice(cols))
            if m.rng.random() < 0.5:
                m.ball(((xa + xb) / 2, hh, (za + zb) / 2), 0.16, MOSS, squash=(1.3, 0.35, 1.0), detail=5, smooth=False)
    # fallen blocks on the ground, grass tufts in the cracks
    for i in range(9):
        x, z = m.rng.uniform(-2.4, 2.4), m.rng.uniform(-1.9, 1.9)
        m.box((x, 0.12, z), (m.rng.uniform(0.3, 0.6), 0.24, m.rng.uniform(0.25, 0.45)), m.rng.choice(cols))
    for i in range(6):
        x, z = m.rng.uniform(-2.6, 2.6), m.rng.uniform(-2.1, 2.1)
        for k in range(3):
            a = k * 2.1 + i
            m.rod((x, 0.0, z), (x + math.cos(a) * 0.1, 0.35, z + math.sin(a) * 0.1), 0.025, OAT if k else BALD, sides=3)
    # the lone chimney (north-west), its hearth hole lit dark, moss on top
    m.span((-2.4, -1.4), (0.0, 4.2), (-2.25, -1.55), SLATE)
    fieldstones(m, (-2.4, -1.4), (0.0, 4.2), -1.55, "south", cols, size=0.42,
                skip=lambda a, b: abs(a + 1.9) < 0.32 and b < 0.85)
    fieldstones(m, (-2.25, -1.55), (0.0, 4.2), -1.4, "east", cols, size=0.42)
    m.span((-2.2, -1.6), (0.05, 0.8), (-1.6, -1.5), HALL)
    m.arch(-1.9, 0.8, 0.3, 0.42, -1.55, -1.45, SLATE_DARK, sides=6)
    m.span((-2.48, -1.32), (4.2, 4.32), (-2.32, -1.48), SLATE_LIGHT)
    m.ball((-1.9, 4.32, -1.9), 0.4, MOSS, squash=(1.2, 0.3, 0.9), detail=6, smooth=False)
    # stone steps going up to nothing (south side)
    for k in range(4):
        m.span((-0.6, 0.6), (0.0, 0.2 * (k + 1)), (2.2 - 0.32 * k, 2.52 - 0.32 * k), SLATE_LIGHT if k % 2 else SLATE)
    # the cracked marker stone "Old Hotel"
    m.span((1.4, 2.3), (0.0, 0.85), (0.9, 1.15), SLATE_LIGHT)
    m.words("Old Hotel", (1.85, 0.62, 1.15), 0.16, INDIGO, 0.01, max_width=0.8)
    m.words("It stood here long ago.", (1.85, 0.36, 1.15), 0.07, SLATE_DARK, 0.01, max_width=0.8)
    m.rod((1.6, 0.85, 1.16), (1.75, 0.45, 1.16), 0.012, SLATE_DARK, sides=3)
    # Gray's lilies: three orange bells on single stems, a hidden treat
    for i, (x, z) in enumerate(((0.8, -1.2), (1.1, -0.9), (0.5, -0.7))):
        m.rod((x, 0.0, z), (x, 0.55 + 0.08 * i, z), 0.015, SHADE, sides=3)
        m.cylinder((x, 0.42 + 0.08 * i, z), 0.06, 0.12, AZALEA, top=0.02, sides=6)
    return [m.finish()]


# ================================================================ the trail shelter (open side east)
def trail_shelter() -> list:
    m = Model("TrailShelter", seed=34)
    hx, hz, top = 2.0, 1.6, 1.9
    m.span((-hx, hx), (0.0, 0.3), (-hz, hz), SLATE)
    fieldstones(m, (-hx, hx), (0.0, 0.3), hz, "south", [SLATE_LIGHT, SLATE_DARK], size=0.3)
    m.span((-hx + 0.2, hx), (0.3, 0.36), (-hz + 0.2, hz - 0.2), TIMBER)
    r = 0.12
    rows = int((top - 0.3) / (2 * r))
    for k in range(rows):
        y = 0.3 + r + k * 2 * r
        log_z(m, (-hz - 0.1, hz + 0.1), y, -hx + r, r, TIMBER if k % 2 else TIMBER_DARK, ends=CHINK)
        log_x(m, (-hx - 0.1, hx - 0.3), y + 0.02, -hz + r, r, TIMBER_GREY if k % 2 else TIMBER, ends=CHINK)
        log_x(m, (-hx - 0.1, hx - 0.3), y + 0.02, hz - r, r, TIMBER_GREY if k % 2 else TIMBER, ends=CHINK)
    # the roof slopes from high at the open east side down to the back (west)
    m.quad_slab([(-hx - 0.3, top, -hz - 0.3), (-hx - 0.3, top, hz + 0.3), (hx + 0.5, top + 1.1, hz + 0.3), (hx + 0.5, top + 1.1, -hz - 0.3)],
                0.12, SPRUCE)
    for k in range(8):
        z = -hz - 0.2 + k * (2 * hz + 0.4) / 7
        m.rod((-hx - 0.3, top + 0.14, z), (hx + 0.5, top + 1.24, z), 0.02, SPRUCE_LIGHT, sides=4)
    for pz in (-hz + 0.12, hz - 0.12):
        m.cylinder((hx - 0.15, 0.3, pz), 0.12, top + 0.75, TIMBER, sides=6)
        m.span((-hx + 0.1, hx), (top - 0.05, top + 0.1), (pz - 0.1, pz + 0.1), TIMBER_DARK)
    # inside: a bench along the back, a clothes line with a sock and a mug hung on a peg, the "Rest here." board
    m.span((-hx + 0.25, -hx + 0.65), (0.36, 0.75), (-hz + 0.35, hz - 0.35), TIMBER_DARK)
    m.rod((-hx + 0.3, 2.0, -hz + 0.3), (hx - 0.3, 2.3, -hz + 0.3), 0.01, ROPE, sides=3)
    m.span((0.0, 0.14), (1.78, 2.08), (-hz + 0.28, -hz + 0.32), BARN)
    m.span((0.0, 0.22), (1.78, 1.86), (-hz + 0.28, -hz + 0.32), BARN)
    m.cylinder((0.8, 1.85, -hz + 0.3), 0.06, 0.12, SKY, sides=6)
    m.sign("Rest here.", (hx - 0.15, 2.2, hz - 0.12), 1.3, 0.3, "f1e6c8", SPRUCE, edge=TIMBER_DARK, depth=0.03, turn=90.0)
    return [m.finish()]


# ================================================================ the gardens' boardwalk loop and deck
def garden_loop() -> list:
    m = Model("GardenLoop", seed=35)
    R, w = 4.0, 1.6
    n = 26
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        if abs(math.cos((a0 + a1) / 2)) > 0.93 and math.cos((a0 + a1) / 2) > 0:
            continue   # the deck stands here (east)
        ri, ro = R - w / 2, R + w / 2
        pts = [(math.cos(a0) * ri, math.sin(a0) * ri), (math.cos(a0) * ro, math.sin(a0) * ro),
               (math.cos(a1) * ro, math.sin(a1) * ro), (math.cos(a1) * ri, math.sin(a1) * ri)]
        m.quad_slab([(p[0], 0.0, p[1]) for p in pts], 0.09, TIMBER if i % 6 else TIMBER_DARK)
        # a seam between boards and nail dots on each plank
        mid = (a0 + a1) / 2
        for f in (0.3, 0.7):
            rr = ri + w * f
            m.box((math.cos(mid) * rr, 0.095, math.sin(mid) * rr), (0.04, 0.01, 0.04), IRON)
        # a low rail on the outer (drop) side
        if i % 2 == 0:
            m.cylinder((math.cos(a0) * (ro - 0.06), 0.0, math.sin(a0) * (ro - 0.06)), 0.05, 0.6, TIMBER_DARK, sides=4)
        m.rod((math.cos(a0) * (ro - 0.06), 0.58, math.sin(a0) * (ro - 0.06)),
              (math.cos(a1) * (ro - 0.06), 0.58, math.sin(a1) * (ro - 0.06)), 0.035, TIMBER, sides=4)
    # the deck to the east, a step lower than a stair (walkable), a rail round three sides
    dx0, dx1, dz0, dz1 = 2.0, 5.1, -1.7, 1.7
    for k in range(12):
        z0 = dz0 + k * (dz1 - dz0) / 12
        m.span((dx0, dx1), (0.0, 0.12), (z0 + 0.01, z0 + (dz1 - dz0) / 12 - 0.01), TIMBER if k % 4 else TIMBER_GREY)
    for (x, z) in ((dx1 - 0.06, dz0 + 0.06), (dx1 - 0.06, dz1 - 0.06), (dx0 + 1.4, dz0 + 0.06), (dx0 + 1.4, dz1 - 0.06),
                   (dx1 - 0.06, 0.0)):
        m.cylinder((x, 0.0, z), 0.07, 0.95, TIMBER_DARK, sides=4)
    m.rod((dx0 + 1.4, 0.9, dz0 + 0.06), (dx1 - 0.06, 0.9, dz0 + 0.06), 0.04, TIMBER, sides=4)
    m.rod((dx0 + 1.4, 0.9, dz1 - 0.06), (dx1 - 0.06, 0.9, dz1 - 0.06), 0.04, TIMBER, sides=4)
    m.rod((dx1 - 0.06, 0.9, dz0 + 0.06), (dx1 - 0.06, 0.9, dz1 - 0.06), 0.04, TIMBER, sides=4)
    # the brass "You are here." plate on a post, and a coin viewer facing the cloud sea
    m.cylinder((dx0 + 0.5, 0.12, dz1 - 0.35), 0.05, 0.75, TIMBER_DARK, sides=4)
    def plate() -> None:
        m.span((dx0 + 0.2, dx0 + 0.8), (0.82, 1.12), (dz1 - 0.36, dz1 - 0.33), BRASS)
        m.words("You are here.", (dx0 + 0.5, 1.03, dz1 - 0.33), 0.065, INDIGO, 0.006, max_width=0.55)
        m.words("Hello, clouds!", (dx0 + 0.5, 0.9, dz1 - 0.33), 0.065, INDIGO, 0.006, max_width=0.55)
    m.tilted(35.0, (dx0 + 0.5, 0.82, dz1 - 0.35), plate)
    vx, vz = dx1 - 0.55, -0.9
    m.cylinder((vx, 0.12, vz), 0.07, 0.9, "4a5a6a", sides=6)
    m.ball((vx, 1.15, vz), 0.2, SKY, squash=(1.0, 0.8, 1.2), detail=8)
    for side in (-1, 1):
        m.cylinder((vx + 0.18, 1.18, vz + side * 0.08), 0.06, 0.12, IRON, sides=6, axis="east")
    return [m.finish()]


# ================================================================ the marker stone by the main path
def gap_cairn() -> list:
    m = Model("GapCairn", seed=36)
    y = 0.0
    sizes = [(0.9, 0.22), (0.8, 0.2), (0.72, 0.2), (0.62, 0.18), (0.5, 0.18), (0.4, 0.16)]
    for i, (w, h) in enumerate(sizes):
        m.box((m.rng.uniform(-0.03, 0.03), y + h / 2, m.rng.uniform(-0.03, 0.03)), (w, h, w * 0.92),
              [SLATE, SLATE_LIGHT, SLATE_DARK][i % 3], bevel=0.03)
        y += h
    m.box((0.0, y + 0.06, 0.0), (0.46, 0.12, 0.4), SLATE_LIGHT, bevel=0.04)
    y += 0.12
    for k in range(3):   # small stones kids stacked on top
        m.ball((0.06 * k - 0.05, y + 0.05 + k * 0.08, 0.03 * k), 0.07 - 0.015 * k, SLATE_DARK, squash=(1.2, 0.6, 1.0), detail=6, smooth=False)
    m.words("W", (-0.45, 0.55, 0.0), 0.2, WHITE, 0.01, turn=-90.0)
    m.words("E", (0.45, 0.55, 0.0), 0.2, WHITE, 0.01, turn=90.0)
    m.span((-0.06, 0.06), (0.85, 1.0), (0.37, 0.38), WHITE)
    return [m.finish()]


# ================================================================ the sea of clouds past the edges
def bump(m: Model, centre: tuple, r: float, height: float, hex_code: str, sides: int = 9, rings: int = 3) -> None:
    """A soft cloud bump on the ground: a bell-shaped mound (no steep sides, so it shades softly), its rim
    flat on the ground at radius r."""
    bm = bmesh.new()
    top = bm.verts.new(at(centre[0], height, centre[1]))
    rows = []
    for k in range(1, rings + 1):
        t = k / rings
        h = height * math.exp(-3.2 * t * t) if k < rings else 0.012
        rr = r * t * (1.0 + 0.12 * math.sin(k * 2.7 + centre[0]))
        rows.append([bm.verts.new(at(centre[0] + math.cos(2 * math.pi * i / sides + k * 0.3) * rr, h + 0.03,
                                     centre[1] + math.sin(2 * math.pi * i / sides + k * 0.3) * rr)) for i in range(sides)])
    for i in range(sides):
        bm.faces.new((top, rows[0][(i + 1) % sides], rows[0][i]))
    for k in range(rings - 1):
        lo, hi = rows[k + 1], rows[k]
        for i in range(sides):
            j = (i + 1) % sides
            bm.faces.new((hi[i], hi[j], lo[j], lo[i]))
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    m.add(bm, hex_code, smooth=True)


def band(m: Model, x: tuple, z: tuple, lip: str, d0: float, d1: float, hex_code: str, y: float, ragged: float,
         inner_ragged: float = 0.0) -> None:
    """A flat strip from d0 to d1 in from the lip side, its outer edge ragged by `ragged` metres and its inner
    one (towards the town) by `inner_ragged`."""
    edge = random.Random(f"{lip} {x} {d1}")     # its own dice, so each side is ragged in its own way
    along = x if lip == "north" else z
    n = int((along[1] - along[0]) / 1.1)
    bm = bmesh.new()
    inner, outer = [], []
    for i in range(n + 1):
        a = along[0] + (along[1] - along[0]) * i / n
        e = d1 + m.rng.uniform(-ragged, ragged)
        for row, d in ((inner, d0 + edge.uniform(-inner_ragged, inner_ragged)), (outer, e)):
            px, pz = {"north": (a, z[0] + d), "west": (x[0] + d, a), "east": (x[1] - d, a)}[lip]
            row.append(bm.verts.new(at(px, y, pz)))
    for i in range(n):
        f = bm.faces.new((inner[i], inner[i + 1], outer[i + 1], outer[i]))
        f.normal_update()
        if f.normal.z < 0:
            f.normal_flip()
    m.add(bm, hex_code)


# The clouds' tops: pale lilac-greys, a little darker than white, so under the night's deep blue haze the
# cloud sea sinks below the lit town (by day the high sun still makes them read white).
CLOUDS = ["bdc0d3", "b3b7cc", "c7c9da", "afb2c8", "c1b9d1"]


def glint(m: Model, centre: tuple, r: float, hex_code: str) -> None:
    """A star's glint in the air: a small spiky diamond (8 faces), taller than wide, lit as Glow."""
    m.ball(centre, r, hex_code, squash=(0.55, 1.4, 0.55), detail=4, slot=GLOW, smooth=False)


def grassy_bank(m: Model, x: tuple, z: tuple, lip: str) -> None:
    """The bank falling away past the fence, over the cloud field of the same x, z and lip: the meadow's green, broken
    where it meets the ground, then bluer and paler steps of haze down to the clouds. It is part of the ground models,
    not of the clouds: those take no light from the sky (summit_import.gd's SUNLIT), so a bank of theirs is black in shade."""
    for k, (d0, d1, hex_code) in enumerate(((-0.5, 1.4, "325c39"), (1.0, 2.0, "3f6348"), (1.8, 2.7, "5d7561"),
                                            (2.4, 3.3, "7a8790"), (3.0, 3.9, "8a91a6"))):
        band(m, x, z, lip, d0, d1, hex_code, 0.045 - 0.0015 * k, 0.3, 0.35)


def cloud_field(m: Model, x: tuple, z: tuple, lip: str, count: int, step: float = 1.1) -> None:
    """Clouds over the ground from x[0]..x[1], z[0]..z[1] (Godot axes); `lip` names the side nearest the
    town ("north", "west", "east"). From the lip out: scree on the bank (the bank itself is grassy_bank's, in the
    ground models), then the cloud sea: a pale floor under soft bumps, bigger further out. `step`: one
    stone or near bump every so many metres."""
    cols = CLOUDS
    def inward(px: float, pz: float) -> float:
        return {"north": pz - z[0], "west": px - x[0], "east": x[1] - px}[lip]
    def spot(a: float, d: float) -> tuple:
        return {"north": (a, z[0] + d), "west": (x[0] + d, a), "east": (x[1] - d, a)}[lip]
    def over_wild(px: float, pz: float, r: float) -> bool:
        """Whether a bump or stone beside the town would reach into the wild area, 20 m to each side from z -16 (either end:
        the west side is the same model turned)."""
        return lip == "west" and px - r < 20.2 and abs(pz) + r > 15.8
    m.span(x, (0.03, 0.036), z, "8d93a8")
    along = (x if lip == "north" else z)
    n = int((along[1] - along[0]) / step)
    for i in range(n):
        a = along[0] + (i + m.rng.random()) * (along[1] - along[0]) / n
        sx, sz = spot(a, m.rng.uniform(0.2, 1.5))
        if i % 2 == 0 and not over_wild(sx, sz, 0.3):
            stone(m, (sx, sz), m.rng.uniform(0.12, 0.24), m.rng.choice([SLATE_DARK, "4f5661", SLATE]))
        # the cloud's near edge: small soft bumps just past the haze
        px, pz = spot(a, m.rng.uniform(3.4, 4.4))
        r = m.rng.uniform(1.0, 1.6)
        if over_wild(px, pz, r):
            continue
        bump(m, (px, pz), r, m.rng.uniform(0.25, 0.4), m.rng.choice(cols), sides=8, rings=2)
    placed, tries = 0, 0
    while placed < count and tries < count * 30:
        tries += 1
        px, pz = m.rng.uniform(*x), m.rng.uniform(*z)
        d = inward(px, pz)
        if d < 4.4:
            continue
        r = min(1.4 + d * 0.22, 5.0) * m.rng.uniform(0.8, 1.2)
        if over_wild(px, pz, r):
            continue
        # a soft blue shade on the floor at the bump's foot (the side away from the sun), then the bump
        blob(m, (px + r * 0.25, pz + r * 0.3), r * 1.08, "7a8098", y=0.037, sides=8, wobble=0.12)
        bump(m, (px, pz), r, r * m.rng.uniform(0.3, 0.42), m.rng.choice(cols), sides=9 if d < 8 else 7,
             rings=3 if d < 8 else 2)
        placed += 1
    # stars low over the cloud sea (Glow, star blue): at night the edges of the view twinkle
    # as if the sky reached down past the land's lip; by day they are small blue specks over the clouds
    glints, tries = 0, 0
    while glints < count // 2 and tries < count * 30:
        tries += 1
        px, pz = m.rng.uniform(*x), m.rng.uniform(*z)
        if inward(px, pz) < 4.0:
            continue
        y, r = m.rng.uniform(0.9, 2.8), m.rng.uniform(0.05, 0.1)
        glint(m, (px, y, pz), r, STARGLOW)
        glints += 1


def cloud_sea_south() -> list:
    """South of the town's south hedge: x -40..40, z 17..40 (the ground ends at z 32)."""
    m = Model("CloudSeaSouth", seed=37)
    cloud_field(m, (-40.0, 40.0), (17.0, 40.0), "north", 60)
    return [m.finish()]


def cloud_sea_side() -> list:
    """East of the town's east hedge: x 17..40, z -17..17 (the west side is the same model turned 180)."""
    m = Model("CloudSeaSide", seed=38)
    cloud_field(m, (17.0, 40.0), (-17.0, 17.0), "west", 30)
    return [m.finish()]


def cloud_sea_wild() -> list:
    """East of the wild's spruce groves: x 27..44, z -74..-17 (the west is the same turned 180 about x = 0, z = -45.5)."""
    m = Model("CloudSeaWild", seed=39)
    cloud_field(m, (27.0, 44.0), (-74.0, -17.0), "west", 22, step=1.7)
    return [m.finish()]


def cloud_sea_far() -> list:
    """The cloud sea's far reach, past the near models: a pale floor and a few big low bumps round the whole place
    out to the horizon (x -150..150, z -200..110), leaving the middle (x -40..40, z -74..40) to the near models."""
    m = Model("CloudSeaFar", seed=40)
    cols = CLOUDS
    rects = [((-150.0, 150.0), (40.0, 110.0)), ((-150.0, 150.0), (-200.0, -74.0)),
             ((-150.0, -40.0), (-74.0, 40.0)), ((40.0, 150.0), (-74.0, 40.0))]
    for x, z in rects:
        m.span(x, (0.025, 0.03), z, "8d93a8")
    inner = ((-44.0, 44.0), (-74.0, 40.0))
    placed, tries = 0, 0
    while placed < 70 and tries < 3000:
        tries += 1
        px, pz = m.rng.uniform(-140.0, 140.0), m.rng.uniform(-190.0, 100.0)
        if inner[0][0] - 6 < px < inner[0][1] + 6 and inner[1][0] - 6 < pz < inner[1][1] + 6:
            continue
        r = m.rng.uniform(6.0, 10.0)
        blob(m, (px + r * 0.25, pz + r * 0.3), r * 1.08, "7a8098", y=0.032, sides=8, wobble=0.12)
        bump(m, (px, pz), r, r * m.rng.uniform(0.25, 0.35), m.rng.choice(cols), sides=8, rings=2)
        placed += 1
    return [m.finish()]


# ================================================================ things that move (landmarks with "spin")
def fog_drift() -> list:
    """A swirl of thin fog (see-through "Glass": summit_import.gd thins it to a faint mist and drops its shadow):
    six wisps round the model's middle, 1.6 to 3.6 m out, low over the ground (up to about 1.2 m). Each wisp is
    two nested soft layers, so it is thickest in its middle and fades out to its edges. The place file stands
    it past the fence or over the balds with a slow "spin", so the fog drifts round and round."""
    m = Model("FogDrift", seed=80)
    for k in range(6):
        a = k * 2 * math.pi / 6 + m.rng.uniform(-0.3, 0.3)
        d = m.rng.uniform(1.6, 3.6)
        r = m.rng.uniform(1.0, 1.7)
        y = m.rng.uniform(0.4, 0.75)
        col = m.rng.choice([FOG, "d6d2e8", "e4e6f0"])
        for layer, (grow, lift) in enumerate(((1.0, 0.0), (0.6, 0.08))):
            m.ball((math.cos(a) * d + layer * 0.15, y + lift, math.sin(a) * d), r * grow, col,
                   squash=(1.6, 0.26, 0.85), detail=7, slot=GLASS, smooth=True)
    # a hidden foot on the ground (a landmark reaches the ground), in the mist's own material: one draw
    m.span((-0.01, 0.01), (0.0, 0.01), (-0.01, 0.01), FOG, GLASS)
    return [m.finish()]


def star_sparks() -> list:
    """Star sparks: tiny four-point glints hanging in the air, 0.3 to 1.7 m up, 0.6 to 3 m round the middle
    (Glow, star blue: they twinkle into sight at dusk; by day they are small blue specks, like seeds on the wind).
    The place file turns them slowly ("spin"), so they wheel over the square and the balds at night."""
    m = Model("StarSparks", seed=81)
    for k in range(22):
        a = m.rng.uniform(0.0, 2 * math.pi)
        d = m.rng.uniform(0.6, 3.0)
        y = m.rng.uniform(0.3, 1.7)
        r = m.rng.uniform(0.035, 0.06)
        x, z = math.cos(a) * d, math.sin(a) * d
        glint(m, (x, y, z), r, STARGLOW)
    # a hidden foot on the ground (a landmark reaches the ground), in the sparks' own material: one draw
    m.span((-0.005, 0.005), (0.0, 0.005), (-0.005, 0.005), SHADE, GLOW)
    return [m.finish()]


# ================================================================ flat ground details
def needles(m: Model, x: tuple, z: tuple, count: int) -> None:
    for i in range(count):
        blob(m, (m.rng.uniform(*x), m.rng.uniform(*z)), m.rng.uniform(0.6, 1.1), m.rng.choice(["3d4a2a", "465030", "35422a"]),
             sides=8)


PETALS = ["c2408a", "e07ab5", "8a3fa8", "b06fd0", "f2a6c8", "f7eef4"]


def one_petal(m: Model, x: float, z: float, y: float = GROUND + 0.003) -> None:
    """One rhododendron petal lying flat: a small rounded kite, turned any way."""
    a = m.rng.uniform(0.0, math.pi)
    r = m.rng.uniform(0.04, 0.07)
    c, s = math.cos(a), math.sin(a)
    pts = [(1.0, 0.0), (0.2, 0.55), (-0.9, 0.0), (0.2, -0.55)]
    bm = bmesh.new()
    vs = [bm.verts.new(at(x + (px * c - pz * s) * r, y, z + (px * s + pz * c) * r)) for px, pz in pts]
    f = bm.faces.new(vs)
    f.normal_update()
    if f.normal.z < 0:
        f.normal_flip()
    m.add(bm, m.rng.choice(PETALS))


def petal(m: Model, drifts: list, each: int) -> None:
    """Petal drifts: for each (x, z, reach) a soft scatter thinning out east (downwind) of x, z."""
    for (x, z, reach) in drifts:
        for k in range(each):
            d = abs(m.rng.gauss(0.0, reach * 0.5))
            one_petal(m, x + d, z + m.rng.gauss(0.0, reach * 0.3))


def town_ground() -> list:
    m = Model("TownGround", seed=40)
    # the square's star mosaic at (0, -1): a slate ring, an eight-point gold star of slate pieces, a dark middle
    cx, cz = 0.0, -1.0
    bm_ring = 28
    for i in range(bm_ring):
        a0, a1 = 2 * math.pi * i / bm_ring, 2 * math.pi * (i + 1) / bm_ring
        pts = [(cx + math.cos(a) * r, cz + math.sin(a) * r) for a, r in ((a0, 1.25), (a0, 1.42), (a1, 1.42), (a1, 1.25))]
        m.quad_slab([(p[0], GROUND - 0.005, p[1]) for p in pts], 0.006, INDIGO if i % 2 else "2e3570")
    # small glowing star chips set in the ring, one every fourth piece
    for i in range(0, bm_ring, 4):
        a = 2 * math.pi * (i + 0.5) / bm_ring
        flat_star(m, (cx + math.cos(a) * 1.335, GROUND + 0.002, cz + math.sin(a) * 1.335), 0.07, 0.004, STARGLOW, points=4,
                  inner=0.35, slot=GLOW)
    flat_star(m, (cx, GROUND - 0.004, cz), 1.2, 0.006, "e6c35a", points=8, inner=0.42)
    # the inner star shines with cold starlight at night (Glow, star blue)
    flat_star(m, (cx, GROUND - 0.002, cz), 0.75, 0.006, STARGLOW, points=8, inner=0.45, slot=GLOW)
    blob(m, (cx, cz), 0.22, INDIGO, y=GROUND + 0.006, sides=10, wobble=0.0)
    for k in range(8):     # the star's slate joints
        a = math.pi / 2 + k * math.pi / 4
        m.rod((cx, GROUND + 0.007, cz), (cx + math.cos(a) * 1.15, GROUND + 0.007, cz - math.sin(a) * 1.15), 0.012, SLATE_DARK, sides=3)
    # spruce needles under the town's spruce groups
    needles(m, (11.0, 15.0), (-15.0, -10.5), 6)
    needles(m, (-15.5, -13.5), (-14.0, -6.0), 5)
    needles(m, (-14.4, -13.0), (2.0, 3.2), 1)
    needles(m, (-14.4, -13.2), (9.0, 10.2), 1)
    # rhododendron petals blown by the west wind: drifts on the lawns east of the domes and along the fence,
    # in the domes' own magenta, purple and blush
    drifts = [(-14.6, 12.8, 1.6), (13.0, 12.6, 1.6), (-12.6, 7.0, 1.1), (-3.2, 3.9, 0.9), (-13.0, -0.4, 1.0),
              (12.8, -1.2, 1.0), (-9.0, 15.2, 2.2), (8.0, 15.2, 2.2), (-1.0, 15.3, 1.0), (14.8, 6.0, 1.2), (-14.8, 4.5, 1.2)]
    petal(m, drifts, 26)
    # petals caught in the flagstones' joints, blown along the main street and the square
    for i in range(70):
        x = m.rng.uniform(-1.3, 1.3) if i % 2 else m.rng.uniform(-13.0, 13.0)
        z = m.rng.uniform(-14.0, 14.0) if i % 2 else m.rng.uniform(-0.6, 0.6) + m.rng.choice([-2.0, 9.8])
        one_petal(m, x, z, GROUND + 0.004)
    grassy_bank(m, (-40.0, 40.0), (17.0, 40.0), "north")
    grassy_bank(m, (17.0, 40.0), (-16.0, 17.0), "west")
    grassy_bank(m, (-40.0, -17.0), (-16.0, 17.0), "east")
    return [m.finish()]


def wild_ground() -> list:
    m = Model("WildGround", seed=41)
    # spruce needles round the shelter's and lookout's groves and along the groves outside the wild's sides
    needles(m, (-19.0, -12.0), (-44.0, -35.0), 6)
    needles(m, (14.0, 19.0), (-56.0, -50.0), 4)
    for side in (-1, 1):
        for k in range(10):
            z = -18.0 - k * 4.0
            blob(m, (side * m.rng.uniform(21.0, 23.5), z), m.rng.uniform(0.7, 1.1), m.rng.choice(["3d4a2a", "35422a"]), sides=8)
    # puddles in two hollows, a lighter rim and a sky glint
    for (x, z) in ((-2.2, -27.0), (4.8, -44.0)):
        blob(m, (x, z), 0.75, "54432f", sides=10, wobble=0.25)
        blob(m, (x, z), 0.55, "5d7690", y=GROUND + 0.003, sides=10, wobble=0.2)
        blob(m, (x + 0.15, z - 0.1), 0.18, "9fb4cc", y=GROUND + 0.006, sides=6, wobble=0.1)
        # the night sky's stars caught in the puddle (Glow, star blue: they shine at night)
        for k in range(5):
            flat_star(m, (x + m.rng.uniform(-0.35, 0.35), GROUND + 0.008, z + m.rng.uniform(-0.3, 0.3)), m.rng.uniform(0.03, 0.055),
                      0.002, STARGLOW, points=4, inner=0.35, slot=GLOW)
    # petals blown east from the gardens' domes and the trail's first domes
    petal(m, [(12.0, -30.0, 2.4), (8.0, -34.0, 1.4), (-4.0, -18.0, 1.2), (4.5, -18.2, 1.2), (17.0, -27.0, 1.0)], 18)
    # the spring pool's ring of stones (the pool is the place's water at (-16, -45), r 1.4) and its rill
    for k in range(12):
        a = 2 * math.pi * k / 12
        stone(m, (-16.0 + math.cos(a) * 1.55, -45.0 + math.sin(a) * 1.55), m.rng.uniform(0.18, 0.28), m.rng.choice([SLATE, SLATE_LIGHT]))
    rill = [(-16.9, -43.9), (-17.4, -43.0), (-17.9, -42.3), (-18.5, -41.5)]
    for (ax, az), (bx, bz) in zip(rill, rill[1:]):
        l = math.hypot(bx - ax, bz - az)
        nx, nz = -(bz - az) / l * 0.2, (bx - ax) / l * 0.2
        m.quad_slab([(ax - nx, GROUND, az - nz), (ax + nx, GROUND, az + nz), (bx + nx, GROUND, bz + nz), (bx - nx, GROUND, bz - nz)],
                    0.004, "5f8fb8")
    grassy_bank(m, (27.0, 44.0), (-74.0, -17.0), "west")
    grassy_bank(m, (-44.0, -27.0), (-74.0, -17.0), "east")
    return [m.finish()]


BUILDERS = {"summit-arch": summit_arch, "star-lookout": star_lookout, "cloudtop-ruins": cloudtop_ruins,
            "trail-shelter": trail_shelter, "garden-loop": garden_loop, "gap-cairn": gap_cairn,
            "cloud-sea-south": cloud_sea_south, "cloud-sea-side": cloud_sea_side, "cloud-sea-wild": cloud_sea_wild,
            "cloud-sea-far": cloud_sea_far,
            "town-ground": town_ground, "wild-ground": wild_ground, "fog-drift": fog_drift, "star-sparks": star_sparks}

run(BUILDERS, "SUMMIT", BUDGET)
