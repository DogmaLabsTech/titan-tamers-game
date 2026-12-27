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


def crown(p, r_low, r_top, y0, height, color, sides=12, squash_x=1.0):
    p.gcyl(r_low, r_top, height, (0, y0, 0), color, sides=sides)


def flat_cap(name):
    """The mill worker's grey flat cap: a low soft crown pulled forward and a short peak."""
    p = K.KPiece(name)
    p.gball(0.14, (0, BAND_Y + 0.03, -0.01), hexc("6E6E6A"), detail=2, squash=0.55, stretch=(1.0, 1.12))
    p.gcyl(BAND_R + 0.004, BAND_R + 0.004, 0.03, (0, BAND_Y - 0.005, 0), hexc("5A5A56"), sides=14)
    p.gbox((0.2, 0.012, 0.09), (0, BAND_Y + 0.0, -0.165), hexc("5A5A56"), tilt=K.Matrix.Rotation(math.radians(-8), 4, "X"))
    p.gball(0.012, (0, BAND_Y + 0.105, 0.0), hexc("5A5A56"), detail=0)
    return p.finish()


def boater(name):
    """The carousel keeper's straw boater: a flat-topped crown, a red band and a stiff round brim."""
    p = K.KPiece(name)
    straw = hexc("E2C77E")
    p.gcyl(BAND_R + 0.022, BAND_R + 0.022, 0.008, (0, BAND_Y, 0), straw, sides=16)
    p.gcyl(0.21, 0.21, 0.01, (0, BAND_Y - 0.005, 0), straw, sides=16)
    p.gcyl(BAND_R + 0.005, BAND_R, 0.085, (0, BAND_Y, 0), straw, sides=16)
    p.gcyl(BAND_R + 0.008, BAND_R + 0.006, 0.03, (0, BAND_Y + 0.005, 0), K.MAPLE, sides=16)
    return p.finish()


def peaked_cap(name):
    """The conductor's navy peaked cap: a stiff crown wider at the top, a gold band and badge, a black peak."""
    p = K.KPiece(name)
    navy = hexc("28324E")
    p.gcyl(BAND_R + 0.002, BAND_R + 0.022, 0.08, (0, BAND_Y, 0), navy, sides=14)
    p.gcyl(BAND_R + 0.024, BAND_R + 0.02, 0.012, (0, BAND_Y + 0.08, 0), navy, sides=14)
    p.gcyl(BAND_R + 0.005, BAND_R + 0.006, 0.02, (0, BAND_Y + 0.005, 0), K.GOLD, sides=14)
    p.gbox((0.04, 0.03, 0.01), (0, BAND_Y + 0.05, -BAND_R - 0.012), K.GOLD)
    p.gbox((0.19, 0.012, 0.075), (0, BAND_Y - 0.004, -BAND_R - 0.03), hexc("1A1A1E"),
           tilt=K.Matrix.Rotation(math.radians(-14), 4, "X"))
    return p.finish()


def sunhat(name):
    """The gardener's wide sunhat: a soft crown, a wide floppy brim and a flower on the band."""
    p = K.KPiece(name)
    straw = hexc("EAD8A0")
    p.gball(0.135, (0, BAND_Y + 0.02, 0), straw, detail=2, squash=0.65)
    p.gcyl(0.3, 0.27, 0.014, (0, BAND_Y - 0.01, 0), straw, sides=16)
    p.gcyl(BAND_R + 0.01, BAND_R + 0.01, 0.025, (0, BAND_Y, 0), K.LEAF_GREEN, sides=14)
    for k in range(4):
        a = k * 2 * math.pi / 4
        p.gball(0.018, (0.13 + 0.02 * math.cos(a), BAND_Y + 0.02 + 0.02 * math.sin(a), -0.05), hexc("E07AA0"), detail=0)
    p.gball(0.013, (0.135, BAND_Y + 0.02, -0.06), K.GOLD, detail=0)
    return p.finish()


def ranger_hat(name):
    """The ranger's wide flat-brimmed hat with a pinched crown and a dark band. The crown is round all the way
    up: with four flat sides it would cut into the hair."""
    p = K.KPiece(name)
    khaki = hexc("A88A5A")
    p.gcyl(0.26, 0.26, 0.012, (0, BAND_Y - 0.006, 0), khaki, sides=16)
    p.gcyl(BAND_R + 0.008, 0.09, 0.105, (0, BAND_Y, 0), khaki, sides=14)
    p.gcyl(BAND_R + 0.012, BAND_R + 0.01, 0.022, (0, BAND_Y + 0.004, 0), hexc("4A3A28"), sides=16)
    return p.finish()


def beanie(name):
    """The camper kid's red beanie: a snug knitted dome, a rolled cuff and a small bobble."""
    p = K.KPiece(name)
    red = hexc("B8322A")
    p.gball(0.138, (0, BAND_Y + 0.0, 0.0), red, detail=2, squash=0.82, floor=BAND_Y - 0.02)
    p.gcyl(BAND_R + 0.012, BAND_R + 0.012, 0.035, (0, BAND_Y - 0.02, 0), hexc("9A2A22"), sides=16)
    p.gball(0.03, (0, BAND_Y + 0.13, 0), K.CREAM, detail=1)
    return p.finish()


def star_cap(name):
    """The stargazer's deep violet cap with a gold star on its front and a short peak."""
    p = K.KPiece(name)
    violet = hexc("4A3A78")
    p.gball(0.136, (0, BAND_Y + 0.0, 0.0), violet, detail=2, squash=0.72, floor=BAND_Y - 0.01)
    p.gbox((0.18, 0.012, 0.09), (0, BAND_Y - 0.004, -0.165), violet, tilt=K.Matrix.Rotation(math.radians(-10), 4, "X"))
    pts = []
    for k in range(10):
        a = math.pi / 2 + k * math.pi / 5
        r = 0.035 if k % 2 == 0 else 0.015
        pts.append((r * math.cos(a), BAND_Y + 0.05 + r * math.sin(a)))
    p.gprism(pts, 0.006, -0.116, K.GOLD)
    return p.finish()


BUILDERS = {"flat-cap": flat_cap, "boater": boater, "peaked-cap": peaked_cap, "sunhat": sunhat,
            "ranger-hat": ranger_hat, "beanie": beanie, "star-cap": star_cap}
BUDGETS = K.budgets("hats")

if __name__ == "__main__":
    K.run(BUILDERS, BUDGETS)
