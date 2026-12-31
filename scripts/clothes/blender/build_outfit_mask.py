"""Where on the hero's picture each of his clothes is, for their other colours (scripts/clothes/hero_clothes.gd). From the repo root,
with Blender's Python (python3 -m pip install bpy), again whenever assets/story/tamer/tamer.glb is built anew:
  python3 scripts/clothes/blender/build_outfit_mask.py [--out assets/clothes/outfit]

Writes mask-a.png (red: the shirt, green: nothing, blue: the trousers, alpha: the shoes), mask-b.png (red: the
backpack's cloth, green: its leather and straps, blue: the bedroll) and tones.json: how light each of them is painted, in linear light, so a new colour
keeps the painted folds. A piece of the model belongs to what its bones and its place say."""
import argparse
import collections
import json
import os

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "../../.."))
SIZE = 1024
NAMES = ["shirt", "stripes", "trousers", "shoes", "bag", "straps", "roll"]


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def ease(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def spread(a, taken, times):
    """Grows every patch over the empty picture round it, so no other patch's edge is blended in."""
    filled = (a.max(axis=-1) > 0) | taken
    for _ in range(times):
        near = np.zeros_like(a); count = np.zeros(a.shape[:2])
        for axis, way in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near += np.roll(a * filled[..., None], way, axis); count += np.roll(filled, way, axis)
        new = ~filled & (count > 0)
        a[new] = near[new] / count[new][:, None]
        filled |= new
    return a


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--out", default=os.path.join(ROOT, "assets/clothes/outfit"))
    out = args.parse_args().out
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "assets/story/tamer/tamer.glb"))
    body = next(o for o in bpy.data.objects if o.type == "MESH" and o.vertex_groups)
    me = body.data
    image = next(i for i in bpy.data.images if "colour" in i.name)
    w, h = image.size
    paint = np.array(image.pixels[:], dtype=np.float64).reshape(h, w, 4)[..., :3]

    # The model's loose pieces.
    spots, own = {}, []
    for v in me.vertices:
        own.append(spots.setdefault(tuple(round(c, 5) for c in v.co), len(spots)))
    parent = list(range(len(spots)))

    def top(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p in me.polygons:
        for i in p.vertices[1:]:
            parent[top(own[i])] = top(own[p.vertices[0]])
    piece = np.array([top(k) for k in own])
    groups = [g.name for g in body.vertex_groups]
    uv = np.zeros((len(me.vertices), 2))
    for l in me.loops:
        uv[l.vertex_index] = me.uv_layers[0].data[l.index].uv
    co = np.array([tuple(v.co) for v in me.vertices])
    is_of = {}
    for p in set(piece):
        at = np.nonzero(piece == p)[0]
        weight = collections.Counter()
        for i in at:
            for g in me.vertices[i].groups:
                weight[groups[g.group]] += g.weight
        first = weight.most_common(1)[0][0]
        low, high = co[at].min(axis=0), co[at].max(axis=0)
        colour = np.median([paint[int(uv[i, 1] * h) % h, int(uv[i, 0] * w) % w] for i in at], axis=0)
        hue_yellow = colour[0] > 0.72 and colour[1] > 0.5 and colour[2] < 0.45
        teal = colour[1] > colour[0] + 0.1 and colour[1] > 0.45
        if first.startswith(("foot", "toes")) and high[2] < 0.16:
            is_of[p] = "shoes"
        elif first.startswith(("shin", "thigh", "hips")) and high[2] > 0.7 and low[2] < 0.4:
            is_of[p] = "trousers"
        elif weight["pack"] > 0.02 * len(at) or (high[2] - low[2] < 0.06 and 1.0 < low[2] < 1.15 and hue_yellow):
            is_of[p] = "roll" if teal else ("bag" if hue_yellow else "straps")
        elif first in ("chest", "spine", "upper_arm.L", "upper_arm.R", "forearm.L", "forearm.R") and high[0] - low[0] > 0.35:
            is_of[p] = "shirt"
    print({n: sum(1 for v in is_of.values() if v == n) for n in NAMES})

    # Each piece's faces, laid out on the picture (four samples a pixel each way would be finer than the mask).
    mask = np.zeros((SIZE, SIZE, len(NAMES)))
    taken = np.zeros((SIZE, SIZE), bool)  # skin, hair, socks: never dyed
    me.calc_loop_triangles()
    for t in me.loop_triangles:
        what = is_of.get(piece[t.vertices[0]])
        q = uv[list(t.vertices)] * SIZE - 0.5
        lo, hi = np.floor(q.min(axis=0)).astype(int) - 1, np.ceil(q.max(axis=0)).astype(int) + 1
        x, y = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
        a, b, c = q
        area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9:
            continue
        s = ((b[0] - x) * (c[1] - y) - (c[0] - x) * (b[1] - y)) / area
        r = ((c[0] - x) * (a[1] - y) - (a[0] - x) * (c[1] - y)) / area
        reach = 0.7 * max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)) / abs(area)
        inside = (s > -reach) & (r > -reach) & (1 - s - r > -reach)
        y, x = np.mod(y[inside], SIZE), np.mod(x[inside], SIZE)
        if what is None:
            taken[y, x] = True
        else:
            mask[y, x] = np.eye(len(NAMES))[NAMES.index(what)]

    k = h // SIZE
    small = linear(paint).reshape(SIZE, k, SIZE, k, 3).mean(axis=(1, 3))
    # The red stripes and the grey ones are told apart by the shader itself, in the full picture (clothes_paint): here only their tones.
    red = ease((small[..., 0] - small[..., 1:].max(axis=-1)) / np.maximum(small.max(axis=-1), 1e-4), 0.25, 0.75)
    lum = small @ np.array([0.2126, 0.7152, 0.0722])
    tones = {}
    for i, n in enumerate(NAMES):
        on = mask[..., i] > 0.9
        if i < 2:
            on = (mask[..., 0] > 0.9) & ((red > 0.95) if i == 0 else (red < 0.05))
        tones[n] = round(float(np.percentile(lum[on], 60)), 5) if on.any() else 1.0
    print(tones, {n: round(float(mask[..., i].mean()), 4) for i, n in enumerate(NAMES)})
    mask = spread(mask, taken & (mask.max(axis=-1) < 0.01), 10)
    os.makedirs(out, exist_ok=True)
    for name, chans in (("mask-a", (0, 1, 2, 3)), ("mask-b", (4, 5, 6, None))):
        a = np.stack([mask[..., i] if i is not None else np.ones((SIZE, SIZE)) for i in chans], axis=-1)
        made = bpy.data.images.new(name, SIZE, SIZE, alpha=True)
        made.colorspace_settings.name = "Non-Color"
        made.alpha_mode = "CHANNEL_PACKED"
        made.pixels.foreach_set(a.astype(np.float32).ravel())
        made.filepath_raw, made.file_format = os.path.join(out, name + ".png"), "PNG"
        made.save()
    with open(os.path.join(out, "tones.json"), "w") as f:
        json.dump(tones, f, indent=1)


main()
