"""Builds the hats of Cinder Hollow's townspeople and trainers in headless
Blender: flat cap, boater, peaked cap, sunhat, ranger hat, beanie and star cap, each under 300 triangles.

Run from the repo root, Blender 4.2 or newer (made with 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/story/places/cinder-hollow/blender/build_hats.py -- \
      --out assets/story/places/cinder-hollow/hats --blend-dir <scratch folder>

Each hat's origin is the tamer's head centre (scripts/story/blender/tamer_body.py, HEAD_CENTRE; the
skull's half sizes are HEAD_HALF = 0.112 x 0.122 x 0.138 m), so a hat put on the "head" bone's
attachment at that point sits on the skull in place of the tamer's own cap. The face looks to Godot -z
(Blender +Y, as the tamer), so peaks and brims' fronts point that way.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hollow_kit as K  # noqa: E402
from hollow_kit import hexc  # noqa: E402

## The band sits round the head this high above its centre, this wide (a little over the skull).
BAND_Y = 0.06
BAND_R = 0.128


def visor(p, width, depth, y, z, tilt, cloth, seam):
    """A rounded bill with a bound front edge, within the old rectangular peak."""
    turn = K.Matrix.Rotation(math.radians(-tilt), 4, "X")
    curve = [(-1, -1), (-1, 0.26), (-0.81, 0.74), (-0.5, 0.96), (0, 1),
             (0.5, 0.96), (0.81, 0.74), (1, 0.26), (1, -1)]
    outline = [(x * width / 2, d * depth / 2) for x, d in curve]
    p.gprism(outline, 0.012, 0.006, cloth)
    # Turn the outline flat, then tip the bill down towards the eyes.
    pose = K.Matrix.Translation(K.g(0, y, z)) @ turn @ K.Matrix.Rotation(-math.pi / 2, 4, "X")
    p.parts[-1][0].data.transform(pose)
    for i in range(1, 7):
        a, b = outline[i:i + 2]
        patch = [a, b, (b[0] * 0.94, b[1] - 0.006), (a[0] * 0.94, a[1] - 0.006)]
        p.gmesh([(x, min(d, depth / 2 - 0.0003), 0.0069) for x, d in patch], [(3, 2, 1, 0)], [seam] * 4)
        p.parts[-1][0].data.transform(pose)


def binding(p, radius, y, wide, colour):
    """A flat ribbon just above a brim, in the same sixteen sections."""
    points, faces = [], []
    for k in range(16):
        a = math.tau * k / 16
        for r in (radius - wide, radius):
            points.append((r * math.cos(a), y, r * math.sin(a)))
        i = k * 2
        faces.append((i, (i + 2) % 32, (i + 3) % 32, i + 1))
    p.gmesh(points, faces, [colour, K.mix(colour, K.GOLD, 0.5)] * 16)


def finish(p):
    """Shade the cloth towards the band and soften the rounded crowns."""
    for ob, _ in p.parts:
        mesh = ob.data
        paint = mesh.color_attributes["Color"].data
        for loop in mesh.loops:
            x, y, z = mesh.vertices[loop.vertex_index].co
            c = paint[loop.index].color
            light = 0.78 + min(0.33, max(z - 0.04, 0) * 3.3) - x * 0.29
            paint[loop.index].color = (*[min(1, v * light) for v in c[:3]], 1)
    p.smooth = True
    return p.finish()


def flat_cap(name):
    """The mill worker's grey flat cap: a low soft crown pulled forward and a short peak."""
    p = K.KPiece(name)
    p.gball(0.14, (0, BAND_Y + 0.03, -0.01), hexc("626778"), detail=2, squash=0.55, stretch=(1.0, 1.12))
    p.gcyl(BAND_R + 0.004, BAND_R + 0.004, 0.03, (0, BAND_Y - 0.005, 0), hexc("3B3843"), sides=14)
    visor(p, 0.2, 0.09, BAND_Y, -0.165, 8, hexc("343440"), K.WOOD_LIGHT)
    p.gball(0.012, (0, BAND_Y + 0.105, 0.0), hexc("3B3843"), detail=0)
    return finish(p)


def boater(name):
    """The carousel keeper's straw boater: a flat-topped crown, a red band and a stiff round brim."""
    p = K.KPiece(name)
    straw = hexc("E2C77E")
    p.gcyl(BAND_R + 0.022, BAND_R + 0.022, 0.008, (0, BAND_Y, 0), straw, sides=16)
    p.gcyl(0.21, 0.21, 0.01, (0, BAND_Y - 0.005, 0), straw, sides=16)
    p.gcyl(BAND_R + 0.005, BAND_R, 0.085, (0, BAND_Y, 0), straw, sides=16)
    p.gcyl(BAND_R + 0.008, BAND_R + 0.006, 0.03, (0, BAND_Y + 0.005, 0), K.MAPLE, sides=16)
    binding(p, 0.207, 0.066, 0.012, K.MAPLE)
    return finish(p)


def peaked_cap(name):
    """The conductor's navy peaked cap: a stiff crown wider at the top, a gold band and badge, a black peak."""
    p = K.KPiece(name)
    navy = hexc("28324E")
    p.gcyl(BAND_R + 0.002, BAND_R + 0.022, 0.08, (0, BAND_Y, 0), navy, sides=14)
    p.gcyl(BAND_R + 0.024, BAND_R + 0.02, 0.012, (0, BAND_Y + 0.08, 0), navy, sides=14)
    p.gcyl(BAND_R + 0.005, BAND_R + 0.006, 0.02, (0, BAND_Y + 0.005, 0), K.GOLD, sides=14)
    p.gprism([(-0.027, 0.128), (0.027, 0.128), (0.021, 0.101), (0, 0.089), (-0.021, 0.101)],
             0.013, -0.138, K.GOLD)
    p.gcyl(0.011, 0.011, 0.005, (0, 0.112, -0.155), K.MAPLE, sides=6, axis="south")
    visor(p, 0.19, 0.075, BAND_Y - 0.004, -0.158, 14, hexc("171827"), K.GOLD)
    return finish(p)


def sunhat(name):
    """The gardener's wide sunhat: a soft crown, a wide floppy brim and a flower on the band."""
    p = K.KPiece(name)
    straw = hexc("EAD8A0")
    p.gball(0.135, (0, BAND_Y + 0.02, 0), straw, detail=2, squash=0.65)
    p.gcyl(0.3, 0.27, 0.014, (0, BAND_Y - 0.01, 0), straw, sides=16)
    p.gcyl(BAND_R + 0.01, BAND_R + 0.01, 0.025, (0, BAND_Y, 0), K.LEAF_GREEN, sides=10)
    binding(p, 0.266, 0.065, 0.02, K.LEAF_GREEN)
    for k in range(4):
        a = k * 2 * math.pi / 4
        x, y = 0.105 + 0.027 * math.cos(a), BAND_Y + 0.032 + 0.027 * math.sin(a)
        p.gcyl(0.019, 0.015, 0.035, (x, y, -0.105), hexc("E74E79"), sides=4, axis="south")
    p.gball(0.017, (0.105, BAND_Y + 0.029, -0.107), K.GOLD, detail=0)
    return finish(p)


def ranger_hat(name):
    """The ranger's wide flat-brimmed hat with a pinched crown and a dark band. The crown is round all the way
    up: with four flat sides it would cut into the hair."""
    p = K.KPiece(name)
    binding(p, 0.256, 0.067, 0.014, K.WOOD_DARK)
    p.gcyl(0.024, 0.024, 0.009, (0, 0.087, -0.146), K.BRASS, sides=6, axis="south")
    p.gprism([(-0.014, 0.079), (0, 0.103), (0.014, 0.079)], 0.003, -0.146, K.LEAF_GREEN)
    khaki = hexc("A88A5A")
    p.gcyl(0.26, 0.26, 0.012, (0, BAND_Y - 0.006, 0), khaki, sides=16)
    p.gcyl(BAND_R + 0.008, 0.09, 0.105, (0, BAND_Y, 0), khaki, sides=14)
    p.gcyl(BAND_R + 0.012, BAND_R + 0.01, 0.022, (0, BAND_Y + 0.004, 0), hexc("4A3A28"), sides=16)
    return finish(p)


def beanie(name):
    """The camper kid's red beanie: a snug knitted dome, a rolled cuff and a small bobble."""
    p = K.KPiece(name)
    red = hexc("B8322A")
    p.gball(0.134, (0, BAND_Y, 0), red, detail=2, squash=0.845, floor=BAND_Y - 0.02)
    # Colour the middle of the cuff between two dark rolls.
    points, colours, faces = [], [], []
    for i in range(12):
        a = math.tau * i / 12
        for y, r, c in ((0.04, 0.14, "742032"), (0.053, 0.139, "af2431"),
                        (0.056, 0.14, "ffcb69"), (0.064, 0.14, "ffc266"),
                        (0.067, 0.139, "992131"), (0.075, 0.14, "bc3441"),
                        (0.075, 0.12, "df4641")):
            points.append((r * math.cos(a), y, r * math.sin(a)))
            colours.append(hexc(c))
        for j in range(6):
            a0, b0 = 7 * i + j, 7 * ((i + 1) % 12) + j
            faces.append((a0, a0 + 1, b0 + 1, b0))
    p.gmesh(points, faces, colours)
    p.gball(0.03, (0, BAND_Y + 0.13, 0), K.CREAM, detail=1)
    return finish(p)


def star_cap(name):
    """The stargazer's deep violet cap with a gold star on its front and a short peak."""
    p = K.KPiece(name)
    violet = hexc("4A3A78")
    p.gball(0.136, (0, BAND_Y + 0.0, 0.0), violet, detail=2, squash=0.72, floor=BAND_Y - 0.01)
    visor(p, 0.18, 0.09, BAND_Y - 0.004, -0.165, 10, violet, K.GOLD)
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = 0.035 if k % 2 == 0 else 0.015
        pts.append((r * math.cos(a), BAND_Y + 0.05 + r * math.sin(a)))
    p.gprism(pts, 0.011, -0.124, K.GOLD)
    for v in p.parts[-1][0].data.vertices:
        v.co.y -= 0.64 * (v.co.z - 0.106)
    return finish(p)


BUILDERS = {"flat-cap": flat_cap, "boater": boater, "peaked-cap": peaked_cap, "sunhat": sunhat,
            "ranger-hat": ranger_hat, "beanie": beanie, "star-cap": star_cap}
BUDGETS = K.budgets("hats")

if __name__ == "__main__":
    K.run(BUILDERS, BUDGETS)
