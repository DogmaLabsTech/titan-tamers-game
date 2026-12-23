"""The gyms' centrepieces, in room_kit's Godot metres: one for each type, smooth and chunky, made to
stand on the plinths in the hall's corners (gym_parts.plinth; their foot is at zero). build_gym.py
(--only props) bakes and exports them; GymLife stands the gym's own on every plinth, turns the parts
in TURNS and lights the hearth."""

import math

from gym_parts import emblem_outline
from mathutils import Matrix
from room_kit import C, at

STONE, STONE_LIGHT, GOLD, WOOD, SOIL = C("9d958a"), C("d3ccbd"), C("cf9a2e"), C("7a4d2c"), C("4a3020")
LEAVES = (C("4f8f2c"), C("66a636"), C("7fbb45"))
PINK, CREAM, POT = C("ee8fae"), C("fff2dc"), C("c4724a")
WATER, WATER_LIGHT, WATER_DEEP = C("58b9e2"), C("a9e2f4"), C("2f86c4")
YELLOW, VIOLET, WHITE, CLOUD = C("f3c22c"), C("6a62b8"), C("f4f1ea"), C("dfe5f3")
HEARTH = (C("6d6361"), C("857a74"), C("5b5458"))
NIGHT = C("2f3a86")
PLANET, PLANET_BAND, MOON = C("8a6ad8"), C("c9a7f0"), C("e6e0f4")

# The parts that turn: [the middle they turn about (x, up, south), how they lean (degrees about x, then
# about the way south)]. The pinwheel turns about the way it faces, the planet about its own up.
TURNS = {"Storm": ((0.0, 0.84, 0.1), -38.0, 0.0), "Cosmic": ((0.0, 0.74, 0.0), 14.0, -20.0)}


def spread_over(count, low=0.15):
    """`count` ways out of a ball's middle, evenly over its top and sides (up at least `low`)."""
    out = []
    for i in range(count):
        up = 1.0 - (1.0 - low) * (i + 0.5) / count
        turn = i * 2.39996
        flat = math.sqrt(max(0.0, 1.0 - up * up))
        out.append((flat * math.cos(turn), up, flat * math.sin(turn)))
    return out


def nature(k):
    """A little blossom tree in a pot."""
    k.lathe([(0, 0), (0.2, 0), (0.24, 0.03), (0.29, 0.2), (0.32, 0.22), (0.32, 0.27), (0.28, 0.28), (0.27, 0.25), (0, 0.25)], POT, seg=22)
    k.lathe([(0, 0.2), (0.275, 0.2), (0.2, 0.275), (0, 0.29)], SOIL, seg=16)
    k.tube([at(0, 0.24, 0), at(0.03, 0.42, 0), at(0.0, 0.66, 0)], [0.075, 0.055, 0.05], WOOD, sides=8)
    crowns = [((0.0, 0.93, -0.03), 0.33, LEAVES[1], 20), ((-0.25, 0.74, 0.05), 0.22, LEAVES[0], 14),
              ((0.25, 0.77, 0.04), 0.23, LEAVES[2], 14), ((0.0, 0.7, 0.2), 0.2, LEAVES[0], 14)]
    for c, r, colour, seg in crowns:
        k.ball(c, r, colour, sq=(1.0, 0.92, 1.0), seg=seg)
    for (c, r, _colour, _seg), count in zip(crowns, (8, 3, 3, 3)):
        for i, way in enumerate(spread_over(count, 0.3)):
            spot = (c[0] + way[0] * r, c[1] + way[1] * r * 0.92, c[2] + way[2] * r)
            k.ball(spot, 0.052, PINK if i % 3 else CREAM, sq=(1.0, 0.8, 1.0), seg=8)


def water(k):
    """A fountain read from above: a wide bowl of water, a small one over it running over, a drop on top."""
    k.lathe([(0, 0), (0.24, 0), (0.26, 0.04), (0.15, 0.1), (0.14, 0.14), (0.32, 0.2), (0.46, 0.31), (0.49, 0.37), (0.48, 0.41), (0.42, 0.4),
             (0.38, 0.33), (0, 0.31)], STONE_LIGHT, seg=28)
    k.lathe([(0.445, 0.4), (0.455, 0.385), (0.495, 0.385), (0.5, 0.41), (0.475, 0.43), (0.445, 0.4)], GOLD, seg=28)
    # The water: rings of ripple round where it falls in.
    k.lathe([(0, 0.32), (0.41, 0.355), (0.415, 0.37), (0.35, 0.375), (0, 0.375)], WATER, seg=28)
    for r0, r1 in ((0.33, 0.365), (0.24, 0.28)):
        k.lathe([(r0, 0.37), (r1, 0.37), ((r0 + r1) / 2, 0.386), (r0, 0.37)], WATER_LIGHT, seg=28)
    k.lathe([(0, 0.33), (0.1, 0.36), (0.06, 0.46), (0.06, 0.53), (0.2, 0.61), (0.235, 0.66), (0.215, 0.675), (0, 0.65)], STONE_LIGHT, seg=22)
    k.lathe([(0.0, 0.64), (0.205, 0.672), (0.0, 0.69)], WATER, seg=22)
    # Running over: streams falling from the small bowl's edge into the wide one, foam where they land.
    for i in range(9):
        a = math.pi / 2 + 2 * math.pi * i / 9
        way = ((0.2, 0.68), (0.25, 0.675), (0.285, 0.61), (0.305, 0.5), (0.315, 0.37))
        k.tube([at(r * math.cos(a), up, r * math.sin(a)) for r, up in way], [0.028, 0.036, 0.034, 0.03, 0.036], WATER_LIGHT if i % 2 else WATER, sides=6)
        k.ball((0.32 * math.cos(a), 0.385, 0.32 * math.sin(a)), 0.055, WHITE, sq=(1.0, 0.5, 1.0), seg=8)
    k.lathe([(0.15, 0.678), (0.185, 0.683), (0.168, 0.695), (0.15, 0.678)], WATER_LIGHT, seg=22)
    k.lathe([(0, 0.66), (0.07, 0.675), (0.12, 0.735), (0.13, 0.8), (0.112, 0.87), (0.072, 0.95), (0.032, 1.02), (0, 1.07)], WATER_DEEP, seg=18)
    k.ball((-0.055, 0.83, 0.095), 0.03, WHITE, sq=(0.8, 1.5, 0.5), seg=8)


def fire(k):
    """A camp fire's stones and logs (its fire is the game's own)."""
    k.lathe([(0, 0), (0.4, 0), (0.36, 0.06), (0, 0.09)], SOIL, seg=20)
    for i in range(9):
        a = 2 * math.pi * i / 9
        k.ball((0.36 * math.cos(a), 0.07 + 0.015 * (i % 2), 0.36 * math.sin(a)), 0.13 + 0.012 * (i % 3), HEARTH[i % 3],
               sq=(1.1 - 0.15 * (i % 2), 0.75 + 0.1 * (i % 3), 0.95), seg=14, lumpy=0.16, ground=0.0)
    for i in range(5):
        a = 0.4 + 2 * math.pi * i / 5
        foot, top = at(0.25 * math.cos(a), 0.06, 0.25 * math.sin(a)), at(-0.06 * math.cos(a), 0.4, -0.06 * math.sin(a))
        k.tube([foot, (foot + top) / 2, top], [0.058, 0.055, 0.045], WOOD, sides=8)


def storm(k):
    """The pinwheel's stand, out of one bank of cloud."""
    k.lathe([(0, 0), (0.36, 0), (0.41, 0.05), (0.38, 0.13), (0.24, 0.2), (0, 0.23)], CLOUD, seg=20)
    for i, (r, up) in enumerate(((0.17, 0.09), (0.15, 0.07), (0.18, 0.1), (0.145, 0.07), (0.165, 0.09), (0.15, 0.08))):
        a = 0.35 + i * math.pi / 3
        k.ball((0.27 * math.cos(a), up, 0.27 * math.sin(a)), r, CLOUD, sq=(1.15, 0.9, 1.15), seg=12, ground=0.0)
    k.ball((0.02, 0.17, 0.0), 0.2, CLOUD, sq=(1.2, 0.8, 1.1), seg=14, ground=0.0)
    k.lathe([(0, 0.25), (0.045, 0.25), (0.038, 0.84), (0.05, 0.87), (0, 0.9)], GOLD, seg=12)


def storm_turns(k):
    """Its wheel, facing south about zero: a paper pinwheel's four sails, each folded over to the middle."""
    sail = [(0.02, -0.02), (0.44, -0.035), (0.485, -0.01), (0.47, 0.03), (0.36, 0.25), (0.315, 0.29), (0.27, 0.27)]
    fold = [(0.02, -0.02), (0.44, -0.035), (0.485, -0.01), (0.45, 0.03), (0.2, 0.085)]
    for i in range(4):
        m = Matrix.Rotation(-i * math.pi / 2, 4, "Y")
        k.prism(sail, 0.024, (YELLOW, VIOLET)[i % 2], m, paint="plain", clip=True)
        k.prism(fold, 0.022, WHITE, m @ Matrix.Translation((0.0, -0.02, 0.0)) @ Matrix.Rotation(0.1, 4, "X"), paint="plain", clip=True)
    k.ball((0, 0, 0.045), 0.07, GOLD, sq=(1.0, 1.0, 0.7), seg=14)


def cosmic(k):
    """The planet's stand, with two stars beside it."""
    k.lathe([(0, 0), (0.24, 0), (0.26, 0.03), (0.22, 0.07), (0.07, 0.12), (0.05, 0.2), (0.05, 0.38), (0.1, 0.45), (0, 0.47)], NIGHT, seg=22)
    for x, s, up in ((-0.36, 0.1, 0.42), (0.37, 0.14, 0.32)):
        k.tube([at(x * 0.4, 0.04, s * 0.5), at(x * 0.9, up * 0.5, s), at(x, up, s)], 0.014, GOLD, sides=6)
        k.prism(emblem_outline("cosmic", 0.22, 6), 0.045, YELLOW, Matrix.Translation(at(x, up + 0.07, s - 0.02)), paint="plain", clip=True)


def cosmic_turns(k):
    """The ringed planet about zero, a small moon on its ring."""
    r = 0.27
    k.ball((0, 0, 0), r, PLANET, seg=22)
    for low, high in ((-0.45, -0.2), (0.12, 0.3), (0.62, 0.78)):
        arc = [low + (high - low) * i / 3 for i in range(4)]
        k.lathe([((r - 0.02) * math.cos(low), (r - 0.02) * math.sin(low))] + [((r + 0.004) * math.cos(a), (r + 0.004) * math.sin(a)) for a in arc]
                + [((r - 0.02) * math.cos(high), (r - 0.02) * math.sin(high)), ((r - 0.02) * math.cos(low), (r - 0.02) * math.sin(low))],
                PLANET_BAND, seg=22)
    k.lathe([(0.35, -0.012), (0.49, -0.012), (0.5, 0.0), (0.49, 0.012), (0.35, 0.012), (0.34, 0.0), (0.35, -0.012)], GOLD, seg=48)
    k.ball((0.42, 0.0, 0.0), 0.062, MOON, seg=12)


# In the order they are baked: each one's name in props.glb (GymLife.LOOKS "piece"; the turning part's
# with "Turns" after it).
PIECES = (("Nature", nature), ("Water", water), ("Fire", fire), ("Storm", storm), ("Cosmic", cosmic),
          ("StormTurns", storm_turns), ("CosmicTurns", cosmic_turns))
