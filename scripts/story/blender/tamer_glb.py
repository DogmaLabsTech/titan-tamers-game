"""Writes the shading of a mesh shape into the finished tamer.glb, for build_tamer.py.

The exporter leaves out what a shape does to the way the surface faces (for every shape or for none, and the face's are
better without). With an arm up the armpit opens out, so there the light needs it: without it the cloth is lit as if it
were still shut, a dark wedge with a hard edge."""

import json
import struct

import numpy as np

from tamer_shape import LIFT_FROM, LIFT_FULL

KINDS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTHS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
## How far each shape is in at an upper arm's turn from hanging down (degrees): tamer_shape.py's LIFT_FROM and LIFT_FULL. Poses below
## LIFT_LEAST don't count; one picture in so many is looked at.
LIFT_LEAST = 0.35
PICTURE_STEP = 6
## The shading is made anew from the first of these faults up (degrees), wholly at the second.
NEEDS = (8.0, 22.0)
## Turns smaller than this (the length of the change of a normal) are left out.
LEAST = 0.01


def read_part(doc: dict, data: bytes, index: int) -> np.ndarray:
    """An accessor's rows, a sparse one's filled in."""
    at = doc["accessors"][index]
    kind, wide = np.dtype(KINDS[at["componentType"]]), WIDTHS[at["type"]]
    rows = np.zeros((at["count"], wide), kind)
    if "bufferView" in at:
        view = doc["bufferViews"][at["bufferView"]]
        if view.get("byteStride", kind.itemsize * wide) != kind.itemsize * wide:
            raise ValueError("TAMER: the GLB's points are woven together")
        rows = np.frombuffer(data, kind, at["count"] * wide, view.get("byteOffset", 0) + at.get("byteOffset", 0)).reshape(-1, wide).copy()
    if "sparse" in at:
        few = at["sparse"]
        where, what = few["indices"], few["values"]
        ids = np.frombuffer(data, KINDS[where["componentType"]], few["count"], doc["bufferViews"][where["bufferView"]].get("byteOffset", 0) + where.get("byteOffset", 0))
        rows[ids] = np.frombuffer(data, kind, few["count"] * wide, doc["bufferViews"][what["bufferView"]].get("byteOffset", 0) + what.get("byteOffset", 0)).reshape(-1, wide)
    return rows


def ways(points: np.ndarray, faces: np.ndarray, same: np.ndarray) -> np.ndarray:
    """The way the cloth faces at every point: its faces' together, by size. `same`: which points lie on one another."""
    a, b, c = (points[faces[:, k]] for k in range(3))
    each = np.cross(b - a, c - a)
    out = np.zeros((same.max() + 1, 3))
    for k in range(3):
        np.add.at(out, same[faces[:, k]], each)
    out = out[same]
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def turn_of(q: np.ndarray) -> np.ndarray:
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def ease(t: np.ndarray) -> np.ndarray:
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def raised_poses(doc: dict, data: bytes, arm: str) -> list:
    """(how far the arm's shape is in, every joint's matrix) for the moves' pictures with this arm up, every PICTURE_STEP."""
    nodes, skin = doc["nodes"], doc["skins"][0]
    parent = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    binds = read_part(doc, data, skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    at_arm = next(i for i, n in enumerate(nodes) if n.get("name") == arm)
    rest = turn_of(np.array(nodes[at_arm].get("rotation", (0, 0, 0, 1)), float))
    out = []
    for move in doc["animations"]:
        rows = {(c["target"]["node"], c["target"]["path"]): read_part(doc, data, move["samplers"][c["sampler"]]["output"]).astype(float) for c in move["channels"] if c["target"]["path"] != "weights"}
        turns = rows.get((at_arm, "rotation"))
        if turns is None:
            continue
        for k in range(0, len(turns), PICTURE_STEP):
            up = (rest.T @ turn_of(turns[k]))[1, 1]
            lift = float(ease((np.degrees(np.arccos(np.clip(up, -1.0, 1.0))) - LIFT_FROM) / (LIFT_FULL - LIFT_FROM)))
            if lift < LIFT_LEAST:
                continue
            world: dict = {}

            def place(i: int) -> np.ndarray:
                if i not in world:
                    n = nodes[i]
                    own = {what: rows[(i, what)][min(k, len(rows[(i, what)]) - 1)] if (i, what) in rows else np.array(n.get(what, none), float)
                           for what, none in (("translation", (0, 0, 0)), ("rotation", (0, 0, 0, 1)), ("scale", (1, 1, 1)))}
                    m = np.eye(4)
                    m[:3, :3] = turn_of(own["rotation"]) * own["scale"]
                    m[:3, 3] = own["translation"]
                    world[i] = place(parent[i]) @ m if i in parent else m
                return world[i]
            out.append((lift, np.array([place(j) for j in skin["joints"]]) @ binds))
    return out


def light_shapes(glb: str, shapes: tuple) -> None:
    """Gives the mesh shapes `shapes` ("lift_L", "lift_R") their normals: the ones that, carried by the bones, face the way the
    cloth really does in the moves' own poses with that arm up."""
    with open(glb, "rb") as f:
        raw = f.read()
    text_len = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20 + text_len])
    data = bytearray(raw[28 + text_len:28 + text_len + struct.unpack_from("<I", raw, 20 + text_len)[0]])
    mesh = doc["meshes"][0]
    part = mesh["primitives"][0]
    if len(doc["meshes"]) != 1 or len(mesh["primitives"]) != 1:
        raise ValueError("TAMER: the GLB holds more than the one mesh")
    points = read_part(doc, bytes(data), part["attributes"]["POSITION"]).astype(float)
    normals = read_part(doc, bytes(data), part["attributes"]["NORMAL"]).astype(float)
    faces = read_part(doc, bytes(data), part["indices"]).reshape(-1, 3).astype(np.int64)
    same = np.unique(np.round(points * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()
    joints = read_part(doc, bytes(data), part["attributes"]["JOINTS_0"]).astype(np.int64)
    weights = read_part(doc, bytes(data), part["attributes"]["WEIGHTS_0"]).astype(float)
    weights = weights / weights.sum(1, keepdims=True)

    def keep(rows: np.ndarray) -> int:
        data.extend(b"\0" * (-len(data) % 4))
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(data), "byteLength": rows.nbytes})
        data.extend(rows.tobytes())
        return len(doc["bufferViews"]) - 1
    for name in shapes:
        target = part["targets"][mesh["extras"]["targetNames"].index(name)]
        moved = read_part(doc, bytes(data), target["POSITION"]).astype(float)
        # The points the shape moves, and the ones round them.
        close = np.linalg.norm(moved, axis=1) > 0.0005
        for _i in range(2):
            close[faces[close[faces].any(1)].ravel()] = True
            close = np.bincount(same, close)[same] > 0
        wanted, needs, whole = np.zeros_like(points), np.zeros(len(points)), 0.0
        for lift, held in raised_poses(doc, bytes(data), "upper_arm." + name[-1]):
            by = np.einsum("pk,pkij->pij", weights, held[joints])
            placed = np.einsum("pij,pj->pi", by[:, :3, :3], points + moved * lift) + by[:, :3, 3]
            faced = ways(placed, faces, same)
            back = np.linalg.solve(by[:, :3, :3], faced[:, :, None])[:, :, 0]
            back /= np.linalg.norm(back, axis=1, keepdims=True)
            wanted += back * lift
            now = np.einsum("pij,pj->pi", by[:, :3, :3], normals)
            needs += lift * np.degrees(np.arccos(np.clip((now * faced).sum(1) / np.linalg.norm(now, axis=1), -1.0, 1.0)))
            whole += lift
        wanted /= np.maximum(np.linalg.norm(wanted, axis=1, keepdims=True), 1e-9)
        # Only where the shading at rest is off by more than a little, and the points round it.
        much = ease((needs / whole - NEEDS[0]) / (NEEDS[1] - NEEDS[0])) * close
        for _i in range(3):
            much = np.maximum(much, np.bincount(same[faces].ravel(), np.repeat(much[faces].mean(1), 3), same.max() + 1)[same]
                              / np.maximum(np.bincount(same[faces].ravel(), minlength=same.max() + 1)[same], 1)) * close
        lit = normals + (wanted - normals) * much[:, None]
        change = lit / np.linalg.norm(lit, axis=1, keepdims=True) - normals
        ids = np.flatnonzero(np.linalg.norm(change, axis=1) > LEAST)
        rows = change[ids].astype(np.float32)
        doc["accessors"].append({"componentType": 5126, "count": len(points), "type": "VEC3",
                                 "sparse": {"count": len(ids), "indices": {"bufferView": keep(ids.astype(np.uint16 if len(points) < 65536 else np.uint32)), "componentType": 5123 if len(points) < 65536 else 5125},
                                            "values": {"bufferView": keep(rows)}}})
        target["NORMAL"] = len(doc["accessors"]) - 1
        print("TAMER shape %s: %d points shaded anew" % (name, len(ids)))
    data.extend(b"\0" * (-len(data) % 4))
    doc["buffers"][0]["byteLength"] = len(data)
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    with open(glb, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(text) + len(data)))
        f.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
        f.write(struct.pack("<II", len(data), 0x004E4942) + bytes(data))
