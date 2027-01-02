"""Builds Cinder Hollow's prop scenes: each named group of small props that
stand together (the market, the depot yard, the shop front, the foundry yard, the inn yard, the
garden...) joined into one model, so the town draws one row per scene instead of one per prop
(the world kit's budget, docs/world-kit.md "Budget"). The props are build_props.py's and
build_signs.py's own, placed as the table below puts them.

Run from the repo root, Blender 4.2 or newer (made with 5.3):
  blender -b --factory-startup --python-exit-code 1 \
      -P assets/story/places/cinder-hollow/blender/build_scenes.py -- \
      --out assets/story/places/cinder-hollow/scenes --blend-dir <scratch folder>
(HOLLOW_ONLY=name1,name2 builds only those.)

Each scene's origin is its ANCHOR (a spot in the town, metres from the place's middle as in
place.gd): place.gd puts the scene there, unturned, with one blocking box round it. Keep ANCHOR and
place.gd's "at" the same (an anchor that drifts moves the model off its blocking box, which
tests/story/test_hollow_place.gd catches).
"""

import importlib.util
import math
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hollow_kit as K  # noqa: E402


def _own(name: str) -> object:
    """Cinder Hollow's own builder module `name` by its file here (scripts/story/blender has modules of
    the same names, on the path through piece_kit)."""
    spec = importlib.util.spec_from_file_location("hollow_" + name, os.path.join(HERE, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build_props = _own("build_props")
build_signs = _own("build_signs")
build_landmarks = _own("build_landmarks")

BUDGETS = K.budgets("scenes")

## name -> (anchor (x, z), [(model, (x, z), turn, stripe colour or None)]), spots in the town.
SCENES = {
    "depot-west": ((-14.7, 12.25), [("bench", (-14.8, 11.6), 90), ("barrels", (-14.7, 13.3), 0)]),
    "depot-east": ((-5.25, 13.4), [("station-clock", (-5.1, 12.2), 0), ("luggage-cart", (-4.9, 14.7), 0),
                                   ("mailbox", (-6.1, 11.9), 0)]),
    "market": ((8.4, 13.7), [("market-stall", (4.6, 13.6), 0, K.MAPLE), ("market-stall", (8.0, 13.6), 0, K.PUMPKIN),
                             ("market-stall", (11.4, 13.6), 0, K.TEAL), ("apple-crates", (6.3, 15.0), 0),
                             ("pumpkin-pile", (9.7, 15.0), 0), ("cider-barrel", (13.8, 12.6), 0),
                             ("hand-cart", (14.0, 14.2), 90), ("a-board-apples", (3.0, 14.8), 0),
                             ("sign-market", (3.0, 12.0), 0)]),
    "carousel-yard": ((-5.45, -12.8), [("iron-ring-fence", (-9.6, -12.3), 0), ("ticket-booth", (-5.4, -14.6), 0),
                                       ("balloon-cart", (-5.0, -11.4), 0), ("string-lights", (-4.3, -12.8), 0),
                                       ("sign-carousel", (-6.0, -10.2), 0)]),
    "carousel-west": ((-14.35, -12.4), [("popcorn-cart", (-14.2, -10.6), 90), ("bench", (-14.6, -14.0), 90)]),
    "shop-front-west": ((-10.75, -3.575), [("fruit-crates", (-10.9, -3.5), 0), ("flower-buckets", (-12.6, -3.4), 0),
                                           ("boxwood", (-9.6, -3.7), 0), ("a-board-shop", (-8.7, -3.4), 0)]),
    "shop-front-east": ((-5.75, -3.6), [("boxwood", (-6.1, -3.6), 0), ("gumball-machine", (-5.2, -3.5), 0)]),
    "shop-side": ((-13.575, -7.675), [("bicycle", (-13.6, -7.2), 90), ("sack-trolley", (-13.6, -8.8), 0)]),
    "foundry-west": ((3.35, -11.275), [("anvil-stump", (3.0, -9.0), 0), ("rails", (3.4, -12.6), 90),
                                       ("ore-cart", (3.4, -12.6), 90)]),
    "foundry-east": ((11.675, -4.0), [("sign-hot", (11.2, -4.2), 0), ("rain-barrel", (12.2, -4.0), 0)]),
    "foundry-side": ((14.1, -9.4), [("coal-pile", (14.0, -11.0), 0), ("tool-crate", (14.0, -7.4), 0)]),
    "inn-yard": ((13.3, 4.675), [("stagecoach", (13.4, 4.6), 90), ("hitching-post", (12.2, 1.6), 0),
                                 ("water-trough", (14.4, 1.6), 0), ("hay-bale", (14.8, 7.8), 0)]),
    "inn-front": ((6.77, 7.72), [("barrels", (6.2, 7.9), 0), ("boxwood", (7.6, 7.7), 0)]),
    "garden": ((-13.6, 4.125), [("parterre", (-13.6, 2.6), 0), ("sundial", (-12.8, 6.4), 0),
                                ("garden-bench", (-14.6, 6.4), 90)]),
    # Ash Trail: the trailhead by the arch, the ranger camp in the woods
    # below Wolf Watch, Dome View (the lookout at the upper bend, its scope on the Star Dome) and the mossy log.
    # A fifth number lifts a member off the ground (onto the deck).
    "trailhead": ((-4.2, -19.9), [("map-board", (-3.9, -19.6), 0), ("bench", (-4.7, -21.2), 90),
                                  ("fern", (-4.7, -18.5), 0), ("leaf-litter", (-3.9, -18.6), 40)]),
    "camp": ((14.4, -37.6), [("fire-ring", (14.4, -37.0), 0), ("log-seat", (13.4, -36.5), 65),
                             ("log-seat", (15.5, -36.35), -55), ("tent", (13.9, -39.0), 180),
                             ("camp-lantern", (15.6, -38.6), 200), ("fern", (15.2, -39.5), 30)]),
    "dome-view": ((6.0, -44.4), [("lookout-deck", (6.0, -44.4), 0), ("scope", (6.9, -45.0), 137, None, 0.37),
                                 ("bench", (5.3, -44.0), 180, None, 0.37)]),
    "fern-log": ((8.8, -27.0), [("mushroom-log", (8.8, -27.0), 10), ("fern", (7.6, -27.5), 0),
                                ("fern", (10.0, -26.6), 70)]),
}


def _member(model: str, stripe: tuple | None) -> object:
    if model in build_signs.BUILDERS:
        return build_signs.BUILDERS[model](model)
    if model == "rails":  # a landmark model (the railway's piece): the ore cart's short track
        return build_landmarks.BUILDERS[model](model)
    if stripe is not None:
        return build_props.market_stall(model, stripe=stripe)
    return build_props.BUILDERS[model](model)


def scene(name: str) -> object:
    anchor, members = SCENES[name]
    parts = []
    for entry in members:
        model, (x, z), turn = entry[0], entry[1], entry[2]
        stripe = entry[3] if len(entry) > 3 else None
        lift = entry[4] if len(entry) > 4 else 0.0
        ob = _member(model, stripe)
        ob.rotation_euler = (0.0, 0.0, math.radians(turn))
        ob.location = K.g(x - anchor[0], lift, z - anchor[1])
        parts.append(ob)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    return joined


BUILDERS = {name: scene for name in SCENES}

if __name__ == "__main__":
    K.run(BUILDERS, BUDGETS)
