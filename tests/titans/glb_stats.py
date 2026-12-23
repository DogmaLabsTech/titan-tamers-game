"""Reads a titan GLB without Blender or Godot: its geometry stats (triangles, rest-pose bounds, bones,
clips) and which parts of the file differ from another GLB. Used by titan_shapes.py.

  python3 tests/titans/glb_stats.py <a.glb> [<b.glb>]   prints the stats (and what differs from b)
"""

import json
import os
import struct
import sys

COMPONENT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(path: str) -> tuple:
    """(json document, binary chunk) of a GLB."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"glTF":
        raise ValueError(f"{path} is not a GLB")
    json_len = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + json_len])
    bin_len = struct.unpack_from("<I", data, 20 + json_len)[0]
    start = 20 + json_len + 8
    return doc, data[start:start + bin_len]


def accessor(doc: dict, blob: bytes, index: int) -> list:
    """An accessor's values as a flat list (tightly packed views only, as Blender writes them)."""
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    fmt, size = COMPONENT[acc["componentType"]]
    count = acc["count"] * WIDTH[acc["type"]]
    stride = view.get("byteStride")
    if stride and stride != size * WIDTH[acc["type"]]:
        raise ValueError("interleaved views are not read here")
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    return list(struct.unpack_from(f"<{count}{fmt}", blob, start))


def stats(path: str) -> dict:
    """Triangles, bounds (glTF axes, metres), bone names, clip names and file size (positions()
    gives the vertex positions)."""
    doc, _ = read(path)
    tris, lo, hi = 0, [float("inf")] * 3, [float("-inf")] * 3
    for mesh in doc.get("meshes", []):
        for prim in mesh["primitives"]:
            pos = doc["accessors"][prim["attributes"]["POSITION"]]
            if "indices" in prim:
                tris += doc["accessors"][prim["indices"]]["count"] // 3
            else:
                tris += pos["count"] // 3
            for a in range(3):
                lo[a] = min(lo[a], pos["min"][a])
                hi[a] = max(hi[a], pos["max"][a])
    bones = sorted(doc["nodes"][j]["name"] for skin in doc.get("skins", []) for j in skin["joints"])
    clips = sorted(a["name"] for a in doc.get("animations", []))
    return {"tris": tris, "bounds": [lo, hi], "bones": bones, "clips": clips, "bytes": os.path.getsize(path)}


def positions(path: str) -> list:
    """Every vertex position of every primitive, [(x, y, z), ...] in glTF axes."""
    doc, blob = read(path)
    out = []
    for mesh in doc.get("meshes", []):
        for prim in mesh["primitives"]:
            v = accessor(doc, blob, prim["attributes"]["POSITION"])
            out += [tuple(v[i:i + 3]) for i in range(0, len(v), 3)]
    return out


def differences(a: str, b: str) -> list:
    """Plain-word list of what differs between two GLBs: the JSON part, and each buffer view by
    what it holds (an image, a mesh attribute, an animation...)."""
    da, ba = read(a)
    db, bb = read(b)
    out = []
    if json.dumps(da, sort_keys=True) != json.dumps(db, sort_keys=True):
        out.append("the JSON part (layout, names, sizes)")
    names = {}
    for i, img in enumerate(da.get("images", [])):
        names[img["bufferView"]] = f"image {img.get('name', i)}"
    for mesh in da.get("meshes", []):
        for prim in mesh["primitives"]:
            for attr, idx in prim["attributes"].items():
                names[da["accessors"][idx]["bufferView"]] = f"mesh {attr}"
            if "indices" in prim:
                names[da["accessors"][prim["indices"]]["bufferView"]] = "mesh triangles"
    for anim in da.get("animations", []):
        for s in anim["samplers"]:
            for key in ("input", "output"):
                names.setdefault(da["accessors"][s[key]]["bufferView"], f"animation {anim['name']}")
    for skin in da.get("skins", []):
        if "inverseBindMatrices" in skin:
            names[da["accessors"][skin["inverseBindMatrices"]]["bufferView"]] = "skin bind matrices"
    views_b = db.get("bufferViews", [])
    for i, view in enumerate(da.get("bufferViews", [])):
        chunk_a = ba[view.get("byteOffset", 0):view.get("byteOffset", 0) + view["byteLength"]]
        if i >= len(views_b):
            out.append(f"view {i} ({names.get(i, '?')}) only in the first")
            continue
        vb = views_b[i]
        chunk_b = bb[vb.get("byteOffset", 0):vb.get("byteOffset", 0) + vb["byteLength"]]
        if chunk_a != chunk_b:
            label = names.get(i, "?")
            if label not in out:
                out.append(label)
    return out


if __name__ == "__main__":
    s = stats(sys.argv[1])
    print(json.dumps(s))
    if len(sys.argv) > 2:
        print("differs in:", differences(sys.argv[1], sys.argv[2]) or "nothing")
