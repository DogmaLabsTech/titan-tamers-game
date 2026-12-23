"""The gym's gates, spectator seats and type marks, in room_kit's Godot metres."""

import math
import sys
from pathlib import Path

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.dont_write_bytecode = True

import bmesh
from mathutils import Matrix
from room_kit import C, Kit, at

POST_COALS = 1.209
PLINTH_TOP = 0.36
POST_SIDES = 20


def gate_leaf(k, c, width=1.13):
    """Build one double-sided leaf from the hinge at zero towards positive x."""
    def arch(x):
        return 0.98 - 0.26 * (1 - x / width) ** 2

    def curve(left, right, drop):
        return [(x, arch(x) - drop) for x in (left + (right - left) * i / 7 for i in range(8))]

    # Centre every relief through the leaf so turning it half a turn swaps identical faces.
    def plate(kit, outline, depth, colour):
        kit.prism(outline, depth, c[colour], Matrix.Translation(at(0, 0, -depth / 2)), clip=True)

    panel = [(0.08, 0.13), (width - 0.07, 0.13)] + curve(0.08, width - 0.07, 0.13)[::-1]
    plate(k.trim, panel, 0.04, "navy")
    k.hall.box((width / 2, 0.11, 0), (width - 0.012, 0.12, 0.068), c["wood"], 0.015, 1)
    for x in (0.067, width - 0.062):
        top = arch(x - 0.055) - 0.06
        k.hall.box((x, (top + 0.075) / 2, 0), (0.116, top - 0.075, 0.064), c["wood"], 0.012, 1)
    plate(k.hall, curve(0.003, width - 0.002, 0.158) + curve(0.003, width - 0.002, 0.042)[::-1],
          0.071, "wood")
    rail = [at(x, up, 0) for x, up in curve(0.018, width - 0.001, 0.043)]
    k.hall.tube(rail, 0.043, c["gold"], sides=8)

    for y in (0.24, 0.54):
        strap = [(0, y - 0.05), (0.231, y - 0.05), (0.278, y - 0.024),
                 (0.278, y + 0.024), (0.231, y + 0.05), (0, y + 0.05)]
        plate(k.hall, strap, 0.082, "gold")
        k.hall.disc((0.212, y, 0), 0.024, 0.09, c["wood_dark"], seg=10)

    # Half a padlock on each leaf (they meet in the middle a hair apart): its bow stands over the
    # gate, so it shows from above, and it parts as the gate opens.
    bow = [at(width - 0.001, 1.15, 0)] + [at(width - 0.125 * math.sin(a), 1.025 + 0.125 * math.cos(a), 0)
                                         for a in (math.pi / 8 * i for i in range(1, 5))] + [at(width - 0.125, 0.8, 0)]
    k.hall.tube(bow, 0.036, c["stone"], sides=6)
    k.hall.prism([(width - 0.2, 0.6), (width - 0.16, 0.56), (width - 0.001, 0.56), (width - 0.001, 0.9), (width - 0.16, 0.9),
                  (width - 0.2, 0.86)], 0.16, c["gold"], Matrix.Translation(at(0, 0, -0.08)), clip=True)
    plate(k.hall, [(width - 0.03, 0.63), (width - 0.001, 0.63), (width - 0.001, 0.82), (width - 0.045, 0.8), (width - 0.055, 0.76),
                   (width - 0.03, 0.72)], 0.17, "wood_dark")


def gate_post(k, c, x, south):
    """Stand a swelling column with two hinge collars and an unlit brazier beside the gate."""
    m = Matrix.Translation(at(x, 0, south))
    k.hall.lathe([(0, 0), (0.28, 0), (0.288, 0.11), (0.235, 0.165), (0, 0.165)], c["stone"], seg=POST_SIDES, m=m)
    k.trim.lathe([(0, 0.15), (0.22, 0.15), (0.233, 0.45), (0.19, 0.83), (0.212, 0.978), (0, 0.978)], c["navy"], seg=POST_SIDES, m=m)
    for y in (0.24, 0.54):
        k.hall.lathe([(0, y - 0.051), (0.262, y - 0.051), (0.292, y), (0.262, y + 0.051), (0, y + 0.051)], c["gold"], seg=POST_SIDES, m=m)
    # Its neck stands inside the shaft's top (0.212): they cross nowhere.
    k.hall.lathe([(0, 0.95), (0.2, 0.95), (0.19, 1.01), (0, 1.01)], c["stone_dark"], seg=POST_SIDES, m=m)
    k.hall.lathe([(0, 0.995), (0.18, 0.995), (0.25, 1.08), (0.273, 1.18), (0, 1.18)], c["stone"], seg=POST_SIDES, m=m)
    k.hall.lathe([(0.224, 1.177), (0.281, 1.174), (0.29, 1.226), (0.255, 1.252), (0.219, 1.214), (0.224, 1.177)], c["gold"],
                 seg=POST_SIDES, m=m)
    k.hall.lathe([(0, 1.15), (0.244, 1.18), (0.229, 1.218), (0, POST_COALS + 0.016)], c["coal"], seg=16, m=m)

    # The logs of a fire not lit yet.
    for turn in (0.5, 2.0):
        dx, ds = 0.17 * math.cos(turn), 0.17 * math.sin(turn)
        k.hall.tube([at(x - dx, POST_COALS + 0.02, south - ds), at(x + dx, POST_COALS + 0.05, south + ds)], 0.042, c["wood"], sides=6)


def plinth(k, c, x, south):
    """The round stand of a gym's centrepiece (gym_props.py), PLINTH_TOP high."""
    m = Matrix.Translation(at(x, 0, south))
    k.hall.lathe([(0, 0), (0.46, 0), (0.47, 0.09), (0.42, 0.13), (0, 0.13)], c["stone"], seg=24, m=m)
    k.trim.lathe([(0, 0.12), (0.4, 0.12), (0.4, 0.28), (0, 0.28)], c["navy"], seg=24, m=m)
    k.hall.lathe([(0, 0.27), (0.41, 0.27), (0.457, 0.31), (0.44, PLINTH_TOP), (0, PLINTH_TOP)], c["gold"], seg=24, m=m)


def tick_mark(k, c, r):
    """What a won mat wears over its number: a gold disc, `r` round, with a dark rim and a cream tick, lying
    flat with its foot at zero, read from the south. Open below."""
    def turned(profile, colour):
        rings = [[at(radius * math.cos(a), up, -radius * math.sin(a)) for a in (2 * math.pi * i / 32 for i in range(32))]
                 for radius, up in profile]
        bm = bmesh.new()
        spots = [[bm.verts.new(p) for p in ring] for ring in rings]
        for low, high in zip(spots, spots[1:]):
            for i in range(32):
                bm.faces.new((low[i], low[(i + 1) % 32], high[(i + 1) % 32], high[i]))
        bm.faces.new(spots[-1])
        k.hall.add(bm, c[colour], paint="plain", recalc=False)

    # The dark rim parts it from every gym's mat.
    turned([(r, 0), (r - 0.01, 0.011)], "coal")
    turned([(r - 0.075, 0.0115), (r - 0.08, 0.0135)], "gold")
    t = 0.075  # half the stroke
    e, d = t / math.sqrt(2), t * math.sqrt(2)
    low, left, right = (-0.07, -0.19), (-0.25, -0.01), (0.25, 0.13)
    outline = [(low[0], low[1] - d), (right[0] + e, right[1] - e), (right[0] - e, right[1] + e),
               (low[0], low[1] + d), (left[0] + e, left[1] + e), (left[0] - e, left[1] - e)]
    k.hall.prism(outline, 0.008, c["line"], Matrix.Translation(at(0, 0.011, 0)) @ Matrix.Rotation(-math.pi / 2, 4, "X"),
                 paint="plain", clip=True)


# The figure 1 with a flag and a foot, as heavy as the font's 2.
ONE = [(-0.17, -0.33), (0.19, -0.33), (0.19, -0.255), (0.05, -0.255), (0.05, 0.33), (-0.025, 0.33), (-0.17, 0.215),
       (-0.125, 0.155), (-0.035, 0.225), (-0.035, -0.255), (-0.17, -0.255)]


def cape(k, c):
    """The leader's cape, worn: a short mantle round the shoulders, open in front, and a long cloth down
    the back, both edged in gold, with a gold clasp. The leader (leader.glb, 1.73 m) stands at zero."""
    def sheet(rows, a0, a1, steps, sides=(False, True)):
        """A cloth through `rows` [(half width, half depth, height, how far back its middle is)], from
        angle a0 to a1 about the body (0 is the front, half a turn the back), seen from outside and,
        with both `sides`, from inside."""
        grid = []
        for rx, rz, up, back in rows:
            line = []
            for i in range(steps + 1):
                a = a0 + (a1 - a0) * i / steps
                line.append((rx * math.sin(a), up, rz * math.cos(a) - back))
            grid.append(line)
        for inside in sides:
            bm = bmesh.new()
            spots = [[bm.verts.new(at(x * (0.97 if inside else 1), up, s + (0.008 if inside else 0))) for x, up, s in line] for line in grid]
            for upper, lower in zip(spots, spots[1:]):
                for i in range(steps):
                    # Anticlockwise seen from outside: the angle grows towards +x.
                    corners = [upper[i], lower[i], lower[i + 1], upper[i + 1]]
                    bm.faces.new(corners[::-1] if inside else corners)
            k.trim.add(bm, c["navy"], paint="fabric", recalc=False)
        return grid

    mantle = sheet([(0.1, 0.095, 1.43, 0.01), (0.2, 0.135, 1.425, 0.01), (0.29, 0.19, 1.36, 0.01), (0.33, 0.225, 1.2, 0.01)],
                   0.5, 2 * math.pi - 0.5, 16, (False,))
    edge = [line[0] for line in mantle] + mantle[-1][1:-1] + [line[-1] for line in mantle[::-1]]
    k.hall.tube([at(*p) for p in edge], 0.015, c["gold"], sides=4)
    long = sheet([(0.27, 0.15, 1.32, 0.02), (0.33, 0.17, 0.95, 0.03), (0.4, 0.17, 0.5, 0.04), (0.47, 0.18, 0.1, 0.04)],
                 math.pi * 0.56, math.pi * 1.44, 10)
    hem = [line[0] for line in long[1:]] + long[-1][1:-1] + [line[-1] for line in long[:0:-1]]
    k.hall.tube([at(*p) for p in hem], 0.015, c["gold"], sides=4)
    k.hall.ball((0.0, 1.36, 0.115), 0.035, c["gold"], sq=(1.0, 1.0, 0.6), seg=10)


def fence(k, c, x0, x1, south):
    """Space broad turned balusters under a gilt wooden handrail between two posts."""
    length = x1 - x0
    mid = (x0 + x1) / 2
    # Relieve the underside where it meets each plinth so their soles never coincide.
    end = min(0.18, length / 3)
    skirt = [(x0, 0.008), (x0 + end, 0), (x1 - end, 0), (x1, 0.008), (x1, 0.13), (x0, 0.13)]
    k.hall.prism(skirt, 0.15, c["wood_dark"], Matrix.Translation(at(0, 0, south - 0.075)))
    k.hall.box((mid, 0.55, south), (length, 0.124, 0.18), c["wood"], 0.029, 1)
    short = length < 0.68
    k.hall.box((mid, 0.604, south), (length - 0.014, 0.032, 0.082), c["gold"], 0 if short else 0.012, 1)
    # Skirt and rails cost 108 triangles (76 for a short return), each spindle 64 or 48.
    sides = 6 if short else 8
    budget = 260 * length - (76 if short else 108)
    count = max(1, min(round(length / 0.32), int(budget / (8 * sides))))
    pitch = length / count
    for i in range(count):
        m = Matrix.Translation(at(x0 + pitch * (i + 0.5), 0, south))
        k.hall.lathe([(0, 0.11), (0.061, 0.11), (0.071, 0.209), (0.049, 0.415), (0.064, 0.505),
                      (0, 0.505)], c["wood"], seg=sides, stretch=min(1.55, pitch * 5), m=m)


def bench(k, c, x, south, turn):
    """Set a piped seat on four chunky legs, turning the whole bench about its centre."""
    # A pale seat: the titans on it stand out, dark ones too.
    k.hall.box((x, 0.322, south), (1.5, 0.156, 0.42), c["seat"], 0.07, 2, turn, paint="fabric")
    k.hall.box((x, 0.253, south), (1.464, 0.038, 0.391), c["gold"], 0.016, 1, turn)
    k.hall.box((x, 0.211, south), (1.428, 0.08, 0.376), c["wood"], 0.023, 1, turn)
    for u in (-0.575, 0.575):
        for v in (-0.107, 0.107):
            dx = u * math.cos(turn) + v * math.sin(turn)
            ds = v * math.cos(turn) - u * math.sin(turn)
            k.hall.box((x + dx, 0.094, south + ds), (0.17, 0.188, 0.133), c["wood_dark"], 0, 1, turn)


def emblem_outline(kind, s, n=12):
    """Return a counterclockwise type silhouette centred on the origin, seen from the south."""
    if kind == "nature":
        n = min(30, max(3, n))
        left, right = [], []
        for i in range(n + 1):
            t = i / n
            w = 0.34 * s * math.sin(math.pi * t) ** 0.8 * (1.0 + 0.25 * (0.5 - t))
            right.append((w, -s / 2 + s * t))
            left.append((-w, -s / 2 + s * t))
        return right[:-1] + list(reversed(left))[:-1]

    if kind == "water":
        # A drop: round below, drawn up to a point.
        steps = max(12, 2 * n)
        turns = [2 * math.pi * i / steps for i in range(steps)]
        return [(-0.56 * s * math.sin(t) * math.sin(t / 2) ** 2.4, 0.5 * s * math.cos(t)) for t in turns]

    # Round each corner with a short quadratic curve (the fire's mark is gym_crown.py's).
    if kind == "storm":
        corners = [(-0.33, -0.61), (-0.11, -0.085), (-0.446, -0.085),
                   (-0.088, 0.5), (0.37, 0.5), (0.105, 0.115), (0.474, 0.115)]
        corners.reverse()
        cut = 0.14
    elif kind == "cosmic":
        corners = []
        for i in range(10):
            angle = math.pi / 2 + i * math.pi / 5
            r = 0.58 if i % 2 == 0 else 0.325
            corners.append((r * math.cos(angle), r * math.sin(angle)))
        cut = 0.26
    else:
        raise ValueError(f"Unknown gym emblem {kind!r}")

    points = []
    steps = min(5, max(2, n // 3))
    for i, (x, y) in enumerate(corners):
        ax, ay = corners[i - 1]
        bx, by = corners[(i + 1) % len(corners)]
        for j in range(steps):
            t = j / (steps - 1)
            a, b = cut * (1 - t) ** 2, cut * t ** 2
            points.append((x + a * (ax - x) + b * (bx - x), y + a * (ay - y) + b * (by - y)))
    xs, ys = zip(*points)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    scale = s / (max(ys) - min(ys))
    return [((x - cx) * scale, (y - cy) * scale) for x, y in points]


def _preview(folder):
    """Render a closed pair, plus the seats and the marks."""
    from types import SimpleNamespace

    import bmesh
    import bpy

    c = {"navy": C("2b3566"), "gold": C("c4922e"), "wood": C("8a5a36"), "wood_dark": C("5e3a22"),
         "stone": C("b9b2a6"), "stone_dark": C("7d776e"), "coal": C("4a3a36"), "red_soft": C("a82a36"),
         "line": C("efe6cc"), "flames": (C("f04a10"), C("ff7a18"), C("ff6414"))}
    scene = bpy.context.scene
    for ob in list(scene.objects):
        bpy.data.objects.remove(ob, do_unlink=True)

    def part(name, build):
        kits = SimpleNamespace(hall=Kit(), trim=Kit())
        build(kits)
        objects = []
        tris = bad = 0
        for layer, kit in vars(kits).items():
            if not kit.faces:
                continue
            # The game interprets the palette as sRGB. Cycles expects linear colours.
            kit.colours = [tuple(channel ** 2.2 for channel in rgb) for rgb in kit.colours]
            ob = kit.mesh(name + "." + layer)
            objects.append(ob)
            tris += len(ob.data.loop_triangles)
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bad += sum(not edge.is_manifold or not edge.is_contiguous for edge in bm.edges)
            bm.free()
        axes = list(zip(*(kits.hall.verts + kits.trim.verts)))
        size = tuple(round(max(axis) - min(axis), 4) for axis in (axes[0], axes[2], axes[1]))
        print(f"{name}: {tris} tris, size (x, up, south) {size} m, non-manifold edges {bad}", flush=True)
        return objects

    def place(objects, x, y, south, turn=0, copy=False):
        for source in objects:
            ob = source
            if copy:
                ob = source.copy()
                scene.collection.objects.link(ob)
            ob.location = at(x, y, south)
            ob.rotation_euler.z = turn

    leaf = part("Leaf", lambda k: gate_leaf(k, c))
    post = part("Post", lambda k: gate_post(k, c, 0, 0))
    rail = part("Fence", lambda k: fence(k, c, 0, 2.26, 0))
    seat = part("Bench", lambda k: bench(k, c, 0, 0, 0))
    for side in (-1, 1):
        turn = math.pi if side > 0 else 0
        place(leaf, side * 1.15, 0, 0, turn, side > 0)
        place(post, side * 1.44, 0, 0, 0, side > 0)
        place(rail, side * 1.62, 0, 0, math.pi - turn, side > 0)
        place(seat, side * 2.17, 0, 1.41, side * 0.13, side > 0)
    flat = Matrix.Rotation(-math.pi / 2, 4, "X")
    for i, kind in enumerate(("nature", "water", "storm", "cosmic")):
        mark = emblem_outline(kind, 0.35)
        print(f"{kind}: {len(mark)} points")
        obs = part(kind, lambda k, shape=mark: k.hall.prism(shape, 0.014, c["gold"], flat, clip=True))
        place(obs, (i - 2) * 0.49, 0.014, 1.41)

    floor = Kit()
    floor.box((0, -0.048, 0), (20, 0.1, 20), (0.51, 0.29, 0.145), 0)
    floor.box((0, 0.005, 0), (2.57, 0.023, 16), (0.023, 0.035, 0.135), 0)
    floor.mesh("Stage")
    nodes = bpy.data.materials["Glow"].node_tree
    bsdf = next(node for node in nodes.nodes if node.type == "BSDF_PRINCIPLED")
    nodes.links.new(bsdf.inputs["Base Color"].links[0].from_socket, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.65

    scene.render.engine = "CYCLES"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    scene.render.resolution_percentage = 100
    scene.world.use_nodes = True
    background = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs["Color"].default_value = (0.55, 0.59, 0.75, 1)
    light = bpy.data.lights.new("Softbox", "AREA")
    light.energy, light.size = 975, 5
    lamp = bpy.data.objects.new("Softbox", light)
    scene.collection.objects.link(lamp)
    lamp.location = at(-3, 5, 3)
    lamp.rotation_euler = (-lamp.location).to_track_quat("-Z", "Y").to_euler()
    camera = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    folder.mkdir(parents=True, exist_ok=True)
    for degrees, span in ((60, 8.36), (30, 6.18)):
        angle = math.radians(degrees)
        camera.data.ortho_scale = span
        camera.location = at(0, 0.65 + 11 * math.sin(angle), 0.47 + 11 * math.cos(angle))
        camera.rotation_euler.x = math.pi / 2 - angle
        scene.render.filepath = str(folder / f"gym-{degrees}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    _preview(Path(sys.argv[sys.argv.index("--") + 1]).resolve())
