"""The tamer's clothes for tamer_hero.py: the long loose shirt, the joggers that bunch over the ankles, the sneakers. Their
shapes come from the base model the head is from (tamer_head.py; source/tamer-clothes.glb is not in this repository), bent to the
skeleton's rest pose and remodelled; only shapes and the names of the colours are kept in it. Here they get their bone weights.

Axes and measures as in tamer_body.py: x is the tamer's right, y forward, z up."""

import math
import os
from collections.abc import Callable

import bmesh
import bpy
from mathutils import Vector

import tamer_body as base
import tamer_shape
from tamer_body import HIP_X, HIP_Z, KNEE_Z, ease, torso_weights, weigh

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "source", "tamer-clothes.glb")
PARTS = ("shirt", "joggers", "shoe_L", "shoe_R")
## The hem hangs over the thighs' tops: this share of it follows them, from HEM_TOP down.
HEM_SHARE = 0.62
HEM_TOP = 0.905
## Between the legs it follows them only this much of that, or it dips there when they stand apart.
HEM_MIDDLE = 0.3
## How high the source's hem lies.
HEM_Z = 0.748
## Below this height sleeve and body are apart; a point further out than SLEEVE_X here is on a sleeve.
PIT_Z = 1.055
SLEEVE_X = 0.182
## Over the armpit the arm's share of the cloth grows from the first to the second of these distances from the middle, then is
## evened out over the neighbours so many times.
ARMHOLE = (0.105, 0.178)
ARMHOLE_EVEN = 10
## The hem comes this much lower (metres) than the source draws it, the cloth stretched evenly from LONGER_FROM down.
LONGER = 0.040
LONGER_FROM = 0.930
## Big soft folds: how far they stand out (metres) round the elbows and over the joggers' cuffs, and how much wider the
## seat and thighs are than the source's.
ELBOW_FOLD = 0.0016
CUFF_FOLD = 0.0030
WIDER = 0.0085
## The shirt hangs this much deeper (front to back) at the hem than the source's, from SLACK_FROM down.
SLACK = 0.07
SLACK_FROM = 1.00
## Behind, the hem is cut this much higher in the middle (metres): standing, the seat pushes it down there.
HEM_BACK = 0.018
## A sleeve's end turns in: its inner edge is this share of the opening, and lies this far up the sleeve (metres).
CUFF_IN = 0.62
CUFF_UP = 0.008
## The neckline turns in to the skin of the neck: this far from its middle, and this much lower (metres).
NECK_IN = 0.062
NECK_DOWN = 0.010
## Less than this share of a bone is left out.
CRUMB = 0.02


def mixed(a: dict, b: dict, t: float) -> dict:
    out = {k: v * (1.0 - t) for k, v in a.items()}
    for k, v in b.items():
        out[k] = out.get(k, 0.0) + v * t
    return out


def on_sleeves(me: bpy.types.Mesh) -> list:
    """For each point of the shirt how much of it belongs to an arm (0 the body, 1 the sleeve). Under the armpits the two
    lie close, so there it goes by what hangs together, not by the distance."""
    near: list = [[] for _v in me.vertices]
    for e in me.edges:
        a, b = e.vertices
        near[a].append(b)
        near[b].append(a)
    found = {v.index for v in me.vertices if abs(v.co.x) > SLEEVE_X and v.co.z < PIT_Z}
    edge = list(found)
    while edge:
        for i in near[edge.pop()]:
            if i not in found and me.vertices[i].co.z < PIT_Z:
                found.add(i)
                edge.append(i)
    low, high = ARMHOLE
    share = [(1.0 if v.index in found else 0.0) if v.co.z < PIT_Z else ease((abs(v.co.x) - low) / (high - low)) for v in me.vertices]
    for _i in range(ARMHOLE_EVEN):
        share = [s if v.co.z < PIT_Z - 0.06 else 0.5 * s + 0.5 * sum(share[k] for k in near[v.index]) / len(near[v.index])
                 for s, v in zip(share, me.vertices)]
    return share


def body_weights(p: Vector) -> dict:
    """The body's bones; low down the cloth also gives way to a lifted thigh."""
    share = HEM_SHARE * ease((HEM_TOP - p.z) / 0.15) * (HEM_MIDDLE + (1.0 - HEM_MIDDLE) * ease(abs(p.x) / HIP_X))
    right = ease((p.x + 0.11) / 0.22)  # wide, or a step shows in the hem between a leg ahead and one behind
    return mixed(torso_weights(p), {"thigh.R": right, "thigh.L": 1.0 - right}, share)


def arm_weights(p: Vector, elbow: float) -> dict:
    tag = "R" if p.x > 0.0 else "L"
    fore = ease((elbow + 0.036 - p.z) / 0.072)
    return {"upper_arm." + tag: 1.0 - fore, "forearm." + tag: fore}


def weigh_shirt(ob: bpy.types.Object, at: list, on_arm: list, elbow: float = tamer_shape.ELBOW[2]) -> None:
    """The shirt's bone weights with its points at `at`, `on_arm` of each going with an arm that bends at the height `elbow`."""
    ob.vertex_groups.clear()
    for i, (p, share) in enumerate(zip(at, on_arm)):
        held = mixed(body_weights(p), arm_weights(p, elbow), share)
        held = {bone: w for bone, w in held.items() if w > CRUMB}
        for bone, w in held.items():
            (ob.vertex_groups.get(bone) or ob.vertex_groups.new(name=bone)).add([i], w / sum(held.values()), "REPLACE")


def leg_weights(p: Vector) -> dict:
    down = 0.96 * ease((HIP_Z + 0.055 - p.z) / 0.13)
    # Over the crotch the two sides share the cloth; below it each leg is its own.
    half = 0.008 + 0.032 * ease((p.z - 0.615) / 0.065)
    right = ease((p.x + half) / (2.0 * half))
    # The bend is a little higher in front than behind.
    shin = ease((KNEE_Z + 0.060 + 0.10 * p.y - p.z) / 0.120)
    foot = 0.25 * ease((0.180 - p.z) / 0.03)
    out = {"hips": 0.0 if shin > 0.0 else 1.0 - down}  # below the hips' reach everything is the leg's
    for tag, share in (("R", right), ("L", 1.0 - right)):
        out["thigh." + tag] = down * share * (1.0 - shin)
        out["shin." + tag] = down * share * shin * (1.0 - foot)
        out["foot." + tag] = down * share * shin * foot
    return out


def load(stand_in: Callable) -> dict:
    """The source's parts by name, each an object with the colours `stand_in` gives for its materials' names."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=SOURCE)
    out = {}
    for o in [o for o in bpy.data.objects if o not in before]:
        if o.type == "MESH":
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.transform(o.matrix_world)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
            me = bpy.data.meshes.new(o.name)
            bm.to_mesh(me)
            bm.free()
            for m in o.data.materials:
                me.materials.append(stand_in(m.name.split(".")[0]))
            for p in me.polygons:
                p.use_smooth = True
            out[o.name] = bpy.data.objects.new(o.name.replace("_", "."), me)
            bpy.context.scene.collection.objects.link(out[o.name])
        bpy.data.objects.remove(o)
    missing = set(PARTS) - set(out)
    if missing:
        raise RuntimeError("%s has no part called %s" % (SOURCE, ", ".join(sorted(missing))))
    return out


def between(z: float, low: float, high: float) -> float:
    """A soft hill from `low` to `high`."""
    return math.sin(math.pi * (z - low) / (high - low)) ** 2 if low < z < high else 0.0


def sleeve_fold(p: Vector) -> float:
    """The sleeve bunches slantwise round the elbow."""
    return ELBOW_FOLD * math.sin(2.0 * math.pi * (p.z + 0.35 * p.y) / 0.062) * between(p.z, base.ELBOW[2] - 0.115, base.ELBOW[2] + 0.095)


def leg_fold(p: Vector) -> float:
    """The joggers' cloth: fuller round seat and thighs (not between the legs), sagging in rolls on to the cuffs."""
    x = abs(p.x) - HIP_X
    round_ = math.atan2(p.y, x)
    sag = CUFF_FOLD * math.sin(2.0 * math.pi * (p.z + 0.010 * math.sin(2.0 * round_ + 0.8)) / 0.060) * between(p.z, 0.175, 0.385)
    return sag + WIDER * between(p.z, 0.40, 0.90) * ease((x + 0.05) / 0.07)


def round_off(ob: bpy.types.Object, low: float, high: float) -> None:
    """Takes the source's sharp corners off the cloth between two heights (metres)."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for _i in range(4):
        bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if low < v.co.z < high], factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=False)
    bm.to_mesh(ob.data)
    bm.free()


def push(ob: bpy.types.Object, by: list) -> None:
    """Moves each point along the way it faces."""
    for v, normal, far in zip(ob.data.vertices, [v.normal.copy() for v in ob.data.vertices], by):
        v.co += normal * far


def turn_in(bm: bmesh.types.BMesh, rim: list, to: Callable) -> None:
    """Faces from the open edges `rim` to the places `to` gives for their points, seen from the open side."""
    ends = list(dict.fromkeys(v for e in rim for v in e.verts))  # always in the same order: a rebuild gives the same shirt
    if len(ends) < 6:
        raise RuntimeError("the shirt lacks one of its open ends")
    middle = sum((v.co for v in ends), Vector()) / len(ends)
    inner = {v: bm.verts.new(to(v.co, middle)) for v in ends}
    for e in rim:
        face = e.link_faces[0]
        loop = next(x for x in face.loops if x.edge == e)
        a, b = loop.vert, loop.link_loop_next.vert
        turned = bm.faces.new((b, a, inner[a], inner[b]))
        turned.material_index, turned.smooth = face.material_index, True


def close_ends(me: bpy.types.Mesh) -> None:
    """Turns the sleeves' ends and the neckline in, so nobody looks into the shirt past the wrist or the neck."""
    bm = bmesh.new()
    bm.from_mesh(me)
    for side in (-1.0, 1.0):
        turn_in(bm, [e for e in bm.edges if e.is_boundary and all(v.co.x * side > SLEEVE_X and v.co.z < PIT_Z for v in e.verts)],
                lambda p, middle: middle + (p - middle) * CUFF_IN + Vector((0.0, 0.0, CUFF_UP)))
    turn_in(bm, [e for e in bm.edges if e.is_boundary and all(v.co.z > PIT_Z for v in e.verts)],
            lambda p, middle: Vector((middle.x, middle.y, p.z - NECK_DOWN)) + Vector((p.x - middle.x, p.y - middle.y, 0.0)).normalized() * NECK_IN)
    bm.to_mesh(me)
    bm.free()


def build(stand_in: Callable) -> tuple:
    """(shirt, joggers, [left shoe, right shoe]) as weighted objects."""
    parts = load(stand_in)
    top = parts["shirt"]
    close_ends(top.data)
    shares = on_sleeves(top.data)
    push(top, [share * sleeve_fold(v.co) for v, share in zip(top.data.vertices, shares)])
    round_off(parts["joggers"], 0.19, 0.44)
    push(parts["joggers"], [leg_fold(v.co) for v in parts["joggers"].data.vertices])
    for v, share in zip(top.data.vertices, shares):
        v.co.z -= LONGER * (1.0 - share) * max(0.0, LONGER_FROM - v.co.z) / (LONGER_FROM - HEM_Z)
        v.co.y *= 1.0 + SLACK * (1.0 - share) * ease((SLACK_FROM - v.co.z) / 0.22)
        behind = max(0.0, -v.co.y / max(v.co.xy.length, 1e-6)) ** 4
        v.co.z += HEM_BACK * behind * (1.0 - share) * min(1.0, max(0.0, LONGER_FROM - v.co.z) / (LONGER_FROM - HEM_Z))
    weigh_shirt(top, [v.co.copy() for v in top.data.vertices], shares, base.ELBOW[2])
    return top, weigh(parts["joggers"], leg_weights), [weigh(parts["shoe_" + tag], "foot." + tag) for tag in "LR"]
