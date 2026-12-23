"""Builds the look test's field props in headless Blender: a tree, two rocks and a flower, plus their
painted pictures (leaf clusters and bark). The pattern for the overworld (docs/art-style.md,
"Trees, rocks and flowers").

Run from the repo root:
  blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/look_props.py -- \
      --out assets/titans/look
With --blend-dir <scratch folder> it also saves look_props.blend there, to look at in Blender.
Writes <out>/look_props.glb (meshes only: the look test gives them its own shaders, LookProps in
scripts/titans/look_props.gd), <out>/look_leaves.png and <out>/look_bark.png. Every random choice
comes from SEED, so a rebuild gives the same props.

The meshes (Blender axes: z up; each stands on z = 0 at its origin):
- Tree_Trunk: a gently bent trunk with flared roots and four branches up into the crown, UV
  wrapped round it for the bark picture (u round, v up, the picture repeating every BARK_TILE m).
- Tree_Crown: a soft leafy crown of many leaf cards (each a small square showing one painted leaf
  cluster from the leaf picture, a 2x2 atlas), bunched in a few rounded clumps. Each card's
  normals point out from the crown's middle, so light falls on the crown as on one soft shape
  instead of on each card. Its colour (vertex colour red) says how far out a card is: 0 deep inside
  and low (shade), 1 on the top and outside (sun).
- Tree_FarTrunk and Tree_FarCrown: the same tree, cheap, for far off (docs/art-style.md, "Trees,
  rocks and flowers"): the trunk with fewer sides and steps, two branches and no roots; the crown
  of a few big cards in the same clumps, with the same outward normals and depth colour, so at a
  distance it reads as the same soft shape. Built from their own seed, after the others, so the
  near tree, the rocks and the flower stay exactly as they were.
- Rock_BigLow and Rock_SmallLow: the same two rocks with one subdivision less (the overworld's).
- Rock_Big (a broad, flat-topped boulder) and Rock_Small (a rounder stone): lumpy, softened shapes
  with their paint in vertex colours: a warm grey with mottling, darker low down, and moss on the
  top where it faces the sky, with a soft, broken edge.
- Flower: a short stem and a small five-petal flower turned up to the sky. Petals are white with
  UV.x over 0.5 (the game tints them per flower: pink, white, yellow); the centre and stem keep
  their own colour (UV.x under 0.5).
"""

import argparse
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "story", "blender"))
import nature_kit  # noqa: E402  (the wild props' own shapes: Blender runs this file as a script, so its folder is added by hand)

SEED = 1202
## The trunk: height (m) to where it splits into branches, its radius at the foot and the top.
TRUNK_HEIGHT = 2.9
TRUNK_FOOT = 0.17
TRUNK_TOP = 0.085
## The bark picture repeats every BARK_TILE metres up the trunk.
BARK_TILE = 1.2
## The crown's puffs: (centre, radius) in metres; and leaf cards per puff.
CROWN = [((0.0, 0.05, 3.95), 1.3), ((1.05, 0.15, 3.85), 0.92), ((-1.0, 0.3, 4.05), 0.95), ((0.45, -0.85, 3.7), 0.88),
         ((-0.6, -0.75, 4.2), 0.86), ((0.5, 0.45, 4.75), 0.88), ((-0.2, 0.05, 5.15), 0.85)]
CARDS_PER_CLUMP = 32
CARD_SIZE = (0.7, 0.95)
## The far crown: cards per puff and their size (big enough to close the same outline), round a small closed heart.
FAR_CARDS_PER_CLUMP = 5
FAR_CARD_SIZE = (1.15, 1.4)
## The leaf picture: size in pixels (a 2x2 atlas of leaf clusters) and leaves per cluster.
LEAF_SIZE = 1024
LEAVES_PER_CLUSTER = 95
## The painted leaves' colours (as seen, before the game's tints): in the gaps, usual, at the sunny tips.
LEAF_DEEP = (0.125, 0.25, 0.085)
LEAF_MID = (0.29, 0.5, 0.15)
LEAF_SUN = (0.48, 0.74, 0.235)


def args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", default="", help="also save look_props.blend here")
    return p.parse_args(argv)


# ---------------------------------------------------------------- painted pictures (numpy)

def _smooth_noise(rng: np.random.Generator, shape: tuple, waves: int, scale: float) -> np.ndarray:
    """Soft noise that tiles (a sum of sine waves with whole-number frequencies), about -1 to 1."""
    h, w = shape
    y, x = np.mgrid[0:h, 0:w]
    out = np.zeros(shape)
    for _ in range(waves):
        fx = rng.integers(0, int(scale) + 1)
        fy = rng.integers(0, int(scale) + 1)
        if fx == 0 and fy == 0:
            fx = 1
        out += np.sin(2 * np.pi * (fx * x / w + fy * y / h) + rng.uniform(0, 2 * np.pi)) / (1.0 + math.hypot(fx, fy) * 0.15)
    return out / np.abs(out).max()


def leaf_picture(rng: np.random.Generator) -> np.ndarray:
    """RGBA, LEAF_SIZE square: four puffs of painted leaves (2x2). In each the leaves lie over each other like
    shingles, hanging away from the puff's top: lighter and warmer towards the top and at their tips, each one
    darkening the leaf below it, the outline broken by single leaves. A crown's cards stand upright (crown()), so
    the painted light always comes from above. The space round a puff is see-through; its colour is the leaves'
    average, so no dark fringe shows when the picture is shrunk."""
    size = LEAF_SIZE
    cell = size // 2
    rgba = np.zeros((size, size, 4))
    deep, mid, sun = np.array(LEAF_DEEP), np.array(LEAF_MID), np.array(LEAF_SUN)
    for cy in range(2):
        for cx in range(2):
            tile = np.zeros((cell, cell, 4))
            # The puff: a round middle with a few lobes. Row 0 is its bottom here.
            phase = rng.uniform(0, 2 * math.pi, 3)
            top = np.array([rng.uniform(-0.05, 0.05), 0.16])
            leaves = []
            for k in range(LEAVES_PER_CLUSTER):
                angle = k * 2.39996 + rng.uniform(-0.25, 0.25)
                share = math.sqrt((k + 0.5) / LEAVES_PER_CLUSTER)
                lobe = 0.345 * (1.0 + 0.07 * math.sin(3 * angle + phase[0]) + 0.06 * math.sin(5 * angle + phase[1]))
                at = np.array([math.cos(angle), math.sin(angle)]) * share * lobe
                leaves.append((float(np.linalg.norm(at - top)), at, share))
            leaves.sort(key=lambda item: -item[0])
            for far, at, share in leaves:
                away = at - top
                turn = math.atan2(away[1], away[0]) + rng.uniform(-0.55, 0.55)
                d = np.array([math.cos(turn), math.sin(turn)])
                length = rng.uniform(0.15, 0.2) * cell
                width = length * rng.uniform(0.5, 0.62)
                middle = (at + 0.5) * cell
                base = middle - d * length * 0.5
                reach = int(length * 0.8) + 6
                x0, x1 = max(int(middle[0]) - reach, 0), min(int(middle[0]) + reach, cell)
                y0, y1 = max(int(middle[1]) - reach, 0), min(int(middle[1]) + reach, cell)
                yy, xx = np.mgrid[y0:y1, x0:x1].astype(float)
                part = tile[y0:y1, x0:x1]

                def oval(grow: float, drop: float) -> tuple:
                    px, py = xx - base[0], yy - base[1] + drop
                    t = ((px * d[0] + py * d[1]) / length - 0.5) / grow + 0.5
                    across = (-px * d[1] + py * d[0]) / grow
                    half = width * 0.5 * np.sin(np.clip(t, 0, 1) ** 0.8 * np.pi) ** 0.7
                    return t, across, np.maximum(half, 1e-3), (t > 0) & (t < 1) & (np.abs(across) < half)

                # The shadow it throws on the leaves under it.
                for grow, drop, dim in ((1.4, 0.06 * length, 0.92), (1.3, 0.05 * length, 0.92), (1.2, 0.04 * length, 0.9), (1.1, 0.03 * length, 0.86)):
                    _t, _a, _h, under = oval(grow, drop)
                    part[under & (part[..., 3] > 0.5), :3] *= dim
                t, across, half, inside = oval(1.0, 0.0)
                high = np.clip(0.52 + at[1] * 1.25 + (0.4 - far) * 0.35 + rng.uniform(-0.14, 0.14), 0.0, 1.0)
                k = np.clip(high * 0.85 + 0.42 * (t - 0.45) + 0.1 * np.sign(across) * (1 if d[0] > 0 else -1), 0.0, 1.0)
                vein = np.exp(-(across / (width * 0.045)) ** 2) * (t > 0.06) * (t < 0.88)
                rim = np.clip(1.0 - np.abs(across) / half, 0, 1)
                k = np.clip(k + 0.16 * vein - 0.14 * np.exp(-rim * 9.0), 0.0, 1.0)[..., None]
                colour = np.where(k < 0.5, deep + (mid - deep) * k * 2.0, mid + (sun - mid) * (k * 2.0 - 1.0))
                part[inside, :3] = colour[inside]
                part[inside, 3] = 1.0
            rgba[cy * cell:(cy + 1) * cell, cx * cell:(cx + 1) * cell] = tile
    solid = rgba[..., 3] > 0.5
    average = rgba[solid, :3].mean(axis=0)
    print("LOOK_PROPS leaf average", np.round(average, 3), "cover", round(float(solid.mean()), 3))
    rgba[~solid, :3] = average
    # Painted with its rows going up; a picture's rows go down.
    return np.clip(rgba[::-1], 0.0, 1.0)


def bark_picture(rng: np.random.Generator) -> np.ndarray:
    """RGB, 256 wide and 512 tall, tiling both ways: warm brown bark in long vertical ridges, with
    dark cracks between them and lighter, greyer patches."""
    h, w = 512, 256
    # Ridges that wander and split (a strongly warped wave), cracks between them that break off.
    warp = _smooth_noise(rng, (h, w), 10, 4.0) * 0.55 + _smooth_noise(rng, (h, w), 10, 9.0) * 0.12
    ridges = _smooth_noise(rng, (h, w), 14, 6.0) * 0.3 + np.sin(2 * np.pi * (np.arange(w)[None, :] / w * 7 + warp)) * 0.7
    broken = np.clip(_smooth_noise(rng, (h, w), 12, 10.0) * 1.5 + 0.6, 0, 1)
    cracks = np.clip(1.0 - np.abs(ridges) / 0.16, 0, 1) ** 1.5 * broken
    patches = _smooth_noise(rng, (h, w), 10, 4.0)
    fine = rng.uniform(-1, 1, (h, w)) * 0.04
    base = np.array([0.42, 0.31, 0.22])
    grey = np.array([0.55, 0.5, 0.44])
    colour = base[None, None, :] * (0.92 + 0.14 * ridges[..., None] + fine[..., None])
    colour = colour * (1 - 0.35 * np.clip(patches, 0, 1)[..., None]) + grey * 0.35 * np.clip(patches, 0, 1)[..., None]
    colour *= (1.0 - 0.6 * cracks)[..., None]
    return np.clip(colour, 0.0, 1.0)


def save_png(pixels: np.ndarray, path: str) -> None:
    """Writes an RGB or RGBA float array (row 0 at the top) as a PNG (sRGB values)."""
    h, w, c = pixels.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=(c == 4))
    flat = np.ones((h, w, 4))
    flat[..., :c] = pixels
    img.pixels.foreach_set(flat[::-1].astype(np.float32).ravel())  # Blender's rows start at the bottom
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


# ---------------------------------------------------------------- meshes

## Each mesh's material slot (only a name: the game draws the props with its own shaders).
SLOTS = {"Tree_Trunk": "M_Bark", "Tree_Crown": "M_Leaves", "Tree_FarTrunk": "M_Bark", "Tree_FarCrown": "M_Leaves",
         "Rock_Big": "M_Rock", "Rock_Small": "M_Rock", "Rock_BigLow": "M_Rock", "Rock_SmallLow": "M_Rock",
         "Flower": "M_Flower"}


def make_object(name: str, bm: bmesh.types.BMesh) -> bpy.types.Object:
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    slot = SLOTS[name]
    me.materials.append(bpy.data.materials.get(slot) or bpy.data.materials.new(slot))
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def tube(bm: bmesh.types.BMesh, uv, path: list, radii: list, seg: int, v_from: float = 0.0) -> None:
    """A tube along `path` (radius per point), u round it and v up it in BARK_TILE units, closed at
    the far end with a point."""
    rings = []
    vs = []
    v = v_from
    normal = Vector((1.0, 0.0, 0.0))
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        normal = (normal - d * normal.dot(d)).normalized()
        side = d.cross(normal)
        if i:
            v += (path[i] - path[i - 1]).length / BARK_TILE
        vs.append(v)
        rings.append([bm.verts.new(p + (normal * math.cos(2 * math.pi * k / seg) + side * math.sin(2 * math.pi * k / seg)) * radii[i])
                      for k in range(seg)])
    for i in range(len(rings) - 1):
        for k in range(seg):
            f = bm.faces.new((rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]))
            for loop, (uu, vv) in zip(f.loops, ((k / seg, vs[i]), ((k + 1) / seg, vs[i]), ((k + 1) / seg, vs[i + 1]), (k / seg, vs[i + 1]))):
                loop[uv].uv = (uu, vv)
    tip = bm.verts.new(path[-1] + (path[-1] - path[-2]).normalized() * radii[-1])
    for k in range(seg):
        f = bm.faces.new((rings[-1][k], rings[-1][(k + 1) % seg], tip))
        for loop, (uu, vv) in zip(f.loops, ((k / seg, vs[-1]), ((k + 1) / seg, vs[-1]), ((k + 0.5) / seg, vs[-1] + 0.05))):
            loop[uv].uv = (uu, vv)


def trunk(rng: random.Random, far: bool = False) -> bpy.types.Object:
    """The trunk with flared roots, bending a little, and four branches up into the crown's clumps;
    `far`: the cheap one (fewer sides and steps, two branches, no roots)."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    steps = 4 if far else 9
    path = [Vector((0.06 * math.sin(t * 2.2), 0.04 * math.sin(t * 3.1 + 1.0), TRUNK_HEIGHT * t))
            for t in (i / steps for i in range(steps + 1))]
    path[0].z = -0.1  # the foot starts a little under the ground
    radii = [TRUNK_FOOT + (TRUNK_TOP - TRUNK_FOOT) * t + 0.12 * max(0.0, 0.22 - t) / 0.22 for t in (i / steps for i in range(steps + 1))]
    tube(bm, uv, path, radii, 5 if far else 10)
    # Branches start inside the trunk, a little under its top, so they grow out of it with no
    # faces lying on each other.
    # Each starts at its own height and a little towards its clump, so no two lie on each other.
    for i, ((cx, cy, cz), r) in enumerate(CROWN[:2] if far else CROWN[:4]):
        target = Vector((cx * 0.8, cy * 0.8, cz - 0.15 * r))
        out = Vector((target.x, target.y, 0.0)).normalized() * 0.03 if target.xy.length > 1e-3 else Vector()
        top = path[-3] + Vector((0.0, 0.0, 0.05 + 0.07 * i)) + out
        mid = top.lerp(target, 0.5) + Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 0.1))
        branch = [top, top.lerp(mid, 0.5), mid, mid.lerp(target, 0.5), target]
        if far:
            tube(bm, uv, [branch[0], branch[2], branch[4]], [0.07, 0.05, 0.02], 4, v_from=TRUNK_HEIGHT / BARK_TILE)
        else:
            tube(bm, uv, branch, [0.07, 0.06, 0.05, 0.035, 0.02], 6, v_from=TRUNK_HEIGHT / BARK_TILE)
    if far:
        return make_object("Tree_FarTrunk", bm)
    # A few roots spreading into the ground.
    for i in range(5):
        a = 2 * math.pi * (i + rng.uniform(-0.2, 0.2)) / 5
        out = Vector((math.cos(a), math.sin(a), 0.0))
        root = [Vector((0, 0, 0.32)) + out * 0.08, out * 0.22 + Vector((0, 0, 0.12)), out * 0.42 + Vector((0, 0, 0.0)),
                out * 0.6 + Vector((0, 0, -0.08))]
        tube(bm, uv, root, [0.09, 0.07, 0.045, 0.02], 6)
    return make_object("Tree_Trunk", bm)


def _heart(bm: bmesh.types.BMesh, uv, colour, middle: Vector, half: tuple) -> None:
    """The crown's closed inside: a rough ball of 20 faces showing the middle of a painted puff, in the deepest
    shade, so no sky or grass shows through between the cards."""
    made = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)["verts"]
    for v in made:
        v.co = middle + Vector((v.co.x * half[0], v.co.y * half[1], v.co.z * half[2]))
    for f in {f for v in made for f in v.link_faces}:
        for loop, (uu, vv) in zip(f.loops, ((0.17, 0.17), (0.33, 0.17), (0.25, 0.33))):
            loop[uv].uv = (uu, vv)
            loop[colour] = (0.0, 0.0, 0.0, 1.0)


def crown(rng: random.Random, far: bool = False) -> bpy.types.Object:
    """Leaf cards over rounded puffs, standing upright and facing out, more of them on the tops and on the south
    side (Story Mode's camera looks down from there). A card is lit partly as its own puff and partly as the whole
    crown, so the puffs show as soft shapes of their own; vertex colour red says how far up and out each corner is
    (0 deep inside and low, 1 on the sunny tops). `far`: a few big cards round a closed heart."""
    per_clump = FAR_CARDS_PER_CLUMP if far else CARDS_PER_CLUMP
    card_size = FAR_CARD_SIZE if far else CARD_SIZE
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    colour = bm.loops.layers.color.new("Color")
    middle = sum((Vector(c) for c, _r in CROWN), Vector()) / len(CROWN)
    low = min(c[2] - r for c, r in CROWN)
    high = max(c[2] + r for c, r in CROWN)
    normals: list = []
    if far:
        _heart(bm, uv, colour, middle - Vector((0.0, 0.0, 0.15)), (1.15, 1.0, 1.0))
        normals += [(v.co - middle).normalized() for v in bm.verts]
    for n, ((cx, cy, cz), r) in enumerate(CROWN):
        # The far crown's big middle puff gets a few more, so its dark heart stays covered from above.
        cards = per_clump + (4 if far and n == 0 else 0)
        centre = Vector((cx, cy, cz))
        turn = rng.uniform(0.0, 2.0 * math.pi)
        for k in range(cards):
            # Evenly over the puff from its top down to a little under its middle.
            z = 1.0 - 1.35 * (k + 0.35) / cards
            a = turn + k * 2.39996
            flat = math.sqrt(max(1.0 - z * z, 0.0))
            d = Vector((flat * math.cos(a), flat * math.sin(a) - 0.25, z)).normalized()
            p = centre + d * r * (0.62 if far else rng.uniform(0.72, 0.95))
            face = (d + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25) - 0.3, 0.15))).normalized()
            # Turned up, so Story Mode's camera, high in the south, sees few cards from the back or on edge (it still
            # meets some near the top of the screen, where it looks flatter, and on the tall, thin poplars).
            if far and face.z < 0.64:
                level = Vector((face.x, face.y, 0.0)).normalized() * math.sqrt(1.0 - 0.64 ** 2)
                face = Vector((level.x, level.y, 0.64))
            # Upright on the card: towards the sky, or north where the card lies flat (up on the screen).
            up = (Vector((0.0, 0.45, 1.0)) - face * face.dot(Vector((0.0, 0.45, 1.0)))).normalized()
            x = up.cross(face).normalized()
            spin = rng.uniform(-0.45, 0.45)
            x, y = x * math.cos(spin) + up * math.sin(spin), -x * math.sin(spin) + up * math.cos(spin)
            s = rng.uniform(*card_size) * 0.5 * (r / 0.95) ** 0.5
            corners = [p + (-x - y) * s, p + (x - y) * s, p + (x + y) * s, p + (-x + y) * s]
            verts = [bm.verts.new(c) for c in corners]
            f = bm.faces.new(verts)
            cell = (rng.randrange(2) * 0.5, rng.randrange(2) * 0.5)
            flip = rng.random() < 0.5
            for loop, (uu, vv), c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1)), corners):
                loop[uv].uv = (cell[0] + (1 - uu if flip else uu) * 0.5, cell[1] + vv * 0.5)
                own = (c - centre).normalized().z * 0.5 + 0.5
                whole = (c.z - low) / (high - low)
                sun = max(0.0, min(1.0, -0.12 + 0.62 * own + 0.6 * whole))
                loop[colour] = (sun, sun, sun, 1.0)
            for c in corners:
                out = (c - middle)
                normals.append(((c - centre).normalized() * 0.65 + Vector((out.x, out.y, out.z * 1.2)).normalized() * 0.5
                                + Vector((0.0, 0.0, 0.15))).normalized())
    ob = make_object("Tree_FarCrown" if far else "Tree_Crown", bm)
    ob.data.normals_split_custom_set_from_vertices(normals)
    return ob


def rock(name: str, stones: list) -> bpy.types.Object:
    """A worn, flat-cut boulder with moss on its top (nature_kit.stone, the wild props' own), its foot a little in
    the ground; painted in vertex colours. `stones`: (seed, centre, half size, cells, moss, turn) each."""
    shape = nature_kit.Shape()
    for seed, centre, half, cells, moss, turn in stones:
        nature_kit.stone(shape, seed, centre, half, cells, moss=moss, turn=turn)
    slot = SLOTS[name]
    return shape.finish(name, bpy.data.materials.get(slot) or bpy.data.materials.new(slot))


def flower() -> bpy.types.Object:
    """A stem and a five-petal flower turned up to the sky, about 0.36 m tall (the game sizes each), so
    the head stands just over the grass. One connected piece: the petals grow from the centre's
    corners and the stem's two crossed strips end on them."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    colour = bm.loops.layers.color.new("Color")
    head = Vector((0.012, 0.0, 0.36))
    tilt = Matrix.Rotation(math.radians(18.0), 3, "Y")
    corners = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.5, 1.2)]

    def face(verts, tint: bool, rgb) -> None:
        f = bm.faces.new(verts)
        for k, loop in enumerate(f.loops):
            # The tint mark is U over 0.5 (glTF flips V on export); each face still spans some UV area.
            cu, cv = corners[k % len(corners)]
            loop[uv].uv = ((0.6 + 0.4 * cu) if tint else 0.4 * cu, cv * 0.8)
            loop[colour] = (*rgb, 1.0)

    def ring(i: int) -> Vector:
        a = 2 * math.pi * i / 5
        return Vector((math.cos(a), math.sin(a), 0.0))

    centre = [bm.verts.new(head + tilt @ (ring(i) * 0.0105 + Vector((0, 0, 0.003)))) for i in range(5)]
    face(centre, False, (1.0, 0.72, 0.18))
    for i in range(5):
        d = ring(i)
        side = Vector((-d.y, d.x, 0.0))
        outer = [d * 0.026 + side * 0.017, d * 0.045 + Vector((0, 0, 0.006)), d * 0.026 - side * 0.017]
        face([centre[i]] + [bm.verts.new(head + tilt @ p) for p in outer], True, (1.0, 1.0, 1.0))
    # The stem: two crossed narrow strips, so it reads from every side, each ending on two of the
    # centre's corners.
    for a, (j, k) in ((0.0, (0, 3)), (math.pi / 2, (1, 4))):
        d = Vector((math.cos(a), math.sin(a), 0.0)) * 0.0035
        # centre[j] is on d's side, centre[k] on -d's: the strip goes up without a twist.
        face([bm.verts.new(-d), bm.verts.new(d), centre[j], centre[k]], False, (0.22, 0.4, 0.1))
    return make_object("Flower", bm)


def main() -> None:
    a = args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = random.Random(SEED)
    pics = np.random.default_rng(SEED)
    save_png(leaf_picture(pics), os.path.join(out, "look_leaves.png"))
    save_png(bark_picture(pics), os.path.join(out, "look_bark.png"))
    obs = [trunk(rng), crown(rng)]
    big = [(3, (-0.06, 0.05, -0.05), (0.78, 0.62, 0.42), 0.6, 0.2), (8, (0.56, -0.36, -0.04), (0.27, 0.24, 0.2), 0.3, 0.8)]
    small = [(21, (0.0, 0.0, -0.04), (0.32, 0.28, 0.21), 0.45, 0.0)]
    for name, stones, cells in (("Rock_Big", big, (10, 5)), ("Rock_Small", small, (6,)), ("Rock_BigLow", big, (5, 3)), ("Rock_SmallLow", small, (3,))):
        obs.append(rock(name, [(seed, at, half, n, moss, turn) for (seed, at, half, moss, turn), n in zip(stones, cells)]))
    obs.append(flower())
    # The far tree has its own seed and comes after the others, so it changes nothing about them.
    far_rng = random.Random(SEED + 1)
    obs += [trunk(far_rng, far=True), crown(far_rng, far=True)]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    glb = os.path.join(out, "look_props.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_yup=True,
                              export_materials="NONE", export_vertex_color="ACTIVE", export_normals=True,
                              export_animations=False)
    for ob in obs:
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        print("LOOK_PROPS %s tris=%d" % (ob.name, tris))
    print("LOOK_PROPS bytes=%d" % os.path.getsize(glb))
    if a.blend_dir:
        os.makedirs(a.blend_dir, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(a.blend_dir), "look_props.blend"))


main()
