"""Small animals for the four towns. As in build_hearth_props.py, +X is the nose, Z is up.
One mesh and one paint per prop. The gulls open their wings together.

  blender -b --factory-startup --python-exit-code 1 -P scripts/story/blender/build_town_animals.py -- \
      --out assets/story/props --blend-dir <scratch folder>
"""

import argparse
import os
import sys

from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_props as bp  # noqa: E402
from build_hearth_props import lin  # noqa: E402

INK = "25213a"
CREAM = "fff2cc"
GOLD = "ffad29"


def oval(at, size, colour, tilt=0.0, detail=1):
    part = bp.ball(1.0, (0, 0, 0), lin(colour), detail=detail)
    shape = Matrix.Translation(at) @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Diagonal((*size, 1.0))
    for v in part.bm.verts:
        v.co = shape @ v.co
    return part


def stem(a, b, r, tip, colour, sides=5):
    way = Vector(b) - Vector(a)
    return bp.tube(r, tip, way.length, a, lin(colour), sides, way.to_track_quat("Z", "Y").to_matrix())


def bird(gull=False, flying=False):
    back, chest, head = ("faf8ea", "fff7e4", "fffdf4") if gull else ("3063ae", "ff9346", "4489da")
    wing, tip = ("a0b4cb", "36435b") if gull else ("245198", "192d60")
    feet = GOLD if gull else "693e32"
    parts = [
        oval((0, 0, .246), (.25, .145, .144), back, -.16, 2),
        oval((.083, 0, .207), (.168, .134, .119), chest, -.36, 2),
        oval((.165, 0, .396), (.138, .128, .137), head, detail=2),
        oval((-.259, 0, .255), (.172, .084, .033), tip, .24),
        stem((.26, 0, .385), (.44 if gull else .37, 0, .37), .054, .016, GOLD, 7),
    ]
    for s in (-1, 1):
        parts.append(oval((.211, .112*s, .417), (.034, .02, .036), INK))
        parts.append(oval((.223, .127*s, .43), (.011, .009, .011), "ffffff"))
        if flying:
            parts.append(oval((0, .29*s, .314), (.153, .33, .039), wing, -.12, 2))
            parts.append(stem((0, .49*s, .31), (-.19, .85*s, .397), .094, .009, tip))
        else:
            parts.append(oval((-.071, .108*s, .267), (.196, .064, .102), wing, .06))
            parts.append(stem((0, .058*s, .151), (0, .058*s, .018), .024, .016, feet))
            parts.append(oval((.028, .058*s, .019), (.062, .037, .021), feet))
    return parts


def crab():
    shell, claw, legs = "ed452a", "ff6a36", "bd3225"
    parts = [oval((0, 0, .143), (.151, .215, .113), shell, detail=2),
             oval((.036, 0, .102), (.125, .196, .063), "ffad64")]
    for s in (-1, 1):
        for i in (-1, 0, 1):
            knee = (.115*i, .249*s, .119)
            parts.append(stem((.074*i, .119*s, .116), knee, .036, .027, legs, 4))
            parts.append(stem(knee, (.147*i, .296*s, .008), .032, .01, shell, 4))
        parts.append(oval((.101, .083*s, .226), (.044, .042, .069), CREAM))
        parts.append(oval((.131, .083*s, .248), (.027, .034, .038), INK))
        parts.append(stem((.07, .12*s, .126), (.182, .237*s, .235), .038, .05, legs))
        parts.append(oval((.19, .24*s, .235), (.086, .078, .078), claw))
        for way in (-1, 1):
            parts.append(stem((.19, .24*s + .04*way, .24), (.204, .24*s + .058*way, .349), .045, .012, claw))
    return parts


def lizard():
    green, pale, stripe = "52b647", "cae764", "1c735d"
    parts = [
        oval((0, 0, .087), (.228, .098, .08), green, detail=2),
        oval((.21, 0, .13), (.14, .11, .105), green, detail=2),
        oval((.234, 0, .1), (.126, .103, .062), pale),
        stem((-.119, 0, .082), (-.316, .035, .06), .069, .037, green, 7),
        stem((-.305, .034, .06), (-.52, -.05, .028), .038, .006, stripe, 7),
    ]
    for s in (-1, 1):
        parts.append(oval((.236, .087*s, .178), (.051, .04, .05), GOLD))
        parts.append(oval((.249, .114*s, .182), (.028, .021, .035), INK))
        for x in (-.12, .114):
            parts.append(stem((x, .041*s, .088), (x-.034, .152*s, .025), .032, .023, stripe))
            parts.append(oval((x, .153*s, .021), (.064, .036, .023), pale))
    for i in range(4):
        parts.append(oval((-.155+i*.074, 0, .15-.006*(i-2)**2), (.021, .041, .013), pale))
    return parts


def hare():
    fur, shade = "fffaf0", "c9d0eb"
    parts = [
        oval((-.045, 0, .238), (.258, .166, .203), fur, -.1, 2),
        oval((.149, 0, .422), (.171, .157, .162), fur, detail=2),
        oval((-.31, 0, .242), (.089, .087, .087), fur),
        oval((.275, 0, .385), (.082, .095, .069), fur),
        oval((.349, 0, .399), (.025, .033, .022), "ac565b"),
    ]
    for s in (-1, 1):
        tilt = -.22 if s == 1 else -.47
        parts.append(oval((.217, .136*s, .464), (.047, .031, .049), INK))
        parts.append(oval((.236, .158*s, .482), (.014, .012, .014), fur))
        parts.append(oval((-.138, .102*s, .192), (.169, .109, .159), shade, detail=2))
        parts.append(oval((-.062, .123*s, .054), (.141, .073, .059), fur))
        parts.append(oval((.135, .076*s, .116), (.066, .059, .137), fur, -.18))
        parts.append(oval((.087, .082*s, .677), (.065, .06, .238), fur, tilt, 2))
        parts.append(oval((.123, .093*s, .679), (.036, .046, .169), "ef958c", tilt))
    return parts


def bee():
    parts = [oval((0, 0, 0), (.114, .069, .071), GOLD, detail=2),
             oval((-.036, 0, 0), (.025, .075, .077), INK),
             oval((.074, 0, .005), (.053, .065, .067), INK)]
    for s in (-1, 1):
        parts.append(oval((-.025, .066*s, .071), (.072, .066, .031), "ddf8ff", .45))
    return parts


def leaf():
    return [oval((0, 0, 0), (.154, .085, .022), "ffb532", -.12),
            stem((-.196, 0, -.04), (.057, 0, .031), .009, .005, "ad581e", 4)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--blend-dir", required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    for folder in (args.out, args.blend_dir):
        os.makedirs(folder, exist_ok=True)
    for name, build in {"gull": lambda: bird(True), "gull-glide": lambda: bird(True, True),
                        "crab": crab, "lizard": lizard, "hill-bird": bird, "wind-leaf": leaf,
                        "bee": bee, "snow-hare": hare}.items():
        bp.clear_scene()
        parts = build()
        # Join cuts off faces below the ground. Keep the underside of things that turn in the air.
        flying = name in ("wind-leaf", "bee")
        if flying:
            for part in parts:
                for v in part.bm.verts:
                    v.co.z += 0.2
        model = bp.join(name, parts)
        if flying:
            model.data.transform(Matrix.Translation((0, 0, -0.2)))
        bp.export(model, args.out, args.blend_dir)


if __name__ == "__main__":
    main()
