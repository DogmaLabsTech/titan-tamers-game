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


def trim(model):
    """Accents for the grouped versions only. The pieces stay in local prop coordinates."""
    p = K.KPiece("Detail")
    if model == "barrels":
        for x, z in ((-0.32, 0), (0.32, 0.05), (0.0, -0.4)):
            p.gcyl(0.305, 0.305, 0.038, (x, 0.14, z), K.IRON_LIGHT, sides=8)
            p.gcyl(0.25, 0.25, 0.008, (x, 0.756, z), K.WOOD_LIGHT, sides=8)
    elif model == "luggage-cart":
        for x in (-0.43, 0.03):
            p.gbox((0.054, 0.421, 0.511), (x, 0.702, 0), K.WOOD_DARK)
            p.gbox((0.07, 0.067, 0.021), (x, 0.79, 0.26), K.GOLD)
    elif model == "market-stall":
        for y in (0.14, 0.71):
            p.gbox((2.44, 0.07, 0.04), (0, y, 0.72), K.WOOD)
        for x in (-0.85, 0, 0.85):
            build_signs.diamond(p, x, 0.42, 0.715, 0.139, K.MAPLE)
    elif model == "ticket-booth":
        for y in (0.34, 0.82, 2.05):
            p.gcyl(0.71, 0.71, 0.067, (0, y, 0), K.BRASS if y > 2 else K.MAPLE, sides=10)
    elif model == "popcorn-cart":
        for x in (-0.3, -0.1, 0.1, 0.3):
            p.gbox((0.095, 0.018, 0.64), (x, 1.55, 0), K.CREAM)
        for x in (-0.3, 0.3):
            build_signs.diamond(p, x, 0.54, 0.279, 0.078, K.GOLD)
    elif model in ("tool-crate", "fruit-crates"):
        wide = model == "fruit-crates"
        for x in (-0.59, 0.59) if wide else (-0.35, 0.35):
            p.gbox((0.063, 0.38, 0.03), (x, 0.20, 0.25 if wide else 0.269), K.WOOD_DARK)
        p.gbox((0.22, 0.09, 0.02), (0, 0.25, 0.25 if wide else 0.269), K.BRASS)
    elif model == "mailbox":
        p.gpane((0, 0.724, 0.214), (0.147, 0, 0), (0, 0.078, 0), K.GOLD, K.CREAM)
        p.gmesh([(-0.146, 0.8, 0.217), (0, 0.702, 0.217), (0.146, 0.8, 0.217)],
                [(0, 1, 2)], [K.BRASS, K.WOOD, K.BRASS])
    elif model == "gumball-machine":
        for i in (0, 1, 2, 3, 4, 5, 7):
            a = math.pi * (i % 3 - 1) * 0.26
            y = 1.125 + 0.087 * (i // 3)
            p.gball(0.043, (0.17 * math.sin(a), y, 0.186 * math.cos(a)),
                    [K.TEAL, K.GOLD, K.MAPLE][(i + i // 3) % 3], detail=1)
    elif model == "sack-trolley":
        for y, z, r in ((0.38, 0.05, 0.216), (0.78, 0, 0.196)):
            p.gcyl(r, r, 0.049, (0, y, z), K.MAPLE, sides=8)
            for v in p.parts[-1][0].data.vertices:
                v.co.y = (v.co.y + z) * 0.8 - z
    elif model == "ore-cart":
        p.gcyl(0.613, 0.62, 0.056, (0, 0.808, 0), K.BRASS, sides=4)
        for x in (-0.23, 0.02, 0.24):
            p.gball(0.118, (x, 0.984, -0.12), K.IRON_LIGHT, squash=0.74, detail=1)
    elif model == "rain-barrel":
        p.gcyl(0.286, 0.286, 0.011, (0, 0.841, 0), K.TEAL, sides=10)
    elif model == "stagecoach":
        for x in (-0.58, -0.21):
            p.gbox((0.045, 0.29, 0.51), (x, 2.035, 0), K.SOOT)
        for x, r in ((-0.75, 0.55), (0.75, 0.42)):
            for z in (-0.683, 0.683):
                for angle in (0, 60, 120):
                    p.gbox((1.74 * r, 0.038, 0.009), (x, r, z), K.WOOD_LIGHT,
                           tilt=K.Matrix.Rotation(math.radians(angle), 4, "Y"))
    elif model == "parterre":
        for x in (-0.75, 0.75):
            for z in (-0.75, 0.75):
                for k in range(4):
                    a = math.pi * k / 2
                    p.gcyl(0.086, 0.118, 0.088, (x + 0.16 * math.cos(a), 0.205, z + 0.16 * math.sin(a)),
                           K.PUMPKIN if x * z > 0 else K.GOLD, sides=4)
    elif model == "tent":
        p.gprism([(-0.37, 0.013), (0, 0.7), (0.37, 0.013)], 0.009, -0.897, K.SOOT)
        for side in (-1, 1):
            p.gbeam((0, 1.08, -0.914), (side * 0.67, 0.04, -0.914), 0.036, K.GOLD, sides=4)
    elif model == "scope":
        for y, z in ((1.27, -0.184), (1.38, 0.16)):
            p.gbeam((0, y, z), (0, y + 0.014, z + 0.046), 0.18, K.TEAL_DARK, sides=8)
    elif model == "mushroom-log":
        for x in (-0.65, -0.45, 0.25, 0.75):
            p.gball(0.086, (x, 0.402, 0.14), K.LEAF_GREEN, detail=1, squash=0.72)
    return p.finish() if p.parts else None


def brush(ob, model):
    """Broad painted light over timber and foliage. Leave lamp and beam colours alone."""
    mesh = ob.data
    paint = mesh.color_attributes["Color"].data
    top = max(v.co.z for v in mesh.vertices)
    # The kit made the map lettering flat at the origin. Turn stray glyphs out
    # towards the reader and lift them slightly off the board to avoid flicker.
    if model in ("map-board", "lookout-deck"):
        title = set()
        for face in mesh.polygons:
            x, y, h = face.center
            if model == "map-board":
                text = h > 1.1 and max(paint[face.loop_start].color[:3]) < 0.31
            else:
                text = abs(y - 1.062) < 0.0001
            if text:
                title.update(face.vertices)
                if face.normal.y > 0:
                    face.flip()
        for i in title:
            mesh.vertices[i].co += K.g(0, 0.003, 0.0036) if model == "map-board" else K.g(0, 0, 0.016)
    for face in mesh.polygons:
        # Keep the map illustration in its original colours, including the lake
        # that marks the direction of the slope in test_hollow_fixes.
        if model == "map-board" and face.center.z > 0.58:
            continue
        if mesh.materials[face.material_index].name != "Palette":
            continue
        for i in face.loop_indices:
            x, y, h = mesh.vertices[mesh.loops[i].vertex_index].co
            c = paint[i].color
            t = max(0, h / max(top, 0.1))
            wash = 0.73 + 0.34 * t + 0.069 * math.sin(x * 6 + y * 4) + 0.083 * face.normal.z
            if c[1] > c[0] > c[2]:
                wash += 0.15 * t
            paint[i].color = (*[min(1, v * wash) for v in c[:3]], 1)


def scene(name: str) -> object:
    anchor, members = SCENES[name]
    parts = []
    for entry in members:
        model, (x, z), turn = entry[0], entry[1], entry[2]
        stripe = entry[3] if len(entry) > 3 else None
        lift = entry[4] if len(entry) > 4 else 0.0
        ob = _member(model, stripe)
        if model not in build_signs.BUILDERS:
            brush(ob, model)
        for piece in (ob, trim(model)):
            if piece is not None:
                piece.rotation_euler = (0.0, 0.0, math.radians(turn))
                piece.location = K.g(x - anchor[0], lift, z - anchor[1])
                parts.append(piece)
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
