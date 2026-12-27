"""Shared steps for the titans' Blender builds (scripts/titans/blender/build_<id>.py).

Each build script imports this file, describes its titan (blobs, hard parts, bones, clips, paint) and
calls the steps in order. The recipe is docs/titan-bar.md:
1. soft body: a metaball sculpt of overlapping blobs, voxel remeshed, smoothed, decimated;
2. paint: soft vertex fields (base colour and masks) turned into a baked colour texture and a baked
   normal map by a procedural shader (scales, chevrons, spots), so the body carries the card's
   painted detail without extra triangles;
3. hard parts: separate clean meshes pushed into the body, each with one flat material;
4. skeleton with heat weights on the body, hard parts riding one bone or the body under them;
5. clips `idle` (loop) and `attack`; 6. export as GLB (textures embedded as JPEG).

Front faces -Y in Blender (+Z in Godot), feet on z = 0, centred on x = 0. Run headless only.

Shape knobs and the part map (assets/titans/README.md):
- A build script names its knobs in one list, KNOBS = [k.knob(name, label, part, default, min, max)],
  and reads their values once at the top, before any shape is made: K = k.knob_values(TITAN_ID, KNOBS).
  A build with no overrides uses every knob's default, so it always makes
  the same model. Each knob's part is a part name or group from the part map (the build checks it).
- Command line, after `--`: --out <glb> [--overrides <json>] [--parts-out <json>] [--knobs-out <json>]
  [--knobs-only] [--blend-dir <folder>] [--texture-size <px>]. --overrides is {knob name: number};
  an empty file means no overrides. An unknown name, a value that is not a number or a value
  outside the knob's min..max is refused (never clamped): the build prints `KNOB ERROR: <why>` and
  exits with code 2 before it makes anything. --knobs-only writes the knobs file and stops.
  Without --blend-dir the .blend and baked PNGs go to a new temporary folder, removed when the
  build ends (pass --blend-dir to keep the .blend, e.g. to look at it in Blender). The build prints
  `triangles: <n>` and an `@@JSON@@{...}` line with the numbers.
- Knobs file (<id>.knobs.json): {"version": 1, "titan": id, "knobs": [{"name", "label" (plain words),
  "part", "min", "max", "default", "unit" ("m", "x" for a factor, or "")}, ...]}.
- Part map (<id>.parts.json), written by finish() from what the build already knows: each soft-body
  blob is labelled with k.labelled(part, blobs) (unlabelled blobs are "Body") and every body vertex
  takes the part of the blob it lies deepest inside (measured to the blob's own ellipsoid surface),
  or, outside every blob, the blob whose surface is nearest; each hard part is
  labelled in k.part(..., label=...) (a build fails on an unlabelled hard part). Layout:
    {"version": 1, "titan": id,
     "space": the axes (glTF model space: metres, +Y up, the titan faces +Z, its own left is +X),
     "parts": [{"id": n, "name": "Left horn", "group": "Horns", "kind": "soft"|"hard",
                "materials": [names], "vertices": count}, ...],
     "vertices": [[x_mm, y_mm, z_mm, part id], ...]   every vertex at rest, in millimetres,
     "texture": {"image": "<id>-colour", "triangles": [[u0, v0, u1, v1, u2, v2, part id], ...]}}
  The texture's triangles are the soft body's, with UVs in 1/10000 (glTF UVs: 0,0 is the image's top
  left). A tool finds the part under a model-space point by its nearest vertex, and the part under a
  texture pixel by the triangle that holds it. Nothing of this goes into the GLB.
"""

import argparse
import json
import math
import atexit
import os
import shutil
import sys
import tempfile

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

MB_SCALE = 0.574  # a lone metaball of radius r shows a surface of radius 0.574 r
BODY_COLOURS = "BodyColour"  # soft base colour per vertex (read by the bake shader only)
BODY_MASKS = "BodyMask"  # three soft masks per vertex (0.5 is the edge), read by the bake shader
BODY_RELIEF = "BodyRelief"  # on the dense copy (with_relief): how high the relief stands, -1 (a groove) to 1 (a ridge)
UV_MARGIN = 0.006  # UV island spacing (about 12 px at 2048)


PART_ATTR = "tt_part"  # per-vertex part id while building (removed before the export)
DEFAULT_PART = "Body"  # the part of a soft-body blob that has no label
PART_PAINT = "PartPaint"  # the hard parts' colour by vertex, times their material's (GLB: COLOR_0)
EYE_MATERIAL = "M_EyePaint"  # painted eyes (cartoon_eye): the toon shader lights them softly and blinks them
EYE_STILL_MATERIAL = "M_EyePaintStill"  # the same without the blink (an eye laid on a separate white)
FLAME_MATERIAL = "M_FlamePaint"  # painted flames (flame_tongue): the toon shader makes them glow and lick


def _argv() -> list:
    return sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True)
    p.add_argument("--blend-dir", default=None, help="where the .blend and baked PNGs go (default: a new temporary folder)")
    p.add_argument("--texture-size", type=int, default=2048)
    p.add_argument("--overrides", default=None, help="JSON file {knob name: number} (read by knob_values)")
    p.add_argument("--parts-out", default=None, help="write the part map here")
    p.add_argument("--knobs-out", default=None, help="write the knobs file here (knob_values)")
    p.add_argument("--knobs-only", action="store_true", help="write the knobs file and stop (knob_values)")
    a = p.parse_args(_argv())
    if a.blend_dir is None:  # a folder of its own, removed when Blender exits (pass --blend-dir to keep the .blend)
        a.blend_dir = tempfile.mkdtemp(prefix="titan-build-")
        atexit.register(shutil.rmtree, a.blend_dir, True)
    return a


# ---- shape knobs (see the top of this file) -----------------------------------------------------
KNOB_UNITS = ("m", "x", "")
_KNOBS: dict = {}  # the running build's {"titan", "knobs", "values"}, set by knob_values


class KnobError(ValueError):
    """A plain-words reason an override (or a knob list) is refused."""


def knob(name: str, label: str, part: str, default: float, lo: float, hi: float, unit: str = "") -> dict:
    """One shape knob: a real number of the build (a blob size, a length; unit "m") or a factor on
    a group of them (unit "x", default 1.0), shown as `label`, changing `part`."""
    return {"name": name, "label": label, "part": part, "min": lo, "max": hi, "default": default, "unit": unit}


def default(knobs: list, name: str) -> float:
    """A knob's default, for proportions that follow it (a part sized from its knob's value over
    its default keeps the same proportion whatever the default is)."""
    return next(kn["default"] for kn in knobs if kn["name"] == name)


def _number(v) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    try:
        return math.isfinite(v)
    except OverflowError:  # an integer too big for a float
        return False


def check_knobs(titan_id: str, knobs: list) -> None:
    """Raises KnobError when a knob list breaks the rules: 4 to 8 knobs, unique lower_case names,
    a label and a part, numbers with min <= default <= max and min < max, a factor's default 1.0."""
    if not 4 <= len(knobs) <= 8:
        raise KnobError(f"{titan_id} has {len(knobs)} knobs; a titan has 4 to 8")
    names = [kn["name"] for kn in knobs]
    if len(set(names)) != len(names):
        raise KnobError(f"{titan_id}: two knobs share a name ({names})")
    for kn in knobs:
        if not kn["name"].replace("_", "").isalnum() or kn["name"] != kn["name"].lower():
            raise KnobError(f"{titan_id}: knob name '{kn['name']}' must be lower_case words")
        if not kn["label"].strip() or not kn["part"].strip():
            raise KnobError(f"{titan_id}: knob '{kn['name']}' needs a label and a part")
        if kn["unit"] not in KNOB_UNITS:
            raise KnobError(f"{titan_id}: knob '{kn['name']}' has unit '{kn['unit']}' (one of {KNOB_UNITS})")
        if not all(_number(kn[f]) for f in ("min", "max", "default")) or not kn["min"] <= kn["default"] <= kn["max"] \
                or not kn["min"] < kn["max"]:
            raise KnobError(f"{titan_id}: knob '{kn['name']}' needs numbers with min < max and the default between them")
        if kn["unit"] == "x" and kn["default"] != 1.0:  # scaled() and stretched() leave the shape as it was only at 1
            raise KnobError(f"{titan_id}: knob '{kn['name']}' is a factor (unit x), so its default must be 1.0")


def read_overrides(titan_id: str, knobs: list, path: str | None) -> dict:
    """{name: value} from an overrides file ({} for none or an empty file). Raises KnobError for a
    file that cannot be read (missing, not UTF-8, a number past Python's digit limit, nested past its
    recursion limit), that is not a JSON object, an unknown knob name, a value that is not a number, or a value
    outside the knob's min..max (refused, never clamped)."""
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise KnobError(f"cannot read the overrides file {path}: {e.strerror}") from None
    except UnicodeDecodeError:
        raise KnobError(f"the overrides file {path} is not text (not UTF-8); write it as {{knob name: number}}") from None
    if not text.strip():
        print(f"knobs: the overrides file {path} is empty: building {titan_id} with every knob at its default")
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        raise KnobError(f"the overrides file {path} is not JSON ({e.msg}, line {e.lineno})") from None
    except ValueError:  # e.g. an integer longer than Python's digit limit (4300)
        raise KnobError(f"the overrides file {path} holds a number too long to read; use a plain number") from None
    except RecursionError:
        raise KnobError(f"the overrides file {path} is nested too deeply to read; write it as {{knob name: number}}") from None
    if not isinstance(data, dict):
        raise KnobError(f"the overrides file {path} must hold {{knob name: number}}, not a {type(data).__name__}")
    by_name = {kn["name"]: kn for kn in knobs}
    for name, v in data.items():
        if name not in by_name:
            raise KnobError(f"'{name}' is not a knob of {titan_id}; its knobs are: {', '.join(by_name)}")
        kn = by_name[name]
        if not _number(v):
            shown = json.dumps(v)
            raise KnobError(f"{kn['label']} ({name}) must be a number, not {shown if len(shown) <= 40 else shown[:37] + '...'}")
        if not kn["min"] <= v <= kn["max"]:
            raise KnobError(f"{kn['label']} ({name}) must be between {kn['min']} and {kn['max']}; got {v}")
    return dict(data)


def knobs_document(titan_id: str, knobs: list) -> dict:
    return {"version": 1, "titan": titan_id, "knobs": knobs}


def write_json(path: str, doc: dict, compact: bool = False) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        if compact:
            f.write(json.dumps(doc, separators=(",", ":")))
        else:
            json.dump(doc, f, indent=1)
        f.write("\n")


def knob_values(titan_id: str, knobs: list) -> dict:
    """The value of every knob for this build: its default, or the --overrides file's value.
    Writes the knobs file when --knobs-out is given (and stops after it with --knobs-only). A bad
    knob list or override prints `KNOB ERROR: <why>` and exits with code 2, before any shape is made."""
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--overrides", default=None)
    p.add_argument("--knobs-out", default=None)
    p.add_argument("--knobs-only", action="store_true")
    a, _ = p.parse_known_args(_argv())
    try:
        check_knobs(titan_id, knobs)
        given = read_overrides(titan_id, knobs, a.overrides)
    except KnobError as e:
        print(f"KNOB ERROR: {e}", file=sys.stderr, flush=True)
        sys.exit(2)
    values = {kn["name"]: given.get(kn["name"], kn["default"]) for kn in knobs}
    _KNOBS.update(titan=titan_id, knobs=knobs, values=values)
    if a.knobs_out:
        write_json(a.knobs_out, knobs_document(titan_id, knobs))
    if a.knobs_only:
        print(f"knobs: wrote {a.knobs_out}" if a.knobs_out else "knobs: --knobs-only without --knobs-out: nothing to do")
        sys.exit(0)
    changed = {n: v for n, v in values.items() if n in given}
    print(f"knobs: {json.dumps(changed) if changed else 'all at their defaults'}")
    return values


def scaled(half, f: float) -> tuple:
    """Half-sizes times a knob factor; the very same numbers when the factor is 1 (so a default
    build is unchanged to the last bit)."""
    return tuple(half) if f == 1 else tuple(h * f for h in half)


def stretched(origin, point, f: float):
    """A point moved away from (or towards) origin by a knob factor; the very same point when the
    factor is 1."""
    if f == 1:
        return point
    o = Vector(origin)
    moved = o + (Vector(point) - o) * f
    return tuple(moved) if isinstance(point, tuple) else moved


# ---- the part map (see the top of this file) ----------------------------------------------------
_PARTS: dict = {}  # name -> {"id", "name", "group", "kind"}, in the order parts are first named


def side(s: int) -> str:
    """'Left' or 'Right' for a side sign: +1 (+X) is the titan's own left (it faces -Y)."""
    return "Left" if s > 0 else "Right"


def part_id(name: str, kind: str, group: str = "") -> int:
    """The part map id of a part name (registering it the first time it is named)."""
    if not name.strip():
        raise RuntimeError("a part needs a name")
    entry = _PARTS.get(name)
    if entry is None:
        entry = _PARTS[name] = {"id": len(_PARTS), "name": name, "group": group or name, "kind": kind}
    elif entry["kind"] != kind or (group and entry["group"] != group):
        raise RuntimeError(f"part '{name}' is named as {entry['kind']}/{entry['group']} and as {kind}/{group or name}")
    return entry["id"]


class Blob(tuple):
    """A soft-body blob (centre, half-sizes[, rotation]) that knows its part."""
    part = DEFAULT_PART
    group = ""
    hollow = False


def hollow(centre, half) -> Blob:
    """A blob that carves into the sculpt instead of adding to it (a negative metaball): a mouth sunk
    into the head (Magmaw's). It labels no skin; paint the hollow from the body's masks."""
    b = Blob((tuple(centre), tuple(half)))
    b.hollow = True
    return b


def labelled(name: str, blobs: list, group: str = "") -> list:
    """The same blobs, each marked as belonging to part `name` (for the part map)."""
    out = []
    for blob in blobs:
        b = Blob(blob)
        b.part, b.group = name, group
        b.hollow = getattr(blob, "hollow", False)
        out.append(b)
    return out


def label_soft(ob: bpy.types.Object, blobs: list) -> None:
    """Gives every vertex of the soft body the part of the blob with the smallest signed gap to its
    own ellipsoid surface (turned as the blob is; metres outside it, negative inside): the blob the
    vertex lies deepest inside, or the nearest one when it is outside them all. A small blob standing
    out of a big one (a bump, a paw) keeps the skin over it; a small blob sunk inside a big one gives
    up its skin to it (the sculpt barely shows it there either)."""
    me = ob.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    best = np.full(len(co), np.inf)
    label = np.zeros(len(co), dtype=np.int32)
    for blob in blobs:
        if getattr(blob, "hollow", False):
            continue
        rel = co - np.array(blob[0], dtype=float)
        if len(blob) > 2:
            rot = np.array(Euler(tuple(math.radians(a) for a in blob[2]), "XYZ").to_matrix())
            rel = rel @ rot  # into the blob's own axes (rows times the rotation = R^T applied)
        d = np.maximum(np.linalg.norm(rel / np.array(blob[1], dtype=float), axis=1), 1e-9)
        gap = np.linalg.norm(rel, axis=1) * (1.0 - 1.0 / d)  # metres outside its surface (< 0 inside)
        pid = part_id(getattr(blob, "part", DEFAULT_PART), "soft", getattr(blob, "group", ""))
        nearer = gap < best
        best[nearer] = gap[nearer]
        label[nearer] = pid
    _set_part_attr(me, label)


def _set_part_attr(me: bpy.types.Mesh, values) -> None:
    attr = me.attributes.get(PART_ATTR) or me.attributes.new(PART_ATTR, "INT", "POINT")
    attr.data.foreach_set("value", [int(v) for v in values])


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


# ---- materials --------------------------------------------------------------------------------
def materials(palette: dict) -> dict:
    """Flat materials, one per hard-part colour: name -> (colour, roughness, metallic, emission).
    Every part is a closed solid, so back faces are culled (single-sided in the GLB)."""
    mats = {}
    for name, (col, rough, metal, emit) in palette.items():
        mat = bpy.data.materials.new(name)
        mat.use_backface_culling = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (*col, 1.0)
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metal
        if emit > 0:
            bsdf.inputs["Emission Color"].default_value = (*col, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
        mats[name] = mat
    return mats


def link(name: str, me: bpy.types.Mesh) -> bpy.types.Object:
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def bake_modifiers(ob: bpy.types.Object) -> None:
    """Applies the object's modifiers by swapping in its evaluated mesh (no operators)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)


def part(name: str, bm: bmesh.types.BMesh, mat: bpy.types.Material, smooth: bool = False, label: str = "",
         group: str = "", colours: dict | None = None, uvs: dict | None = None, facing: Vector | None = None) -> bpy.types.Object:
    """Turns a bmesh into an object with one material, triangulating any n-gons. label (and group)
    is its plain-word part in the part map ("Left eye", group "Eyes"); finish() refuses a hard part
    without one. colours {BMVert: (r, g, b)} paints it by vertex, times its material's colour (a part
    without gets finish()'s contact shade); uvs {BMVert: (u, v)} gives it UVs of its own, which the
    toon shader reads on eyes and flames (EYE_MATERIAL, FLAME_MATERIAL). facing: every point is lit as
    if it faced that way (a drawn eye: flat and even, however it bulges)."""
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = smooth
    if uvs:
        layer = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for loop in f.loops:
                loop[layer].uv = uvs[loop.vert]
    bm.verts.index_update()
    paint = [(*colours[v], 1.0) for v in bm.verts] if colours else None
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    if paint:
        attr = me.color_attributes.new(PART_PAINT, "FLOAT_COLOR", "POINT")
        for i, c in enumerate(paint):
            attr.data[i].color = c
    if facing is not None:
        # Its back faces get the opposite way: a tangent's sign comes from its face, and the blink moves along it.
        way = facing.normalized()
        lit = [Vector()] * len(me.loops)
        for face in me.polygons:
            for i in face.loop_indices:
                lit[i] = way if face.normal.dot(way) >= 0.0 else -way
        me.normals_split_custom_set(lit)
    if group and not label:
        raise RuntimeError(f"part {name}: a group ('{group}') needs a label too")
    if label:
        _set_part_attr(me, [part_id(label, "hard", group)] * len(me.vertices))
    return link(name, me)


# ---- shapes -----------------------------------------------------------------------------------
def frame_to(z_axis: Vector, centre: Vector, up_hint: Vector = Vector((0, 0, 1))) -> Matrix:
    """A matrix whose local +Z points along z_axis, placed at centre."""
    z = Vector(z_axis).normalized()
    x = Vector(up_hint).cross(z)
    if x.length < 1e-4:
        x = Vector((1, 0, 0)).cross(z)
    x.normalize()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = centre
    return m


def cone(base: Vector, direction: Vector, length: float, radius: float, segs: int = 5) -> bmesh.types.BMesh:
    """A spike or claw: a cone from base along direction."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=radius, radius2=0.0, depth=length)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, length / 2))
    bmesh.ops.transform(bm, matrix=frame_to(direction, base), verts=bm.verts)
    return bm


def claw(base: Vector, direction: Vector, length: float, radius: float, curl: float = 0.35,
         rings: int = 0) -> bmesh.types.BMesh:
    """A curved claw: a cone bent down along its length (curl in metres at the tip per metre). The
    plain cone has no rings between base and tip, so the curl only tilts it; `rings` > 0 builds it
    from that many rings, tapering, so it bends into a hook (Emberclaw's big claws)."""
    if rings > 0:
        bm = bmesh.new()
        layers = []
        for i in range(rings):
            t = i / rings
            r = radius * (1.0 - t) ** 0.8
            layers.append([bm.verts.new((r * math.cos(2 * math.pi * j / 8), r * math.sin(2 * math.pi * j / 8), length * t))
                           for j in range(8)])
        tip = bm.verts.new((0.0, 0.0, length))
        bm.faces.new(list(reversed(layers[0])))
        for lo, hi in zip(layers, layers[1:]):
            for j in range(8):
                bm.faces.new((lo[j], lo[(j + 1) % 8], hi[(j + 1) % 8], hi[j]))
        for j in range(8):
            bm.faces.new((layers[-1][j], layers[-1][(j + 1) % 8], tip))
    else:
        bm = cone(Vector((0, 0, 0)), Vector((0, 0, 1)), length, radius, 6)
    for v in bm.verts:
        t = v.co.z / length
        v.co.y -= curl * length * t * t
    bmesh.ops.transform(bm, matrix=frame_to(direction, base, Vector((0, 0, 1)) if abs(Vector(direction).normalized().z) < 0.9 else Vector((0, 1, 0))),
                        verts=bm.verts)
    return bm


def two_tone_claw(base: Vector, direction: Vector, length: float, radius: float, curl: float, bend: Vector,
                  root: float = 0.45, rings: int = 6) -> tuple:
    """A thick hooked claw in two parts, (root, tip), for two materials (Emberclaw's: dark orange at
    the root, bright yellow at the tip): rings tapering from `radius` to a point `length` along
    `direction`, bending towards `bend` (curl metres at the tip per metre). The root is the share
    `root` of the length, capped; the tip starts half a ring inside it, a little narrower, so no two
    faces lie on each other."""
    seam = max(1, round(rings * root))

    def ring_at(bm, t: float, shrink: float = 1.0) -> list:
        r = radius * (1.0 - t) ** 0.8 * shrink
        return [bm.verts.new((r * math.cos(2 * math.pi * j / 8), r * math.sin(2 * math.pi * j / 8), length * t))
                for j in range(8)]

    def side(bm, layers) -> None:
        for a, b in zip(layers, layers[1:]):
            for j in range(8):
                bm.faces.new((a[j], a[(j + 1) % 8], b[(j + 1) % 8], b[j]))

    lo = bmesh.new()
    layers = [ring_at(lo, i / rings) for i in range(seam + 1)]
    lo.faces.new(list(reversed(layers[0])))
    side(lo, layers)
    lo.faces.new(layers[-1])
    hi = bmesh.new()
    layers = [ring_at(hi, (seam - 0.5) / rings, 0.85)]
    layers += [ring_at(hi, i / rings, 1.0 if i > seam else 0.97) for i in range(seam, rings)]
    hi.faces.new(list(reversed(layers[0])))
    side(hi, layers)
    tip = hi.verts.new((0.0, 0.0, length))
    for j in range(8):
        hi.faces.new((layers[-1][j], layers[-1][(j + 1) % 8], tip))
    for bm in (lo, hi):
        for v in bm.verts:
            t = v.co.z / length
            v.co.y -= curl * length * t * t
        bmesh.ops.transform(bm, matrix=frame_to(direction, base, -Vector(bend)), verts=bm.verts)
    return lo, hi


def shard(base: Vector, direction: Vector, length: float, radius: float, curl: float = 0.12,
          sides: int = 6) -> bmesh.types.BMesh:
    """A crystal spike: flat faces (it is a crystal, not a curved part), a little wider a third of
    the way up than at its base, the tip curling back (`curl` metres per metre of length)."""
    bm = bmesh.new()
    rings = []
    for z, r in ((0.0, 1.0), (0.38, 1.12), (0.72, 0.6)):
        rings.append([bm.verts.new((radius * r * math.cos(2 * math.pi * k / sides),
                                    radius * r * math.sin(2 * math.pi * k / sides), length * z)) for k in range(sides)])
    tip = bm.verts.new((0.0, 0.0, length))
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    for k in range(sides):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
    bm.faces.new(rings[0][::-1])
    for v in bm.verts:
        t = v.co.z / length
        v.co.y -= curl * length * t * t
    up = Vector((0, 0, 1)) if abs(Vector(direction).normalized().z) < 0.9 else Vector((0, 1, 0))
    bmesh.ops.transform(bm, matrix=frame_to(direction, base, up), verts=bm.verts)
    return bm


def gem(centre: Vector, size: Vector, axis: Vector = Vector((0, -1, 0))) -> bmesh.types.BMesh:
    """A diamond (octahedron) with half-sizes size, its long axis along local Z."""
    bm = bmesh.new()
    pts = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)]
    ring = [bm.verts.new((p[0] * size.x, p[1] * size.y, 0)) for p in pts]
    top, bot = bm.verts.new((0, 0, size.z)), bm.verts.new((0, 0, -size.z))
    for i in range(4):
        a, b = ring[i], ring[(i + 1) % 4]
        bm.faces.new((a, b, top))
        bm.faces.new((b, a, bot))
    up = Vector((0, 0, 1)) if abs(Vector(axis).normalized().z) < 0.9 else Vector((0, 1, 0))
    bmesh.ops.transform(bm, matrix=frame_to(axis, centre, up), verts=bm.verts)
    return bm


def ellipsoid(centre: Vector, half: Vector, segs: tuple = (32, 16), rot: Matrix | None = None) -> bmesh.types.BMesh:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs[0], v_segments=segs[1], radius=1.0)
    bmesh.ops.scale(bm, vec=half, verts=bm.verts)
    if rot is not None:
        bmesh.ops.transform(bm, matrix=rot.to_4x4(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=centre, verts=bm.verts)
    return bm


def tube(points: list, radius, sides: int = 8, closed: bool = False) -> bmesh.types.BMesh:
    """A round tube along points; radius is a number or a list (one per point)."""
    bm = bmesh.new()
    rings = []
    count = len(points)
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * count
    for i, p in enumerate(points):
        a = points[(i - 1) % count] if closed or i > 0 else p
        b = points[(i + 1) % count] if closed or i < count - 1 else p
        d = Vector(b) - Vector(a)
        m = frame_to(d, Vector(p), Vector((0.0, 0.0, 1.0)) if abs(d.normalized().z) < 0.9 else Vector((1.0, 0.0, 0.0)))
        rings.append([bm.verts.new(m @ Vector((radii[i] * math.cos(2 * math.pi * k / sides),
                                                radii[i] * math.sin(2 * math.pi * k / sides), 0)))
                      for k in range(sides)])
    for i in range(count if closed else count - 1):
        r0, r1 = rings[i], rings[(i + 1) % count]
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    if not closed:
        bm.faces.new(rings[0][::-1])
        bm.faces.new(rings[-1])
    return bm


def blade(base: Vector, direction: Vector, flat: Vector, length: float, width: float, thickness: float,
          bend: float = 0.0) -> bmesh.types.BMesh:
    """A flat pointed blade (a 4-sided cone squashed along flat), optionally bent sideways towards
    its tip (bend in metres): fin rays, flames, ears, crest spikes."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=1.0, radius2=0.0, depth=length)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, length / 2))
    bmesh.ops.scale(bm, vec=(width, thickness, 1.0), verts=bm.verts)
    if bend:
        bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1e-6],
                                  cuts=3, use_grid_fill=False)
        for v in bm.verts:
            t = v.co.z / length
            v.co.x += bend * t * t
    bmesh.ops.transform(bm, matrix=frame_to(direction, base, flat), verts=bm.verts)
    return bm


def tongue(root: Vector, out: Vector, side: Vector, length: float, width: float, curl: float = 0.3,
           thin: float = 0.45, steps: int = 6, sides: int = 8) -> bmesh.types.BMesh:
    """A flame tongue: a flattened, tapering, curling solid from root along out. Its cross-section is
    an ellipse `width` wide along `side` and `thin` times that across; it swells near the base and
    ends in a point that curls towards `side` by `curl` of its length (an S-bend along the way)."""
    out = Vector(out).normalized()
    side = (Vector(side) - out * Vector(side).dot(out)).normalized()
    across = out.cross(side)
    bm = bmesh.new()
    rings = []
    for i in range(steps):
        t = i / steps
        centre = root + out * (length * t) + side * (curl * length * (t * t - 0.25 * math.sin(math.pi * t)))
        r = width * 0.5 * (1.0 - t) ** 0.7 * (0.8 + 0.8 * math.sin(math.pi * t * 0.9)) / 1.1
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            ring.append(bm.verts.new(centre + side * (math.cos(a) * r) + across * (math.sin(a) * r * thin)))
        rings.append(ring)
    tip = bm.verts.new(root + out * length + side * (curl * length))
    for i in range(steps - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(sides):
            bm.faces.new((r0[j], r0[(j + 1) % sides], r1[(j + 1) % sides], r1[j]))
    for j in range(sides):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % sides], tip))
    bm.faces.new(rings[0][::-1])
    return bm


def slab(outline: list, normal: Vector, thickness: float) -> bmesh.types.BMesh:
    """A flat closed solid from a planar outline (fins, wing membranes): a front and back face joined
    by side quads. The faces are triangle fans from the first point, so the outline must be
    star-shaped around it (every edge point seen straight from it); an n-gon split by Blender gives
    overlapping triangles on a scalloped edge."""
    bm = bmesh.new()
    off = Vector(normal).normalized() * (thickness / 2)
    front = [bm.verts.new(Vector(p) + off) for p in outline]
    back = [bm.verts.new(Vector(p) - off) for p in outline]
    n = len(outline)
    for i in range(1, n - 1):
        bm.faces.new((front[0], front[i], front[i + 1]))
        bm.faces.new((back[0], back[i + 1], back[i]))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[j], front[i], back[i], back[j]))
    return bm


# ---- 1. the soft body: metaball sculpt -> voxel remesh -> smooth -> decimate ------------------
def chain(a, b, ra: float, rb: float, steps: int) -> list:
    """Round blobs from a to b, radius ra to rb: limbs and tails."""
    out = []
    for i in range(steps + 1):
        t = i / steps
        c = Vector(a).lerp(Vector(b), t)
        r = ra + (rb - ra) * t
        out.append((tuple(c), (r, r, r)))
    return out


def path_chain(path: list, steps: int = 2) -> list:
    """Blobs along a centre line [((x, y, z), radius), ...] (tails, necks); more steps per segment
    keep a thin tail from looking like a string of beads."""
    blobs: list = []
    for (a, ra), (b, rb) in zip(path, path[1:]):
        blobs += chain(a, b, ra, rb, steps)[:-1]
    blobs.append((path[-1][0], (path[-1][1],) * 3))
    return blobs


def metaball_mesh(name: str, blobs: list, resolution: float = 0.015) -> bpy.types.Object:
    """blobs: (centre, half-sizes) or (centre, half-sizes, rotation Euler degrees)."""
    mb = bpy.data.metaballs.new(name + "Sculpt")
    mb.resolution = resolution
    mb.threshold = 0.6
    for blob in blobs:
        centre, half = blob[0], blob[1]
        e = mb.elements.new()
        e.type = "ELLIPSOID"
        big = max(half)
        e.co = centre
        e.radius = big / MB_SCALE
        e.size_x, e.size_y, e.size_z = (h / big for h in half)
        e.stiffness = 2.0
        e.use_negative = getattr(blob, "hollow", False)
        if len(blob) > 2:
            e.rotation = Euler(tuple(math.radians(a) for a in blob[2]), "XYZ").to_quaternion()
    mob = bpy.data.objects.new(name + "Sculpt", mb)
    bpy.context.collection.objects.link(mob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mob.evaluated_get(dg))
    bpy.data.objects.remove(mob)
    bpy.data.metaballs.remove(mb)
    return link(name, me)


def remesh_and_sole(ob: bpy.types.Object, voxel: float, sole: bool = True, relax: int = 0) -> None:
    """Fuses the blobs into one even surface and (when it stands) cuts flat soles at z = 0. relax > 0
    adds that many rounds of volume-keeping Laplacian smoothing, which irons out the lumps where
    blobs meet (docs/art-style.md: no lumpy blob surface)."""
    rm = ob.modifiers.new("Remesh", "REMESH")
    rm.mode = "VOXEL"
    rm.voxel_size = voxel
    sm = ob.modifiers.new("Smooth", "SMOOTH")
    sm.factor = 0.6
    sm.iterations = 4
    if relax:
        lap = ob.modifiers.new("Relax", "LAPLACIANSMOOTH")
        lap.iterations = relax
        lap.lambda_factor = 0.8
        lap.use_volume_preserve = True
        lap.use_normalized = True
    bake_modifiers(ob)
    if not sole:
        return
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    cut = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0),
                                 plane_no=(0, 0, 1), clear_inner=True)
    edges = [e for e in cut["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.holes_fill(bm, edges=edges, sides=0)
    bm.to_mesh(ob.data)
    bm.free()


def decimate(ob: bpy.types.Object, target: int) -> None:
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris > target:
        dm = ob.modifiers.new("Decimate", "DECIMATE")
        dm.decimate_type = "COLLAPSE"
        dm.ratio = target / tris
        dm.use_collapse_triangulate = True
        bake_modifiers(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(ob.data)
    bm.free()


def soft_body(name: str, blobs: list, voxel: float, tri_budget: int, sole: bool = True,
              relax: int = 0, shape=None) -> bpy.types.Object:
    """The blobs fused, smoothed (`relax` rounds) and thinned out to `tri_budget` triangles. `shape(ob)` is called in between,
    on the dense smooth sculpt: press the small forms in there (limb_kit.pinch and toe_clefts, eye_socket, eye_rest), and the
    thinning out keeps triangles for them. Pressed into the finished body they come out ragged."""
    ob = metaball_mesh(name, blobs)
    remesh_and_sole(ob, voxel, sole, relax)
    if shape:
        shape(ob)
    decimate(ob, tri_budget)
    for p in ob.data.polygons:
        p.use_smooth = True
    label_soft(ob, blobs)
    return ob


def iron_folds(body: bpy.types.Object, limit: float = 0.4, passes: int = 4) -> int:
    """Smooths away the odd folded corner decimate leaves in a soft body (a point whose faces turn more than
    acos(limit) from its own normal: it catches the light as a hard chip); the flat soles stay. Call it right after soft_body;
    returns how many points it moved."""
    moved = set()
    bm = bmesh.new()
    bm.from_mesh(body.data)
    for _ in range(passes):
        bm.normal_update()
        folded = [v for v in bm.verts if v.link_faces and v.co.z > 0.01 and min(f.normal.dot(v.normal) for f in v.link_faces) < limit]
        if not folded:
            break
        to = {v: sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) for v in folded}
        for v, co in to.items():
            v.co = co
            moved.add(v.index)
    bm.to_mesh(body.data)
    bm.free()
    body.data.update()
    return len(moved)


# ---- 2. paint: vertex fields -> procedural shader -> baked textures ---------------------------
def paint_fields(ob: bpy.types.Object, base_fn, mask_fn) -> None:
    """Stores the soft base colour and three masks per vertex. base_fn(co, n) -> (r, g, b) and
    mask_fn(co, n) -> (a, b, c), each mask 0..1 with its edge at 0.5 (the shader sharpens it there,
    so a soft field still gives a crisp, clean border in the texture)."""
    me = ob.data
    cols = me.color_attributes.new(BODY_COLOURS, "FLOAT_COLOR", "POINT")
    masks = me.color_attributes.new(BODY_MASKS, "FLOAT_COLOR", "POINT")
    for v in me.vertices:
        cols.data[v.index].color = (*base_fn(v.co, v.normal), 1.0)
        masks.data[v.index].color = (*mask_fn(v.co, v.normal), 1.0)


class Shader:
    """Builds the bake shader for the body: a colour chain and a height chain, grown step by step
    by region(), scales(), chevrons() and spots(). Positions are object space (metres)."""

    def __init__(self, mat: bpy.types.Material):
        self.tree = mat.node_tree
        self.tree.nodes.clear()
        attr = self.node("ShaderNodeAttribute", attribute_name=BODY_COLOURS)
        self.colour = attr.outputs["Color"]
        masks = self.node("ShaderNodeAttribute", attribute_name=BODY_MASKS)
        sep = self.node("ShaderNodeSeparateColor")
        self.link(masks.outputs["Color"], sep.inputs[0])
        self.masks = [sep.outputs[i] for i in range(3)]
        self.pos = self.node("ShaderNodeTexCoord").outputs["Object"]
        self.height = self.value(0.0)
        self.base_rough = 0.55  # bake_body sets the body's own
        self.roughness = None  # these two only once rough(), fuzz() or clear() is called: the surface picture
        self.nature = None
        # How high the relief stands here (bake_body's `relief`): -1 the bottom of a groove, 1 a ridge, 0 without a relief.
        # Paint and glow that must lie in its grooves read this (groove()): a pattern of their own would run beside them.
        self.relief = self.node("ShaderNodeAttribute", attribute_name=BODY_RELIEF).outputs["Fac"]
        self.curve = None  # the game mesh's own curvature, while a dense copy is baked from

    def groove(self, at: float = -0.5, full: float = -0.92):
        """A mask of the relief's grooves (rk.plates, rk.folds): 0 where it stands higher than `at`, 1 at `full` and
        deeper. For what lies in them: lava (tint() and add_glow() with it), moss, dirt. 0 everywhere without a relief."""
        return self.ramp(self.relief, at, full)

    def node(self, kind: str, **props):
        n = self.tree.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        if kind.startswith("ShaderNodeTex") and "Scale" in n.inputs:
            n.inputs["Scale"].default_value = 1.0  # sizes come from scaled_pos (Blender's default is 5)
        return n

    def link(self, a, b) -> None:
        self.tree.links.new(a, b)

    def value(self, v: float):
        n = self.node("ShaderNodeValue")
        n.outputs[0].default_value = v
        return n.outputs[0]

    def math(self, op: str, a, b=None):
        n = self.node("ShaderNodeMath", operation=op)
        for i, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[i].default_value = x
            else:
                self.link(x, n.inputs[i])
        return n.outputs[0]

    def ramp(self, x, lo: float, hi: float, to_lo: float = 0.0, to_hi: float = 1.0):
        """Smoothstep from lo..hi onto to_lo..to_hi (clamped)."""
        n = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP", clamp=True)
        self.link(x, n.inputs["Value"])
        n.inputs["From Min"].default_value = lo
        n.inputs["From Max"].default_value = hi
        n.inputs["To Min"].default_value = to_lo
        n.inputs["To Max"].default_value = to_hi
        return n.outputs["Result"]

    def mix(self, a, b, fac, mode: str = "MIX"):
        n = self.node("ShaderNodeMix", data_type="RGBA", blend_type=mode, clamp_result=True)
        if isinstance(fac, (int, float)):
            n.inputs["Factor"].default_value = fac
        else:
            self.link(fac, n.inputs["Factor"])
        for sock, x in ((n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(x, (tuple, list)):
                sock.default_value = (*x, 1.0)
            else:
                self.link(x, sock)
        return n.outputs[2]

    def scaled_pos(self, scale):
        n = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
        self.link(self.pos, n.inputs[0])
        n.inputs[1].default_value = scale if isinstance(scale, (tuple, list)) else (scale,) * 3
        return n.outputs[0]

    def comp(self, axis: int):
        sep = self.node("ShaderNodeSeparateXYZ")
        self.link(self.pos, sep.inputs[0])
        return sep.outputs[axis]

    def edge(self, mask: int, width: float = 0.08):
        """The sharpened mask: 0 outside, 1 inside, a crisp edge where the soft mask is 0.5."""
        return self.ramp(self.masks[mask], 0.5 - width / 2, 0.5 + width / 2)

    def region(self, mask: int, colour: tuple, line_dark: float = 0.0, line_width: float = 0.05,
               width: float = 0.08) -> None:
        """Paints a region (belly, cheeks) its colour, with an optional darker outline."""
        inside = self.edge(mask, width)
        self.colour = self.mix(self.colour, colour, inside)
        if line_dark > 0:
            dist = self.math("ABSOLUTE", self.math("SUBTRACT", self.masks[mask], 0.5))
            line = self.ramp(dist, line_width * 0.4, line_width, 1.0, 0.0)
            self.colour = self.mix(self.colour, (0, 0, 0), self.math("MULTIPLY", line, line_dark))

    def add_height(self, h, amount: float) -> None:
        self.height = self.math("ADD", self.height, self.math("MULTIPLY", h, amount))

    def scales(self, weight, size: float, dark: float, depth: float, jitter: float = 0.12, groove: float = 0.11,
               stretch: tuple = (1.0, 1.0, 1.0)) -> None:
        """Voronoi scales: dark grooves between cells, each cell a slight dome with its own shade.
        weight is a socket (0..1) or 1.0; size is the scale's width in metres."""
        p = self.scaled_pos(tuple(s / size for s in stretch))
        edge = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="DISTANCE_TO_EDGE")
        self.link(p, edge.inputs["Vector"])
        cell = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")
        self.link(p, cell.inputs["Vector"])
        lines = self.ramp(edge.outputs["Distance"], 0.0, groove, 1.0, 0.0)
        dome = self.ramp(cell.outputs["Distance"], 0.0, 0.7, 1.0, 0.0)
        w = weight if not isinstance(weight, (int, float)) else self.value(weight)
        shade = self.math("MULTIPLY", self.math("SUBTRACT", self.node_out_bw(cell.outputs["Color"]), 0.5), jitter * 2)
        tone = self.math("MULTIPLY", self.math("SUBTRACT", 1.0, self.math("MULTIPLY", lines, dark)),
                         self.math("ADD", 1.0, shade))
        tone = self.math("ADD", 1.0, self.math("MULTIPLY", self.math("SUBTRACT", tone, 1.0), w))
        self.colour = self.mix(self.colour, self.grey(tone), 1.0, "MULTIPLY")
        self.add_height(self.math("MULTIPLY", self.math("SUBTRACT", self.math("MULTIPLY", dome, 0.6), lines), w), depth)

    def node_out_bw(self, colour):
        n = self.node("ShaderNodeRGBToBW")
        self.link(colour, n.inputs[0])
        return n.outputs[0]

    def grey(self, v):
        n = self.node("ShaderNodeCombineColor")
        for i in range(3):
            self.link(v, n.inputs[i])
        return n.outputs[0]

    def chevrons(self, weight, spacing: float, slope: float, dark: float, depth: float, z0: float = 0.0,
                 line: float = 0.12, centre_line: float = 0.0) -> None:
        """Lines of V shapes across a region: z - slope*|x| = z0 + k*spacing. slope > 0 points the
        V down (Diamondknite's belly plates), < 0 points it up (Drageen's leaf veins). centre_line
        adds a line down the middle (a leaf's mid-rib), its half-width in metres."""
        x = self.math("ABSOLUTE", self.comp(0))
        v = self.math("DIVIDE", self.math("SUBTRACT", self.math("SUBTRACT", self.comp(2), z0),
                                          self.math("MULTIPLY", x, slope)), spacing)
        tri = self.math("PINGPONG", v, 0.5)  # 0 on a line, 0.5 between lines
        lines = self.ramp(tri, line * 0.35, line, 1.0, 0.0)
        if centre_line > 0:
            lines = self.math("MAXIMUM", lines, self.ramp(x, centre_line * 0.5, centre_line, 1.0, 0.0))
        lw = self.math("MULTIPLY", lines, weight)
        self.colour = self.mix(self.colour, self.grey(self.math("SUBTRACT", 1.0, self.math("MULTIPLY", lw, dark))), 1.0, "MULTIPLY")
        between = self.ramp(tri, 0.1, 0.5)  # each plate bulges a little between the lines
        self.add_height(self.math("MULTIPLY", self.math("SUBTRACT", self.math("MULTIPLY", between, 0.4), lines), weight), depth)

    def spots(self, weight, size: float, radius: float, colour: tuple, bump: float = 0.0, amount: float = 1.0,
              seed_scale: tuple = (1.0, 1.0, 1.0), ring: tuple | None = None) -> None:
        """Round spots of a colour (Drageen's red dots, Bubbo's bubbles): one per voronoi cell of
        `size` metres, its radius a share of the cell (radius 0..0.5), sizes varying per cell.
        ring = (colour, width) draws a lighter rim around each spot."""
        p = self.scaled_pos(tuple(s / size for s in seed_scale))
        cell = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")
        cell.inputs["Randomness"].default_value = 0.85
        self.link(p, cell.inputs["Vector"])
        r = self.math("MULTIPLY", self.math("ADD", 0.55, self.math("MULTIPLY", self.node_out_bw(cell.outputs["Color"]), 0.9)), radius)
        d = self.math("DIVIDE", cell.outputs["Distance"], r)
        spot = self.ramp(d, 0.85, 1.0, 1.0, 0.0)
        sw = self.math("MULTIPLY", self.math("MULTIPLY", spot, weight), amount)
        if ring is not None:
            rim = self.math("MULTIPLY", self.ramp(self.math("ABSOLUTE", self.math("SUBTRACT", d, 1.0)), 0.0, ring[1], 1.0, 0.0), weight)
            self.colour = self.mix(self.colour, ring[0], self.math("MULTIPLY", rim, amount))
        self.colour = self.mix(self.colour, colour, sw)
        if bump:
            dome = self.math("MULTIPLY", self.math("SUBTRACT", 1.0, self.math("MINIMUM", d, 1.0)), weight)
            self.add_height(dome, bump)

    def hue_sat(self, colour, hue: float = 0.0, sat: float = 1.0, val: float = 1.0):
        """The colour turned by `hue` (share of the wheel), its saturation and value times sat and val."""
        n = self.node("ShaderNodeHueSaturation")
        n.inputs["Hue"].default_value = 0.5 + hue
        n.inputs["Saturation"].default_value = sat
        n.inputs["Value"].default_value = val
        self.link(colour, n.inputs["Color"])
        return n.outputs["Color"]

    def drift(self, amount: float = 1.0) -> None:
        """Colour that wanders like a painter's: big soft patches a touch warmer and a touch cooler, and
        faint broad brush strokes. Works on any colour (it turns the hue the paint already has)."""
        big = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        big.inputs["Detail"].default_value = 1.5
        self.link(self.scaled_pos(1 / 0.16), big.inputs["Vector"])
        warm = self.ramp(big.outputs["Fac"], 0.5, 0.72)
        cool = self.ramp(big.outputs["Fac"], 0.5, 0.28)
        self.colour = self.mix(self.colour, self.hue_sat(self.colour, 0.018, 0.96, 1.1), self.math("MULTIPLY", warm, amount))
        self.colour = self.mix(self.colour, self.hue_sat(self.colour, -0.018, 1.06, 0.88), self.math("MULTIPLY", cool, amount))
        self.noise(amount, size=0.045, amount=0.05, stretch=(1.0, 0.45, 0.3))

    def soft_light(self, ao: float, top: float, rich: float = 1.0) -> None:
        """Paints in soft shade: darker in creases and folds (ambient occlusion, share `ao`) and a
        little lighter where the surface faces up (share `top`), like a painted model. `rich` (0 to 1)
        is how much the shade is a painter's: creases go deeper and more colourful, never grey; ridges
        catch a lighter edge and hollows sink (the surface's curvature)."""
        if top:
            nz = self.node("ShaderNodeSeparateXYZ")
            self.link(self.node("ShaderNodeNewGeometry").outputs["Normal"], nz.inputs[0])
            self.colour = self.mix(self.colour, self.grey(self.math("ADD", 1.0, self.math("MULTIPLY", nz.outputs["Z"], top))),
                                   1.0, "MULTIPLY")
        if rich:
            point = self.curve or self.node("ShaderNodeNewGeometry").outputs["Pointiness"]
            ridge = self.math("MULTIPLY", self.ramp(point, 0.515, 0.6), 0.55 * rich)
            hollow_ = self.math("MULTIPLY", self.ramp(point, 0.485, 0.4), 0.6 * rich)
            self.colour = self.mix(self.colour, self.hue_sat(self.colour, 0.008, 0.9, 1.3), ridge)
            self.colour = self.mix(self.colour, self.hue_sat(self.colour, -0.006, 1.05, 0.62), hollow_)
        if ao:
            node = self.node("ShaderNodeAmbientOcclusion", samples=16, only_local=True)
            node.inputs["Distance"].default_value = 0.12
            deep = self.hue_sat(self.colour, -0.008 * rich, 1.0 + 0.08 * rich, 1.0 - ao)
            self.colour = self.mix(deep, self.colour, node.outputs["AO"])

    def relief_light(self, rich: float = 1.0) -> None:
        """Paints the relief (with_relief) as soft_light paints the big shapes: its creases deeper and more colourful, its
        ridges a little lighter."""
        high = self.relief
        self.colour = self.mix(self.colour, self.hue_sat(self.colour, -0.012, 1.08, 0.58), self.math("MULTIPLY", self.ramp(high, -0.1, -0.8), 0.8 * rich))
        self.colour = self.mix(self.colour, self.hue_sat(self.colour, 0.01, 0.94, 1.4), self.math("MULTIPLY", self.ramp(high, 0.2, 0.9), 0.7 * rich))

    def noise(self, weight, size: float, amount: float, stretch: tuple = (1.0, 1.0, 1.0), depth: float = 0.0) -> None:
        """Soft colour breakup (fur streaks with a stretch, mottling without)."""
        p = self.scaled_pos(tuple(s / size for s in stretch))
        n = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        n.inputs["Detail"].default_value = 4.0
        self.link(p, n.inputs["Vector"])
        f = self.math("SUBTRACT", n.outputs["Fac"], 0.5)
        tone = self.math("ADD", 1.0, self.math("MULTIPLY", self.math("MULTIPLY", f, 2 * amount), weight))
        self.colour = self.mix(self.colour, self.grey(tone), 1.0, "MULTIPLY")
        if depth:
            self.add_height(self.math("MULTIPLY", f, weight), depth)

    def fur(self, weight, length: float = 0.06, width: float = 0.015, dark: float = 0.13, light: float = 0.09,
            depth: float = 0.0009, patchy: float = 0.75) -> None:
        """Painted fur: soft overlapping tufts `length` by `width` metres that run down the sides and back
        along the top (front faces -Y), each deeper at its root and lighter at its tip, with fine strands,
        painted and in the normal map (`depth`, metres). `patchy` (0 to 1) lets them fade out in places,
        so it reads as brush work, not as a pattern of scales. Real locks that the light catches come from
        relief_kit.fur_clumps (bake_body(..., relief=)): use this for the fine strands over them."""
        w = weight if not isinstance(weight, (int, float)) else self.value(weight)
        nz = self.node("ShaderNodeSeparateXYZ")
        self.link(self.node("ShaderNodeNewGeometry").outputs["Normal"], nz.inputs[0])
        flat = self.ramp(self.math("ABSOLUTE", nz.outputs["Z"]), 0.55, 0.85)  # 1 where the coat lies along the back
        # the coat is combed a little askew here and there: bend the pattern by a slow noise
        slow = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        slow.inputs["Detail"].default_value = 2.0
        self.link(self.scaled_pos(1 / 0.13), slow.inputs["Vector"])
        push = self.node("ShaderNodeVectorMath", operation="SUBTRACT")
        self.link(slow.outputs["Color"], push.inputs[0])
        push.inputs[1].default_value = (0.5, 0.5, 0.5)
        push2 = self.node("ShaderNodeVectorMath", operation="SCALE")
        self.link(push.outputs[0], push2.inputs[0])
        push2.inputs["Scale"].default_value = 0.045
        bent = self.node("ShaderNodeVectorMath", operation="ADD")
        self.link(self.pos, bent.inputs[0])
        self.link(push2.outputs[0], bent.inputs[1])

        def coat(scale: tuple, axis: int, sign: float) -> tuple:
            """(tone -0.5..0.5 from root to tip, strands -0.5..0.5) with the hair running along `axis`."""
            p = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
            self.link(bent.outputs[0], p.inputs[0])
            p.inputs[1].default_value = scale
            cell = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="SMOOTH_F1")  # F1's cells end in hard borders: scales
            cell.inputs["Randomness"].default_value = 0.9
            cell.inputs["Smoothness"].default_value = 0.55
            self.link(p.outputs[0], cell.inputs["Vector"])
            d = self.node("ShaderNodeVectorMath", operation="SUBTRACT")
            self.link(p.outputs[0], d.inputs[0])
            self.link(cell.outputs["Position"], d.inputs[1])
            sep = self.node("ShaderNodeSeparateXYZ")
            self.link(d.outputs[0], sep.inputs[0])
            along = self.math("MULTIPLY", sep.outputs[axis], sign)
            tone = self.math("SUBTRACT", self.ramp(along, -0.75, 0.75), 0.5)
            fine = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
            fine.inputs["Detail"].default_value = 2.0
            q = self.node("ShaderNodeVectorMath", operation="MULTIPLY")
            self.link(bent.outputs[0], q.inputs[0])
            q.inputs[1].default_value = tuple(x * (2.4 if i != axis else 0.7) for i, x in enumerate(scale))
            self.link(q.outputs[0], fine.inputs["Vector"])
            return tone, self.math("SUBTRACT", fine.outputs["Fac"], 0.5)

        side_tone, side_fine = coat((1 / width, 1 / width, 1 / length), 2, -1.0)
        top_tone, top_fine = coat((1 / width, 1 / length, 1 / width), 1, 1.0)

        def blend(a, b):
            return self.math("ADD", self.math("MULTIPLY", a, self.math("SUBTRACT", 1.0, flat)), self.math("MULTIPLY", b, flat))

        tone, fine = blend(side_tone, top_tone), blend(side_fine, top_fine)
        where = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        where.inputs["Detail"].default_value = 1.0
        self.link(self.scaled_pos(1 / 0.11), where.inputs["Vector"])
        here = self.math("MULTIPLY", w, self.ramp(where.outputs["Fac"], 0.36, 0.6, 1.0 - patchy, 1.0))
        mark = self.math("ADD", self.math("MULTIPLY", tone, 0.85), self.math("MULTIPLY", fine, 0.8))
        self.colour = self.mix(self.colour, self.hue_sat(self.colour, -0.014, 1.1, 1.0 - 2 * dark),
                               self.math("MULTIPLY", self.ramp(mark, 0.0, -0.6), here))
        self.colour = self.mix(self.colour, self.hue_sat(self.colour, 0.014, 0.92, 1.0 + 2 * light),
                               self.math("MULTIPLY", self.ramp(mark, 0.05, 0.6), here))
        self.add_height(self.math("MULTIPLY", self.math("ADD", self.math("MULTIPLY", tone, 0.5), fine), here), depth)

    def oval(self, centre, facing, half: tuple, turn: float = 0.0, soft: float = 0.25, bend: float = 0.0):
        """A mask (0 to 1) shaped like an oval painted onto the skin from outside: `half` (across, up) metres
        round `centre`, seen from the way `facing` points, turned by `turn` degrees and bent into a
        crescent by `bend`. Worked out per texture pixel, so its edge is smooth however few triangles
        the skin has (a vertex mask that small comes out ragged). For gloss marks, blush, brow spots."""
        z = Vector(facing).normalized()
        x = Vector((0, 0, 1)).cross(z)
        x = x.normalized() if x.length > 1e-3 else Vector((1, 0, 0))
        y = z.cross(x)
        a = math.radians(turn)
        x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
        off = self.node("ShaderNodeVectorMath", operation="SUBTRACT")
        self.link(self.pos, off.inputs[0])
        off.inputs[1].default_value = tuple(centre)

        def along(axis: Vector, size: float):
            n = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
            self.link(off.outputs[0], n.inputs[0])
            n.inputs[1].default_value = tuple(axis / size)
            return n.outputs["Value"]

        u, v = along(x, half[0]), along(y, half[1])
        if bend:
            u = self.math("ADD", u, self.math("MULTIPLY", self.math("MULTIPLY", v, v), bend))
        d = self.math("SQRT", self.math("ADD", self.math("MULTIPLY", u, u), self.math("MULTIPLY", v, v)))
        n = self.node("ShaderNodeVectorMath", operation="DOT_PRODUCT")
        self.link(self.node("ShaderNodeNewGeometry").outputs["Normal"], n.inputs[0])
        n.inputs[1].default_value = tuple(z)
        return self.math("MULTIPLY", self.ramp(d, 1.0 - soft, 1.0, 1.0, 0.0), self.ramp(n.outputs["Value"], 0.0, 0.25))

    def tint(self, mask, colour: tuple, amount: float = 1.0) -> None:
        """Paints `colour` where `mask` (a socket: oval(), edge()) is."""
        self.colour = self.mix(self.colour, tuple(colour), self.math("MULTIPLY", mask, amount))

    def _surface(self) -> None:
        """Starts the surface picture: everywhere the body's own roughness, plain skin."""
        if self.nature is None:
            self.roughness, self.nature = self.value(self.base_rough), self.value(0.5)

    def _towards(self, now, to: float, mask, amount: float):
        """`now` moved to the number `to` where `mask` (a socket or a number) is, by `amount`."""
        share = self.math("MULTIPLY", mask if not isinstance(mask, (int, float)) else self.value(mask), amount)
        return self.math("ADD", now, self.math("MULTIPLY", self.math("SUBTRACT", to, now), share))

    def rough(self, mask, value: float, *, amount: float = 1.0) -> None:
        """How the skin takes the light, per spot: `value` 0.15 wet or polished (a nose, an eye's rim, a gem), 0.35 horn,
        claws and beaks, 0.5 satin scales, 0.6 and over dull. The game draws the highlight itself, where the sun
        and the sky stand: never paint a white glint. `mask` is a socket (edge(), oval()) or a number. These paint over each other like
        colour does. It leaves fuzz and clear water what they are: for a nose or horn on a furry body say plain(mask) first."""
        self._surface()
        self.roughness = self._towards(self.roughness, value, mask, amount)

    def fuzz(self, mask, *, amount: float = 1.0) -> None:
        """Fur, down, moss or velvet: the light lies soft on it, its outline catches a halo and it never shines."""
        self._surface()
        self.nature = self._towards(self.nature, 1.0, mask, amount)
        self.roughness = self._towards(self.roughness, 0.9, mask, amount)

    def plain(self, mask, *, amount: float = 1.0) -> None:
        """Bare skin, horn, a nose, hoof or shell on a body that is fuzz() or clear(): takes both off again. Then rough(mask, ...)."""
        self._surface()
        self.nature = self._towards(self.nature, 0.5, mask, amount)

    def clear(self, mask, *, amount: float = 1.0) -> None:
        """Water, jelly, ice or crystal: light goes into it. Give it a low roughness too (rough(mask, 0.15))."""
        self._surface()
        self.nature = self._towards(self.nature, 0.0, mask, amount)

    def water(self, deep: tuple, light: tuple, size: float = 0.1, amount: float = 0.5) -> None:
        """Water in the skin: slow swirls of a deeper colour and a faint web of light, `size` metres across. The game
        draws the depth, the moving light and the wet shine itself where clear() and a low rough() say so."""
        warp = self.node("ShaderNodeTexNoise", noise_dimensions="3D")
        warp.inputs["Detail"].default_value = 1.0
        self.link(self.scaled_pos(1 / (size * 1.3)), warp.inputs["Vector"])
        bent = self.node("ShaderNodeVectorMath", operation="ADD")
        self.link(self.scaled_pos(1 / size), bent.inputs[0])
        self.link(warp.outputs["Color"], bent.inputs[1])
        self.colour = self.mix(self.colour, deep, self.math("MULTIPLY", self.ramp(warp.outputs["Fac"], 0.48, 0.7), amount * 0.7))
        web = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="DISTANCE_TO_EDGE")
        self.link(bent.outputs[0], web.inputs["Vector"])
        line = self.math("POWER", self.ramp(web.outputs["Distance"], 0.0, 0.42, 1.0, 0.0), 2.0)
        here = self.ramp(warp.outputs["Fac"], 0.55, 0.38)  # the web shows only where the water is light, in broken pieces
        self.colour = self.mix(self.colour, light, self.math("MULTIPLY", self.math("MULTIPLY", line, here), amount * 0.5))


def uv_unwrap(ob: bpy.types.Object) -> None:
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(70), island_margin=UV_MARGIN, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")


def _bake(ob: bpy.types.Object, mat: bpy.types.Material, img: bpy.types.Image, kind: str, samples: int, dense=None, clear: bool = True) -> None:
    """Bakes `mat` into `img` over ob's UVs, from its own skin or from its `dense` copy (with_relief)."""
    target = bpy.data.materials.new("BakeTarget") if dense else mat
    node = target.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    target.node_tree.nodes.active = node
    ob.data.materials.clear()
    ob.data.materials.append(target)
    if dense:
        dense.data.materials.clear()
        dense.data.materials.append(mat)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.render.bake.margin = 12
    scene.render.bake.use_clear = clear
    scene.render.bake.margin_type = "EXTEND"
    for copy in _DENSE.values():
        copy.hide_render = copy is not dense  # one that waits for bake_glow may not shade another bake
    scene.render.bake.use_selected_to_active = dense is not None
    if dense:
        scene.render.bake.cage_extrusion = dense["reach"]
        scene.render.bake.max_ray_distance = dense["reach"] * 2.0
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob or o is dense)
    bpy.context.view_layer.objects.active = ob
    if kind == "EMIT":
        result = bpy.ops.object.bake(type="EMIT")
    else:
        scene.render.bake.normal_space = "TANGENT"
        result = bpy.ops.object.bake(type="NORMAL")
    if result != {"FINISHED"}:
        raise RuntimeError(f"bake {kind} failed: {result}")
    if dense:
        ob.data.materials.clear()
        bpy.data.materials.remove(target)


DENSE_TRIS = 200000  # the dense copy has about this many triangles or more: about 3 mm between points on a small titan
MOST_MISSED = 0.02  # the share of faces the relief's bake may miss (tight corners between toes)
BODY_CURVE = "BodyCurve"  # the game mesh's curvature (Cycles' Pointiness), kept for the dense copy: its own would read every lock as a ridge
_DENSE: dict[str, bpy.types.Object] = {}  # a body's dense copy, from bake_body until its last bake


def _keep_curvature(ob: bpy.types.Object) -> None:
    """Writes the curvature Cycles sees on this mesh into its points (BODY_CURVE)."""
    curve = ob.data.color_attributes.new(BODY_CURVE, "FLOAT_COLOR", "POINT")
    ob.data.color_attributes.active_color = curve
    mat = bpy.data.materials.new("BakeCurve")
    mat.node_tree.nodes.clear()
    point, emission, out = (mat.node_tree.nodes.new(kind) for kind in ("ShaderNodeNewGeometry", "ShaderNodeEmission", "ShaderNodeOutputMaterial"))
    mat.node_tree.links.new(point.outputs["Pointiness"], emission.inputs["Color"])
    mat.node_tree.links.new(emission.outputs[0], out.inputs["Surface"])
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    scene = bpy.context.scene
    scene.render.engine, scene.cycles.device, scene.cycles.samples = "CYCLES", "CPU", 1
    scene.render.bake.use_selected_to_active = False
    for o in bpy.context.view_layer.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    result = bpy.ops.object.bake(type="EMIT", target="VERTEX_COLORS")
    if result != {"FINISHED"}:
        raise RuntimeError(f"bake of the curvature failed: {result}")
    ob.data.materials.clear()
    bpy.data.materials.remove(mat)


def _check_hits(ob: bpy.types.Object, dense: bpy.types.Object) -> None:
    """Stops the build when the bake would miss the dense copy: a missed spot comes out as flat, plain skin, so the pictures do not
    show it. Sends the bake's own ray through the middle of every face; one that starts inside a neighbour (toes, lips, an
    ear on the head) meets the skin from behind, and counts as missed too."""
    tree = BVHTree.FromPolygons([v.co for v in dense.data.vertices], [p.vertices[:] for p in dense.data.polygons])
    reach, missed = dense["reach"], 0
    for p in ob.data.polygons:
        hit, normal, _, _ = tree.ray_cast(p.center + p.normal * reach, -p.normal, reach * 2.0)
        missed += hit is None or normal.dot(p.normal) < 0.0
    share = missed / max(1, len(ob.data.polygons))
    print(f"relief: {missed} of {len(ob.data.polygons)} faces missed")
    if share > MOST_MISSED:
        raise RuntimeError(f"with_relief: the bake misses {share * 100:.1f}% of the faces: make the relief less deep (`where`) where the skin runs close to itself")


def _drop_dense(ob: bpy.types.Object) -> None:
    """Removes the body's dense copy once everything is baked from it."""
    dense = _DENSE.pop(ob.name, None)
    if dense is None:
        return
    copy = dense.data
    bpy.data.objects.remove(dense)
    bpy.data.meshes.remove(copy)
    if BODY_CURVE in ob.data.color_attributes:
        ob.data.color_attributes.remove(ob.data.color_attributes[BODY_CURVE])
    bpy.context.view_layer.update()  # or the next bake still finds the removed copy in the scene


def with_relief(ob: bpy.types.Object, relief) -> bpy.types.Object:
    """A dense, smooth copy of the finished body with `relief` (relief_kit) pressed into it, to bake from; the body
    itself follows the broad part of it, so its outline shows the shapes too."""
    _keep_curvature(ob)
    def arrays(me) -> tuple:
        co, n = np.empty(len(me.vertices) * 3), np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        me.vertices.foreach_get("normal", n)
        return co.reshape(-1, 3), n.reshape(-1, 3)

    dense = ob.copy()
    dense.data = ob.data.copy()
    dense.name = ob.name + "Dense"
    bpy.context.collection.objects.link(dense)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    sub = dense.modifiers.new("Dense", "SUBSURF")
    sub.levels = sub.render_levels = max(1, math.ceil(math.log(DENSE_TRIS / (tris * 1.5), 4))) if tris < DENSE_TRIS else 1
    bake_modifiers(dense)
    co, n = arrays(dense.data)
    low_co, low_n = arrays(ob.data)
    on_ground = float(low_co[:, 2].min()) > -0.01

    def grounded(p) -> np.ndarray:  # flat soles stay flat
        return np.clip(p[:, 2] / 0.012, 0.0, 1.0) if on_ground else np.ones(len(p))
    high = np.asarray(relief(co, n), dtype=float) * grounded(co)
    dense.data.vertices.foreach_set("co", (co + n * high[:, None]).ravel())
    dense.data.update()
    # Hills and hollows each by their own measure: -1 is the floor of the grooves, however high the plates between them stand.
    # A muscle's broad swell stays out of it (rk.together keeps it apart), or it would lift the grooves that cross it.
    fine = np.asarray(relief.fine(co, n), dtype=float) * grounded(co) if hasattr(relief, "fine") else high
    hills, hollows = fine[fine > 1e-6], -fine[fine < -1e-6]
    up, down = (max(float(np.percentile(part, 92)) if len(part) else 0.0, 1e-5) for part in (hills, hollows))
    tone = dense.data.attributes.new(BODY_RELIEF, "FLOAT", "POINT")
    tone.data.foreach_set("value", np.clip(np.where(fine > 0.0, fine / up, fine / down), -1.0, 1.0))
    # The body: each point goes along with the mean of the relief round it.
    kd = KDTree(len(co))
    for i, p in enumerate(co):
        kd.insert(p, i)
    kd.balance()
    edges = np.array([e.vertices[:] for e in ob.data.edges])
    round_ = float(np.median(np.linalg.norm(low_co[edges[:, 0]] - low_co[edges[:, 1]], axis=1))) * 0.6
    broad = np.array([np.mean([high[i] for _, i, _ in kd.find_range(p, round_)] or [0.0]) for p in low_co]) * grounded(low_co)
    ob.data.vertices.foreach_set("co", (low_co + low_n * broad[:, None]).ravel())
    ob.data.update()
    # How far the two skins really lie apart: the rays start just outside that. From further out they would start inside a
    # neighbour where the skin runs close to itself (toes, lips, an ear on the head).
    skin = BVHTree.FromPolygons([v.co for v in ob.data.vertices], [p.vertices[:] for p in ob.data.polygons])
    step = max(1, len(co) // 60000)
    apart = max(skin.find_nearest(Vector(p))[3] for p in (co + n * high[:, None])[::step])
    dense["reach"] = apart * 1.2 + 0.001  # a slanted ray goes a little further than the nearest way
    print(f"relief: {len(co)} points, up to {np.abs(high).max() * 1000:.1f} mm, baked from {dense['reach'] * 1000:.1f} mm out")
    _DENSE[ob.name] = dense
    _check_hits(ob, dense)
    return dense


def _bake_surface(ob: bpy.types.Object, titan_id: str, shade_fn, roughness: float, size: int, dense=None):
    """The surface picture `<id>-surface`, when shade_fn asks for one (Shader.rough, fuzz, clear; None when not):
    red what it is made of (0 clear, 0.5 plain skin, 1 fuzz), green its roughness."""
    mat = bpy.data.materials.new("BakeSurface")
    sh = Shader(mat)
    sh.base_rough = roughness
    shade_fn(sh)
    if sh.nature is None:
        bpy.data.materials.remove(mat)
        return None
    img = bpy.data.images.new(f"{titan_id}-surface", size, size, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    img.generated_color = (0.5, roughness, 0.0, 1.0)  # plain skin wherever no ray lands: black would be clear water
    pack = sh.node("ShaderNodeCombineColor")
    sh.link(sh.nature, pack.inputs[0])
    sh.link(sh.roughness, pack.inputs[1])
    pack.inputs[2].default_value = 0.0
    emission = sh.node("ShaderNodeEmission")
    sh.link(pack.outputs[0], emission.inputs["Color"])
    out = sh.node("ShaderNodeOutputMaterial")
    sh.link(emission.outputs[0], out.inputs["Surface"])
    _bake(ob, mat, img, "EMIT", 4, dense, clear=False)
    ob.data.materials.clear()
    bpy.data.materials.remove(mat)
    return img


def bake_body(ob: bpy.types.Object, titan_id: str, shade_fn, blend_dir: str, size: int,
              roughness: float = 0.55, bump_distance: float = 1.0, ao: float = 0.0,
              top: float = 0.0, keep_paint: bool = False, rich: float = 1.0, relief=None) -> bpy.types.Material:
    """Bakes the body's paint into a colour texture and a normal map and gives the body its final
    material M_Body (texture-painted; the vertex fields are removed after, unless keep_paint: a
    glowing titan keeps them for bake_glow, which removes them). shade_fn(Shader) grows the colour
    and height chains; ao and top paint in soft shade (Shader.soft_light); `rich` (0: none
    of it) is the painter's finish every titan gets: colour that drifts (Shader.drift), deep
    colourful creases and lighter ridges. `relief` (relief_kit: locks of fur, plates, folds, muscles) is real shape:
    it is pressed into a dense copy of the body, and the pictures are baked from that (with_relief), the glow too; paint
    that belongs in its grooves reads sh.relief or sh.groove(). It also moves the body's own points a little: take a
    body_bvh() or surface() after it, not before. Call bake_body after everything else that moves the body's points."""
    dense = with_relief(ob, relief) if relief else None
    uv_unwrap(ob)
    colour_img = bpy.data.images.new(f"{titan_id}-colour", size, size, alpha=False)
    normal_img = bpy.data.images.new(f"{titan_id}-normal", size // 2, size // 2, alpha=False)
    normal_img.colorspace_settings.name = "Non-Color"

    emit_mat = bpy.data.materials.new("BakeColour")
    sh = Shader(emit_mat)
    sh.base_rough = roughness
    if rich:
        sh.drift(0.8 * rich)
    if dense:
        sh.curve = sh.node("ShaderNodeAttribute", attribute_name=BODY_CURVE).outputs["Fac"]
    shade_fn(sh)
    sh.soft_light(ao, top, rich)
    if dense:
        sh.relief_light(rich)
    emission = sh.node("ShaderNodeEmission")
    sh.link(sh.colour, emission.inputs["Color"])
    out = sh.node("ShaderNodeOutputMaterial")
    sh.link(emission.outputs[0], out.inputs["Surface"])
    _bake(ob, emit_mat, colour_img, "EMIT", 4, dense)
    surface_img = _bake_surface(ob, titan_id, shade_fn, roughness, size // 4, dense)

    bump_mat = bpy.data.materials.new("BakeNormal")
    sh = Shader(bump_mat)
    shade_fn(sh)
    bump = sh.node("ShaderNodeBump")
    bump.inputs["Distance"].default_value = bump_distance
    bump.inputs["Strength"].default_value = 1.0
    sh.link(sh.height, bump.inputs["Height"])
    bsdf = sh.node("ShaderNodeBsdfPrincipled")
    sh.link(bump.outputs["Normal"], bsdf.inputs["Normal"])
    out = sh.node("ShaderNodeOutputMaterial")
    sh.link(bsdf.outputs[0], out.inputs["Surface"])
    _bake(ob, bump_mat, normal_img, "NORMAL", 8, dense)
    if not keep_paint:
        _drop_dense(ob)

    os.makedirs(blend_dir, exist_ok=True)
    for img in (colour_img, normal_img, surface_img):
        if img is None:
            continue
        img.filepath_raw = os.path.join(os.path.abspath(blend_dir), img.name + ".png")
        img.file_format = "PNG"
        img.save()
    if dense or surface_img:  # numbers, not colours: a JPEG bends them (export)
        for img in (normal_img, surface_img):
            if img is not None:
                img[LOSSLESS] = True

    body = bpy.data.materials.new("M_Body")
    body.use_backface_culling = True
    tree = body.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = colour_img
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    ntex = tree.nodes.new("ShaderNodeTexImage")
    ntex.image = normal_img
    nmap = tree.nodes.new("ShaderNodeNormalMap")
    tree.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
    tree.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if surface_img is not None:
        # glTF's own place for roughness (green), so any viewer reads it; red is ours (LookToon).
        stex = tree.nodes.new("ShaderNodeTexImage")
        stex.image = surface_img
        channels = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(stex.outputs["Color"], channels.inputs[0])
        tree.links.new(channels.outputs["Green"], bsdf.inputs["Roughness"])
        # Blue (0: no metal) must be linked too: with green alone the exporter composes a new picture and red is gone.
        tree.links.new(channels.outputs["Blue"], bsdf.inputs["Metallic"])
    ob.data.materials.clear()
    ob.data.materials.append(body)
    if not keep_paint:
        _drop_paint(ob)
    for m in (emit_mat, bump_mat):
        bpy.data.materials.remove(m)
    return body


# ---- 3. placing parts on the skin -------------------------------------------------------------
def body_bvh(body: bpy.types.Object) -> BVHTree:
    return BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())


def surface(bvh: BVHTree, inside, out) -> tuple:
    """Where a ray from a point inside the body leaves it: (point, normal). Raises when it misses."""
    loc, nrm, _, _ = bvh.ray_cast(Vector(inside), Vector(out).normalized())
    if loc is None:
        raise RuntimeError(f"no body surface from {tuple(inside)} towards {tuple(out)}")
    return loc, nrm


# ---- 4. skeleton and skin ---------------------------------------------------------------------
def build_rig(name: str, specs: list) -> bpy.types.Object:
    """specs: (name, head, tail, parent). The first bone is the root (not deforming)."""
    arm = bpy.data.armatures.new(name + "Rig")
    rig = bpy.data.objects.new(name + "Rig", arm)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    for bone, head, tail, parent in specs:
        eb = arm.edit_bones.new(bone)
        eb.head, eb.tail = head, tail
        eb.roll = 0.0
        if parent:
            eb.parent = arm.edit_bones[parent]
            eb.use_connect = False
        eb.use_deform = parent is not None
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def skin_body(body: bpy.types.Object, rig: bpy.types.Object) -> None:
    """Heat weights for the soft body."""
    for ob in bpy.context.view_layer.objects:
        ob.select_set(False)
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    result = bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    if result != {"FINISHED"} or not body.vertex_groups:
        raise RuntimeError(f"heat weights failed: {result}")


def merge_groups(body: bpy.types.Object, into: dict) -> None:
    """Moves the body's heat weights from some bones to others ({"eye.L": "body"}): bones that only
    carry hard parts (eyes, a mouth) must not pull the skin when they move or scale."""
    groups = body.vertex_groups
    for src, dst in into.items():
        if src not in groups:
            continue
        g_src, g_dst = groups[src], groups[dst]
        for v in body.data.vertices:
            w = next((g.weight for g in v.groups if g.group == g_src.index), 0.0)
            if w > 0:
                g_dst.add([v.index], w, "ADD")
        groups.remove(g_src)


def weights_of(body: bpy.types.Object, kd: KDTree, at: Vector) -> dict:
    """The body's bone weights at the vertex nearest to a point."""
    _, idx, _ = kd.find(at)
    names = {g.index: g.name for g in body.vertex_groups}
    return {names[g.group]: g.weight for g in body.data.vertices[idx].groups if g.weight > 0.01}


def ride(ob: bpy.types.Object, weights: dict) -> None:
    """Makes a hard part follow the skeleton rigidly with the given bone weights."""
    if not weights:  # unweighted vertices collapse to the origin in Godot: fail the build instead
        raise RuntimeError(f"{ob.name}: no bone weights to ride on")
    idx = list(range(len(ob.data.vertices)))
    for bone, w in weights.items():
        ob.vertex_groups.new(name=bone).add(idx, w, "REPLACE")


def attach_parts(body: bpy.types.Object, groups: dict) -> None:
    """groups: {bone name, "body" or "skin": [parts]}. "body" parts copy the weights of the body vertex
    nearest to them (spikes, scales on the skin), riding rigidly; "skin" parts copy them vertex by
    vertex, so they bend with the skin under them (a mouth laid on a jaw that bends with the chest)."""
    kd = KDTree(len(body.data.vertices))
    for v in body.data.vertices:
        kd.insert(v.co, v.index)
    kd.balance()
    for bone, parts in groups.items():
        for ob in parts:
            if bone == "body":
                nearest = min((v.co for v in ob.data.vertices), key=lambda c: kd.find(c)[2])
                ride(ob, weights_of(body, kd, nearest))
            elif bone == "skin":
                for v in ob.data.vertices:  # local co, as the "body" branch (parts and body sit unmoved)
                    weights = weights_of(body, kd, v.co)
                    if not weights:  # unweighted vertices collapse to the origin in Godot
                        raise RuntimeError(f"{ob.name}: vertex {v.index} has no bone weights to ride on")
                    for name, w in weights.items():
                        group = ob.vertex_groups.get(name) or ob.vertex_groups.new(name=name)
                        group.add([v.index], w, "REPLACE")
            else:
                ride(ob, {bone: 1.0})


def join_all(body: bpy.types.Object, parts: list) -> None:
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob is body or ob in parts)
    bpy.context.view_layer.objects.active = body
    with bpy.context.temp_override(active_object=body, object=body,
                                   selected_editable_objects=[body] + parts, selected_objects=[body] + parts):
        result = bpy.ops.object.join()
    if result != {"FINISHED"}:
        raise RuntimeError(f"join failed: {result}")


def clean_weights(ob: bpy.types.Object) -> None:
    """At most 4 bones per vertex, normalised, nothing under 1%."""
    groups = ob.vertex_groups
    for v in ob.data.vertices:
        ws = sorted(((g.weight, g.group) for g in v.groups), reverse=True)
        keep = [(w, g) for w, g in ws[:4] if w >= 0.01] or ws[:1]
        total = sum(w for w, _ in keep)
        for w, g in ws:
            groups[g].remove([v.index])
        for w, g in keep:
            groups[g].add([v.index], w / total, "REPLACE")


# ---- 5. animation -----------------------------------------------------------------------------
def pose(rig: bpy.types.Object, rot: dict, loc: dict, scale: dict | None = None) -> None:
    """Poses the rig: rot = {bone: (x, y, z) degrees about the armature's axes}, loc = {bone:
    metres in armature axes}, scale = {bone: uniform factor}."""
    for pb in rig.pose.bones:
        rest = pb.bone.matrix_local.to_quaternion()
        e = rot.get(pb.name, (0, 0, 0))
        q = Euler(tuple(math.radians(a) for a in e), "XYZ").to_quaternion()
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = rest.inverted() @ q @ rest
        pb.location = rest.inverted() @ Vector(loc.get(pb.name, (0, 0, 0)))
        s = (scale or {}).get(pb.name, 1.0)
        pb.scale = (s, s, s)


def key_all(rig: bpy.types.Object, frame: int) -> None:
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=frame, group=pb.name)
        pb.keyframe_insert("location", frame=frame, group=pb.name)
        pb.keyframe_insert("scale", frame=frame, group=pb.name)


def new_clip(rig: bpy.types.Object, name: str) -> bpy.types.Action:
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data_create()
    rig.animation_data.action = act
    return act


def build_clips(rig: bpy.types.Object, idle_fn, attack_keys: list, idle_frames: int = 60,
                extra: dict | None = None, idle_step: int = 3) -> None:
    """idle_fn(t in 0..1) -> (rot, loc[, scale]) sampled every idle_step frames over a loop;
    attack_keys and each of `extra` ({name: keys}, more moves such as walk and hit):
    [(frame, rot, loc[, scale]), ...] key poses."""
    scene = bpy.context.scene
    scene.render.fps = 30
    for name, keys in [("attack", attack_keys)] + sorted((extra or {}).items()):
        new_clip(rig, name)
        for key in keys:
            scene.frame_set(key[0])
            pose(rig, *key[1:])
            key_all(rig, key[0])
    idle = new_clip(rig, "idle")
    for frame in range(0, idle_frames + 1, idle_step):
        scene.frame_set(frame)
        pose(rig, *idle_fn(frame / idle_frames))
        key_all(rig, frame)
    rig.animation_data.action = idle
    scene.frame_set(0)


# ---- 5b. moves with weight (docs/art-style.md, Movement) ----------------------------------------
# Key poses are (frame, rot, loc[, scale]) as in build_clips. Instead of keying only the poses (the
# importer then blends them straight, stopping at each key), a move is a smooth curve through every
# key, sampled on every frame: anticipation, strike, overshoot and settle flow into each other.
def _channel(keys: list, kind: int, bone: str, axis: int) -> list:
    out = []
    for key in keys:
        d = key[1 + kind] if len(key) > 1 + kind else {}
        if kind == 2:
            out.append(float(d.get(bone, 1.0)))
        else:
            out.append(float(d.get(bone, (0.0, 0.0, 0.0))[axis]))
    return out


def spline(keys: list, frame: float, bone: str, kind: int = 0, axis: int = 0) -> float:
    """One channel (kind 0 rotation, 1 location, 2 uniform scale) through the key poses: a smooth
    Hermite curve through every key with no stop at the middle keys (finite-difference tangents),
    resting at the first and last key."""
    times = [key[0] for key in keys]
    values = _channel(keys, kind, bone, axis)
    if frame <= times[0]:
        return values[0]
    if frame >= times[-1]:
        return values[-1]
    i = max(j for j in range(len(times) - 1) if times[j] <= frame)

    def tangent(j: int) -> float:
        if j == 0 or j == len(times) - 1:
            return 0.0
        return (values[j + 1] - values[j - 1]) / (times[j + 1] - times[j - 1])

    h = times[i + 1] - times[i]
    u = (frame - times[i]) / h
    return ((2 * u ** 3 - 3 * u ** 2 + 1) * values[i] + (u ** 3 - 2 * u ** 2 + u) * h * tangent(i)
            + (-2 * u ** 3 + 3 * u ** 2) * values[i + 1] + (u ** 3 - u ** 2) * h * tangent(i + 1))


def keyed(keys: list, frame: float) -> tuple:
    """The pose at `frame` with every keyed bone on its spline: (rot, loc, scale)."""
    def named(kind: int) -> set:
        return {b for key in keys if len(key) > 1 + kind for b in key[1 + kind]}
    rot = {b: tuple(spline(keys, frame, b, 0, a) for a in range(3)) for b in named(0)}
    loc = {b: tuple(spline(keys, frame, b, 1, a) for a in range(3)) for b in named(1)}
    scale = {b: spline(keys, frame, b, 2) for b in named(2)}
    return rot, loc, scale


def sampled(pose_fn, frames: int, loop: bool = False) -> list:
    """Key poses on every frame from pose_fn(t in 0..1) -> (rot, loc[, scale]); a loop's last frame
    is its first again, so the seam never pops."""
    return [(f, *pose_fn((f % frames) / frames if loop else f / frames)) for f in range(frames + 1)]


def settled(keys: list, frame: float, frames: int = 6) -> float:
    """1 through a move, easing to 0 over its last `frames` frames: a late (follow-through) bone
    still swinging at the end is brought to rest, so the clip ends on its last key pose."""
    return 1.0 - smoothstep(keys[-1][0] - frames, keys[-1][0], frame)


def follow(rot: dict, keys: list, frame: float, source: str, chain: dict) -> dict:
    """Follow-through on a chain of loose bones (a tail, a neck of flame): each bone takes the
    source bone's keyed lean (x) and turn (z), `delay` frames late, times its own shares, on top
    of its own keyed rotation, settling to rest by the move's last frame (settled).
    chain = {bone: (delay, share_x, share_z)}."""
    fade = settled(keys, frame)
    for bone, (delay, sx_, sz) in chain.items():
        late = frame - delay
        x = spline(keys, late, source, 0, 0) * fade
        z = spline(keys, late, source, 0, 2) * fade
        own = rot.get(bone, (0.0, 0.0, 0.0))
        rot[bone] = (own[0] + x * sx_, own[1], own[2] + z * sz)
    return rot


REACH_TOLERANCE = 0.01  # metres a held foot's target may sit out of reach before a build fails
SEAM_TOLERANCE = 0.002  # radians a looping clip's leg bones may differ between its first and last frame


def plant_feet(rig: bpy.types.Object, clips: list, legs: list, ground: float, floor: float, release: int = 4,
               loops: tuple = ("idle", "walk")) -> dict:
    """Feet stay planted (docs/art-style.md, Movement): in each named clip, a foot whose tip comes
    within `ground` metres of the floor is held where it first touched, flat as it touched, and its
    leg is bent to reach it (a two-bone reach in the plane the leg already bends in, the knee on the
    side it already points to). When the move lifts the foot again, it eases from the held spot and
    turn back to the move's own over `release` frames, and the last `release` frames of a clip ease
    back too (a clip ends on its own last pose, the idle's rest); a looping clip (loops) eases back
    to its first frame's held pose instead, so the loop still meets itself. legs: [(upper, lower, foot) bone
    names]; the foot bone hangs from the lower bone's tail. A foot that comes down fast is held with
    its tip at `floor` (its height at rest), never below. Returns {clip: the furthest a held foot's
    target sat out of the leg's reach while standing, metres}. Raises when a target is further out of reach than
    REACH_TOLERANCE (the leg would stretch and the foot slide) or a loop's legs do not meet at its
    seam (more than SEAM_TOLERANCE), so a bad key pose fails the build instead of shipping."""
    scene = bpy.context.scene
    bones = rig.pose.bones
    short = {}
    active = rig.animation_data.action
    for name in clips:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        f0, f1 = (int(x) for x in act.frame_range)
        fk = {}
        for f in range(f0, f1 + 1):
            scene.frame_set(f)
            fk[f] = {leg: (bones[leg[1]].tail.copy(), bones[leg[2]].matrix.to_quaternion(), bones[leg[2]].tail.z)
                     for leg in legs}
        targets, standing = {}, {}
        for leg in legs:
            held, lifted, keep = None, None, {}
            for f in range(f0, f1 + 1):
                wrist, turn, tip_z = fk[f][leg]
                if tip_z < (ground + 0.025 if held is not None and lifted is None else ground):  # lifts a little higher than it lands
                    if held is None or lifted is not None:  # a new touch, also one before the last lift eased out
                        held = (wrist + Vector((0.0, 0.0, max(0.0, floor - tip_z))), turn)
                    lifted = None
                    keep[f] = held
                    standing.setdefault(leg, set()).add(f)
                elif held is not None and lifted is None and f + 1 <= f1 and fk[f + 1][leg][2] < ground:
                    keep[f] = held  # up for a single frame: too short to lift and land again, so it stays
                    standing.setdefault(leg, set()).add(f)
                elif held is not None:
                    lifted = f if lifted is None else lifted
                    # ease out over `release` frames, or by the frame before the foot comes down
                    # again if that is sooner, so a new hold never starts with a jump
                    down = next((g for g in range(lifted + 1, f1 + 1) if fk[g][leg][2] < ground), None)
                    span = release if down is None else max(1, min(release, down - lifted))
                    t = smoothstep(0.0, 1.0, (f - lifted + 1) / span)
                    keep[f] = (held[0].lerp(wrist, t), held[1].slerp(turn, t))
                    if t >= 1.0:
                        held = None
            for f in range(f1 - release + 1, f1 + 1):
                if f in keep:
                    t = smoothstep(0.0, 1.0, (f - f1 + release) / release)
                    end = keep[f0] if name in loops and f0 in keep else (fk[f][leg][0], fk[f][leg][1])
                    keep[f] = (keep[f][0].lerp(end[0], t), keep[f][1].slerp(end[1], t))
            targets[leg] = keep
        worst, where = 0.0, ""
        for f in range(f0, f1 + 1):
            scene.frame_set(f)
            for leg in legs:
                if f not in targets[leg]:
                    continue
                miss = _reach(bones[leg[0]], bones[leg[1]], bones[leg[2]], *targets[leg][f])
                if f in standing.get(leg, ()) and f <= f1 - release:  # a lifting foot may trail its leg
                    if miss > worst:
                        worst, where = miss, f" ({leg[2]}, frame {f})"
                for b in leg:
                    pb = bones[b]
                    pb.keyframe_insert("rotation_quaternion", frame=f, group=b)
                    pb.keyframe_insert("location", frame=f, group=b)
        short[name] = round(worst, 4)
        if worst > REACH_TOLERANCE:
            raise RuntimeError(f"plant_feet: in '{name}' a held foot sits {worst:.3f} m out of its leg's reach{where}")
        if name in loops:
            seam = _seam(rig, act, [b for leg in legs for b in leg], f0, f1)
            if seam > SEAM_TOLERANCE:
                raise RuntimeError(f"plant_feet: loop '{name}' legs differ by {seam:.4f} rad at the seam")
    rig.animation_data.action = active
    scene.frame_set(0)
    return short


def lift_feet(rig: bpy.types.Object, clips: list, legs: list, floor: float, flat_above: float = 0.03,
              loops: tuple = ("idle", "walk")) -> dict:
    """No foot below the ground: in each named clip, a foot whose sole (heel or toe: the ground under
    them at rest, its tip `floor` above it) would sink on any frame is raised onto the ground, its leg
    bent to reach (_reach), and a foot whose sole comes within `flat_above` metres of the ground is
    turned towards lying flat (its rest turn), fully when on it.
    Runs after plant_feet (a held foot already sits at floor). For a move that lowers the body on
    the spot (a walk's bob, a landing), whose feet would otherwise sink into the ground. Returns
    {clip: the most a foot was raised, metres}. Raises, as plant_feet does, when a raised foot is out
    of its leg's reach or a loop's legs no longer meet at its seam."""
    scene = bpy.context.scene
    bones = rig.pose.bones
    active = rig.animation_data.action
    raised = {}
    for name in clips:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        f0, f1 = (int(x) for x in act.frame_range)
        most = 0.0
        for f in range(f0, f1 + 1):
            scene.frame_set(f)
            for leg in legs:
                foot = bones[leg[2]]
                wrist = bones[leg[1]].tail.copy()
                turn = foot.matrix.to_quaternion()
                rest = foot.bone.matrix_local.to_quaternion()
                # the sole: the ground under the foot's heel and toe at rest, `floor` below the tip
                head, tail = foot.bone.head_local, foot.bone.tail_local
                ground = tail.z - floor
                sole = [Vector((head.x, head.y, ground)) - head, Vector((tail.x, tail.y, ground)) - head]

                def lowest(q):
                    return min(wrist.z + ((q @ rest.inverted()) @ p).z for p in sole)
                # near the ground a foot also lies flat (its rest turn), or a tilted toe or heel digs in
                flat = 1.0 - smoothstep(0.0, flat_above, lowest(turn) - ground)
                level = turn.slerp(rest, flat)
                drop = ground - lowest(level)  # raise the ankle until the sole is on the ground
                if drop <= 0.0005 and turn.rotation_difference(level).angle < math.radians(0.5):
                    continue
                most = max(most, drop)
                missed = _reach(bones[leg[0]], bones[leg[1]], foot, wrist + Vector((0.0, 0.0, max(0.0, drop))), level)
                if missed > REACH_TOLERANCE:
                    raise RuntimeError(f"lift_feet: in '{name}' frame {f} {leg[2]} sits {missed:.3f} m out of its leg's reach")
                for b in leg:
                    bones[b].keyframe_insert("rotation_quaternion", frame=f, group=b)
                    bones[b].keyframe_insert("location", frame=f, group=b)
        raised[name] = round(most, 4)
        if name in loops:
            seam = _seam(rig, act, [b for leg in legs for b in leg], f0, f1)
            if seam > SEAM_TOLERANCE:
                raise RuntimeError(f"lift_feet: loop '{name}' legs differ by {seam:.4f} rad at the seam")
            rig.animation_data.action = act
    rig.animation_data.action = active
    scene.frame_set(0)
    return raised


def _seam(rig: bpy.types.Object, act, bone_names: list, f0: int, f1: int) -> float:
    """The biggest turn between a clip's first and last frame over the named bones, radians."""
    scene = bpy.context.scene
    rig.animation_data.action = act
    poses = []
    for f in (f0, f1):
        scene.frame_set(f)
        poses.append({b: rig.pose.bones[b].rotation_quaternion.copy() for b in bone_names})
    return max(poses[0][b].rotation_difference(poses[1][b]).angle for b in bone_names)


def _reach(upper, lower, foot, target: Vector, turn) -> float:
    """Bends upper and lower so the lower bone's tail lands on target (armature space) and turns the
    foot to `turn` (a quaternion in armature space). Returns how far the target sat out of reach (0
    when reached)."""
    hip, knee0, wrist0 = upper.head.copy(), upper.tail.copy(), lower.tail.copy()
    l1, l2 = (knee0 - hip).length, (wrist0 - lower.head).length
    to = target - hip
    d = to.length
    reach = (l1 + l2) * 0.999
    missed = max(0.0, d - reach)
    d = min(max(d, abs(l1 - l2) + 1e-4), reach)
    along = to.normalized()
    side = (knee0 - hip) - along * (knee0 - hip).dot(along)
    if side.length < 1e-5:
        side = (wrist0 - hip).cross(Vector((1.0, 0.0, 0.0))).cross(along)
    side.normalize()
    a = (l1 * l1 + d * d - l2 * l2) / (2 * d)
    knee = hip + along * a + side * math.sqrt(max(0.0, l1 * l1 - a * a))
    _turn(upper, knee0 - hip, knee - hip)
    bpy.context.view_layer.update()
    _turn(lower, lower.tail - lower.head, hip + along * d - lower.head)
    bpy.context.view_layer.update()
    _, _, sca = foot.matrix.decompose()
    foot.matrix = Matrix.LocRotScale(lower.tail, turn, sca)
    bpy.context.view_layer.update()
    return missed


def _turn(pb, now: Vector, want: Vector) -> None:
    """Turns a pose bone (about its head) so its direction `now` points along `want`."""
    loc, rot, sca = pb.matrix.decompose()
    pb.matrix = Matrix.LocRotScale(loc, now.rotation_difference(want) @ rot, sca)


# ---- 6. export --------------------------------------------------------------------------------
LOSSLESS = "lossless"  # marks a picture that goes into the GLB as PNG


def _pictures(body: bpy.types.Object) -> list:
    return list({n.image: None for m in body.data.materials if m for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image})


def export(body: bpy.types.Object, rig: bpy.types.Object, out: str) -> None:
    """Writes the GLB. Its pictures go in as JPEG (quality 88); but where bake_body baked a relief or a surface
    picture, that one and the normal map go in as PNG: on a coat of fur a JPEG turns the relief's normals by 2.8 degrees on average and 7.4 at
    the 95th percentile, where the relief itself tilts them by 11."""
    exact = any(LOSSLESS in img for img in _pictures(body))
    was = []
    folder = tempfile.mkdtemp(prefix="titan-pictures-") if exact else ""
    if exact:  # the exporter then takes every picture in the format of its file
        for img in _pictures(body):
            if LOSSLESS not in img:
                was.append((img, img.filepath_raw, img.file_format))
                img.filepath_raw = os.path.join(folder, img.name + ".jpg")
                img.file_format = "JPEG"
                img.save(quality=88)
    for ob in bpy.context.view_layer.objects:
        ob.select_set(ob in (body, rig))
    bpy.context.view_layer.objects.active = rig
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
        export_texcoords=True, export_normals=True, export_tangents=True, export_materials="EXPORT",
        export_image_format="AUTO" if exact else "JPEG", export_jpeg_quality=88, export_vertex_color="MATERIAL",
        export_skins=True, export_animations=True, export_animation_mode="ACTIONS",
        export_force_sampling=True, export_frame_step=1, export_reset_pose_bones=True, export_extras=False,
        export_cameras=False, export_lights=False)
    for img, path, kind in was:
        img.filepath_raw, img.file_format = path, kind
    if exact:
        shutil.rmtree(folder)
    strip_jpeg_profiles(out)


def _strip_icc(jpeg: bytes) -> bytes:
    """The JPEG without its APP2 blocks (an ICC colour profile). Godot 4.7's JPEG reader stops with a
    parse error on the profile this Blender writes into a colour texture, and the body then shows
    white; the pixels are already sRGB, so the profile adds nothing."""
    if jpeg[:2] != b"\xff\xd8":
        return jpeg
    out, i = bytearray(jpeg[:2]), 2
    while i + 4 <= len(jpeg) and jpeg[i] == 0xFF:
        marker = jpeg[i + 1]
        if marker == 0xDA:  # start of scan: the rest is the picture
            break
        length = int.from_bytes(jpeg[i + 2:i + 4], "big")
        if marker != 0xE2:
            out += jpeg[i:i + 2 + length]
        i += 2 + length
    return bytes(out + jpeg[i:])


def strip_jpeg_profiles(path: str) -> None:
    """Rewrites a GLB with every embedded JPEG's colour profile removed (_strip_icc), laying the
    binary chunk out again (each view on a 4-byte boundary)."""
    import struct
    with open(path, "rb") as f:
        data = f.read()
    json_len = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + json_len])
    bin_start = 20 + json_len + 8
    bin_len, bin_type = struct.unpack_from("<II", data, 20 + json_len)
    # The layout this rewrite assumes (the glTF exporter's): one JSON chunk, one BIN chunk holding
    # the one buffer, every image inside it. Anything else is left as it is, loudly.
    if (data[:4] != b"glTF" or bin_type != 0x004E4942 or bin_start + bin_len != len(data)
            or len(doc.get("buffers", [])) != 1 or "uri" in doc["buffers"][0]
            or any("uri" in img or "bufferView" not in img for img in doc.get("images", []))):
        raise RuntimeError(f"strip_jpeg_profiles: {path} is not a one-buffer GLB with embedded images; left unchanged")
    blob = data[bin_start:bin_start + bin_len]
    jpeg_views = {img["bufferView"] for img in doc.get("images", []) if img.get("mimeType") == "image/jpeg"}
    new_bin = bytearray()
    for n, view in enumerate(doc.get("bufferViews", [])):
        start = view.get("byteOffset", 0)
        chunk = blob[start:start + view["byteLength"]]
        if n in jpeg_views:
            chunk = _strip_icc(chunk)
        new_bin += b"\0" * (-len(new_bin) % 4)
        view["byteOffset"] = len(new_bin)
        view["byteLength"] = len(chunk)
        new_bin += chunk
    new_bin += b"\0" * (-len(new_bin) % 4)
    doc["buffers"][0]["byteLength"] = len(new_bin)
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    total = 12 + 8 + len(text) + 8 + len(new_bin)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(text), 0x4E4F534A) + text)
        f.write(struct.pack("<II", len(new_bin), 0x004E4942) + new_bin)


def unwrap_parts(parts: list) -> None:
    """Gives the hard parts real UVs before they join the body (with none, their faces would have
    zero-area UVs). Their materials are flat or painted by vertex, so their islands may overlap the body's. Done
    on the parts alone so the body's baked UVs are never touched."""
    parts = [o for o in parts if not o.data.uv_layers]  # one made with UVs of its own keeps them (part(uvs=...))
    if not parts:
        return
    for o in bpy.context.view_layer.objects:
        o.select_set(o in parts)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")


CONTACT_REACH = 0.045  # metres over the skin a hard part's contact shade fades out in
CONTACT_DARK = 0.62  # how dark a hard part is where it meets the skin


def contact_shade(body: bpy.types.Object, parts: list) -> None:
    """Paints every hard part that has no paint of its own (part(colours=...)): darker where it meets
    the skin, its full colour away from it, so a claw, a horn or a plate sits in the body and
    not on it. A thin part laid on the skin (a mouth, a brow line) keeps its flat colour."""
    bvh = body_bvh(body)
    if PART_PAINT not in body.data.color_attributes:  # joined, the skin carries the field too: white leaves its picture as it is
        white = body.data.color_attributes.new(PART_PAINT, "FLOAT_COLOR", "POINT")
        white.data.foreach_set("color", [1.0] * (4 * len(body.data.vertices)))
    for ob in parts:
        if PART_PAINT in ob.data.color_attributes:
            continue
        far = []
        for v in ob.data.vertices:
            hit, nrm, _, d = bvh.find_nearest(v.co)
            far.append(d if (v.co - hit).dot(nrm) > 0 else 0.0)
        most = max(far, default=0.0)
        reach = min(CONTACT_REACH, most * 0.6)
        attr = ob.data.color_attributes.new(PART_PAINT, "FLOAT_COLOR", "POINT")
        for i, d in enumerate(far):
            tone = 1.0
            if most > 0.02:
                tone = CONTACT_DARK + (1.0 - CONTACT_DARK) * smoothstep(0.0, reach, d)
            attr.data[i].color = (tone, tone, tone, 1.0)


def paint_materials(body: bpy.types.Object) -> None:
    """Makes the hard parts' materials show their vertex paint: each one's colour times PART_PAINT, which
    the glTF exporter writes as COLOR_0 (titan_import.gd switches it on). The body gets one too, all white."""
    for mat in body.data.materials:
        if mat is None or mat.name == "M_Body":
            continue
        tree = mat.node_tree
        bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
        base = bsdf.inputs["Base Color"]
        if base.is_linked:
            continue
        attr = tree.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = PART_PAINT
        mix = tree.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        tree.links.new(attr.outputs["Color"], mix.inputs[6])
        mix.inputs[7].default_value = base.default_value[:]
        tree.links.new(mix.outputs[2], base)


def part_map(titan_id: str, body: bpy.types.Object) -> dict:
    """The part map of the joined body (layout at the top of this file), from its PART_ATTR."""
    me = body.data
    labels = [d.value for d in me.attributes[PART_ATTR].data]
    by_id = {e["id"]: e for e in _PARTS.values()}
    mats: dict = {}
    for poly in me.polygons:
        pid = _majority([labels[v] for v in poly.vertices])
        mats.setdefault(pid, set()).add(me.materials[poly.material_index].name)
    counts: dict = {}
    for pid in labels:
        counts[pid] = counts.get(pid, 0) + 1
    parts = [{**by_id[i], "materials": sorted(mats.get(i, ())), "vertices": counts.get(i, 0)}
             for i in sorted(by_id) if counts.get(i)]
    verts = [[round(v.co.x * 1000), round(v.co.z * 1000), round(-v.co.y * 1000), labels[v.index]] for v in me.vertices]
    body_slot = next(i for i, m in enumerate(me.materials) if m.name == "M_Body")
    uv = me.uv_layers.active.data
    me.calc_loop_triangles()
    tris = []
    for tri in me.loop_triangles:
        if tri.material_index != body_slot:
            continue
        pid = _majority([labels[v] for v in tri.vertices])
        row = []
        for li in tri.loops:
            u, v = uv[li].uv
            row += [round(u * 10000), round((1.0 - v) * 10000)]
        tris.append(row + [pid])
    return {"version": 1, "titan": titan_id,
            "space": "glTF model space: metres (vertices in mm), +Y up, the titan faces +Z, its own left is +X",
            "parts": parts, "vertices": verts,
            "texture": {"image": f"{titan_id}-colour", "triangles": tris}}


def _majority(ids: list) -> int:
    """The part most corners of a face belong to (the first corner's on a tie)."""
    return max(set(ids), key=lambda x: (ids.count(x), -ids.index(x)))


def check_part_labels(parts: list) -> None:
    """Every hard part must carry a part-map label (k.part(..., label=...))."""
    missing = [ob.name for ob in parts if PART_ATTR not in ob.data.attributes]
    if missing:
        raise RuntimeError(f"hard parts without a part-map label: {missing[:8]}")


def check_knob_parts(pmap: dict) -> None:
    """Every knob's part is a part name or group in the part map."""
    names = {p["name"] for p in pmap["parts"]} | {p["group"] for p in pmap["parts"]}
    bad = [kn for kn in _KNOBS.get("knobs", []) if kn["part"] not in names]
    if not bad:
        return
    changed = {kn["name"]: _KNOBS["values"][kn["name"]] for kn in _KNOBS["knobs"]
               if _KNOBS["values"][kn["name"]] != kn["default"]}
    if changed:  # a shape the knobs allow one by one hides a part when they are put together
        print(f"KNOB ERROR: with {json.dumps(changed)} the {', '.join(kn['part'] for kn in bad)} disappears into the body "
              f"(nothing of it is left to pick); move {', '.join(changed)} back towards the default", file=sys.stderr, flush=True)
        sys.exit(2)
    raise RuntimeError(f"knobs {[kn['name'] for kn in bad]} name a part that is not in the part map ({sorted(names)})")


def finish(titan_id: str, a: argparse.Namespace, body: bpy.types.Object, rig: bpy.types.Object, parts: list) -> None:
    """Joins, cleans weights, makes the part map, saves the .blend, exports and
    prints the numbers (and writes the part map with --parts-out)."""
    check_part_labels(parts)
    _drop_dense(body)
    unwrap_parts(parts)
    contact_shade(body, parts)
    join_all(body, parts)
    paint_materials(body)
    clean_weights(body)
    pmap = part_map(titan_id, body)
    check_knob_parts(pmap)
    body.data.attributes.remove(body.data.attributes[PART_ATTR])  # not part of the GLB and .blend
    os.makedirs(a.blend_dir, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.abspath(a.blend_dir), f"{titan_id}.blend"))
    export(body, rig, a.out)
    if a.parts_out:
        write_json(a.parts_out, pmap, compact=True)
    tris = sum(len(p.vertices) - 2 for p in body.data.polygons)
    print(f"triangles: {tris}")
    print("@@JSON@@" + json.dumps({
        "out": a.out, "bytes": os.path.getsize(a.out), "tris": tris, "materials": len(body.data.materials),
        "bones": len(rig.data.bones), "dimensions": [round(d, 3) for d in body.dimensions],
        "actions": sorted(x.name for x in bpy.data.actions), "parts": len(pmap["parts"]),
        "knobs": _KNOBS.get("values", {})}))


# ==== 7. ready-made parts and body plans (docs/titan-bar.md) ========
# A titan's build script picks a body plan (four legs, two legs,
# floating), its parts (flame locks, wings, fins, rock plates, leaves) and its paint steps here, and
# keeps only what makes it that titan. Front faces -Y, +X is the titan's own left.

def mirror(p, s: int) -> Vector:
    """A +X-side point on side s (+1 left, -1 right)."""
    return Vector((p[0] * s, p[1], p[2]))



def _drop_paint(ob: bpy.types.Object) -> None:
    """Removes the vertex paint fields once everything is baked from them."""
    for name in (BODY_COLOURS, BODY_MASKS):
        if name in ob.data.color_attributes:
            ob.data.color_attributes.remove(ob.data.color_attributes[name])

# ---- 7a. glow: a third baked picture for lava, embers and glowing cracks -------------------------
def _add_glow(self, mask, colour) -> None:
    """Adds glow where `mask` (a socket 0..1) is, in `colour`: bake_glow bakes it into a glow picture
    (<id>-glow) and the body shines with it (the toon shader carries emission over). Only a build
    that calls this and bake_glow gets the picture."""
    c = self.mix((0.0, 0.0, 0.0), colour, mask)
    self.glow = c if getattr(self, "glow", None) is None else self.mix(self.glow, c, 1.0, "LIGHTEN")


def _cracks(self, weight, size: float, width: float, colour: tuple, glow: tuple | None = None,
            depth: float = 0.0, stretch: tuple = (1.0, 1.0, 1.0), hot: tuple | None = None) -> None:
    """Lava cracks between rock plates (voronoi cell edges `size` metres apart, `width` a share of a
    cell): the cracks are painted `colour`, a `hot` core down their middle if given, sunk by `depth`
    in the normal map, and glow in `glow`. weight: a socket (0..1) or 1.0."""
    p = self.scaled_pos(tuple(s / size for s in stretch))
    edge = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="DISTANCE_TO_EDGE")
    edge.inputs["Randomness"].default_value = 0.9
    self.link(p, edge.inputs["Vector"])
    w = weight if not isinstance(weight, (int, float)) else self.value(weight)
    line = self.math("MULTIPLY", self.ramp(edge.outputs["Distance"], width * 0.45, width, 1.0, 0.0), w)
    self.colour = self.mix(self.colour, colour, line)
    core = self.math("MULTIPLY", self.ramp(edge.outputs["Distance"], 0.0, width * 0.45, 1.0, 0.0), w)
    if hot is not None:
        self.colour = self.mix(self.colour, hot, core)
    if depth:
        cell = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")
        self.link(p, cell.inputs["Vector"])
        dome = self.ramp(cell.outputs["Distance"], 0.0, 0.75, 1.0, 0.0)
        self.add_height(self.math("MULTIPLY", self.math("SUBTRACT", self.math("MULTIPLY", dome, 0.5), line), w), depth)
    if glow is not None:
        self.add_glow(self.math("MAXIMUM", self.math("MULTIPLY", line, 0.65), core), glow)


def _glow_spots(self, weight, size: float, radius: float, colour: tuple, glow: tuple, hot: tuple | None = None,
                seed_scale: tuple = (1.0, 1.0, 1.0)) -> None:
    """Glowing embers in the skin (Coalcub's spots, Magmaw's lava dots): round spots one per voronoi
    cell of `size` metres, radius a share of the cell, each a different size; painted `colour` with
    a `hot` centre and glowing `glow`."""
    p = self.scaled_pos(tuple(s / size for s in seed_scale))
    cell = self.node("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="F1")
    cell.inputs["Randomness"].default_value = 0.85
    self.link(p, cell.inputs["Vector"])
    big = self.node_out_bw(cell.outputs["Color"])
    r = self.math("MULTIPLY", self.math("ADD", 0.35, self.math("MULTIPLY", big, 1.1)), radius)
    d = self.math("DIVIDE", cell.outputs["Distance"], r)
    w = weight if not isinstance(weight, (int, float)) else self.value(weight)
    spot = self.math("MULTIPLY", self.ramp(d, 0.8, 1.0, 1.0, 0.0), w)
    self.colour = self.mix(self.colour, colour, spot)
    centre = self.math("MULTIPLY", self.ramp(d, 0.0, 0.6, 1.0, 0.0), w)
    if hot is not None:
        self.colour = self.mix(self.colour, hot, centre)
    self.add_glow(self.math("MAXIMUM", self.math("MULTIPLY", spot, 0.7), centre), glow)


def _glow_region(self, mask: int, glow: tuple, width: float = 0.08) -> None:
    """Glow over a whole painted region (a mask, sharpened at 0.5): flames, a lava belly."""
    self.add_glow(self.edge(mask, width), glow)


Shader.add_glow = _add_glow
Shader.cracks = _cracks
Shader.glow_spots = _glow_spots
Shader.glow_region = _glow_region


def bake_glow(ob: bpy.types.Object, titan_id: str, shade_fn, blend_dir: str, size: int, strength: float = 1.0) -> bool:
    """Run after bake_body(..., keep_paint=True) (the glow is painted from the same vertex fields,
    which this removes after): when shade_fn adds glow (Shader.add_glow, cracks, glow_spots,
    glow_region), bakes it into a third picture `<id>-glow` (half the colour picture's size) and
    gives M_Body that picture as its emission at `strength` (at most 2.5: strong emission turns white
    under the game's glow). Returns False, baking nothing, when shade_fn adds none. Either way it then
    removes the vertex paint fields, so call it once, last of the bakes. Each titan's
    `.import` for `<id>_<id>-glow.jpg` needs compress/mode=2, as the other pictures."""
    mat = bpy.data.materials.new("BakeGlow")
    sh = Shader(mat)
    sh.glow = None
    shade_fn(sh)
    if BODY_MASKS not in ob.data.color_attributes:
        raise RuntimeError("bake_glow: the paint is gone; call bake_body(..., keep_paint=True) first")
    if sh.glow is None:
        bpy.data.materials.remove(mat)
        _drop_paint(ob)
        _drop_dense(ob)
        return False
    emission = sh.node("ShaderNodeEmission")
    sh.link(sh.glow, emission.inputs["Color"])
    out = sh.node("ShaderNodeOutputMaterial")
    sh.link(emission.outputs[0], out.inputs["Surface"])
    body = ob.data.materials[0]
    img = bpy.data.images.new(f"{titan_id}-glow", size // 2, size // 2, alpha=False)
    _bake(ob, mat, img, "EMIT", 4, _DENSE.get(ob.name))
    img.filepath_raw = os.path.join(os.path.abspath(blend_dir), img.name + ".png")
    img.file_format = "PNG"
    img.save()
    ob.data.materials.clear()
    ob.data.materials.append(body)
    bpy.data.materials.remove(mat)
    tree = body.node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    tex = tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = min(2.5, strength)
    _drop_paint(ob)
    _drop_dense(ob)
    return True


# ---- 7b. flames: soft locks grown in the sculpt, painted red at the root to yellow at the tip -----
def flame_lock(root, out, length: float, radius: float, curl: float, side, steps: int = 6) -> list:
    """One lock of flame like a big lock of hair (as in Blazehound's mane): [(centre, radius,
    t along it)], swelling a little past the root, tapering to a soft rounded tip that curls towards
    `side` (an S-bend on the way). Add it to the sculpt with path_chain([(p, r) for p, r, _ in it]) and
    paint it with a FlameField."""
    root, out = Vector(root), Vector(out).normalized()
    side = Vector(side)
    side = (side - out * side.dot(out)).normalized()
    path = []
    for i in range(steps + 1):
        t = i / steps
        p = root + out * (length * t) + side * (curl * length * (t * t - 0.3 * math.sin(math.pi * t)))
        r = radius * (1.0 - t) ** 0.85 * (1.0 + 0.3 * math.sin(math.pi * t * 0.9)) + 0.014
        path.append((tuple(p), r, t))
    return path


def flame_blobs(path: list, steps: int = 3) -> list:
    """The sculpt blobs of one flame_lock."""
    return path_chain([(p, r) for p, r, _ in path], steps=steps)


class FlameField:
    """Where the flame locks are, for paint masks: at(co) -> (how much a point is in a lock 0..1 with
    the edge at 0.5, how far along it 0..1). The shade step paints by `along` (red root, yellow
    tip): see flame_paint."""

    def __init__(self, paths: list, margin: float = 0.03):
        self.samples = [(Vector(p), r, t) for path in paths for p, r, t in path]
        self.margin = margin

    def at(self, co: Vector) -> tuple:
        best, along = 0.0, 0.0
        for p, r, t in self.samples:
            m = min(1.0, max(0.0, 0.5 + (r + self.margin - (co - p).length) * 10.0))
            best = max(best, m)
            if m >= 0.5:
                along = max(along, t)
        return best, along


FIRE_RED = (0.72, 0.035, 0.005)
FIRE_ORANGE = (0.95, 0.26, 0.012)
FIRE_YELLOW = (1.0, 0.62, 0.08)


def flame_licks(sh: Shader, near_mask: int, ember: tuple, orange: tuple, yellow: tuple, streak: float = 0.045) -> None:
    """Paints fire into the fur round a flame's root: mask `near_mask` is 1 at the root, 0 where the fire ends;
    ember and orange licks with yellow streaks climb out of it, crisp and pointed, `streak` metres wide. Root the
    flame_tongue()s there with root=orange."""
    flicker = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    flicker.inputs["Detail"].default_value = 1.0
    sh.link(sh.scaled_pos((1 / streak, 1 / streak, 1 / (streak * 3.2))), flicker.inputs["Vector"])
    near = sh.math("ADD", sh.masks[near_mask], sh.math("MULTIPLY", sh.math("SUBTRACT", flicker.outputs["Fac"], 0.5), 0.9))
    for colour, at in ((ember, 0.3), (orange, 0.5), (yellow, 1.02)):
        sh.colour = sh.mix(sh.colour, tuple(colour), sh.math("MULTIPLY", sh.ramp(near, at, at + 0.07), sh.ramp(sh.masks[near_mask], 0.02, 0.15)))


def flame_paint(sh: Shader, fire_mask: int, along_mask: int, glow: float = 0.0, red: tuple = FIRE_RED,
                orange: tuple = FIRE_ORANGE, yellow: tuple = FIRE_YELLOW, streak: float = 0.08,
                tip_at: tuple = (0.6, 0.95)) -> None:
    """Paints the flame locks (mask `fire_mask`) red-orange at the root to yellow at the tip (mask
    `along_mask` 0..1 along a lock; yellow from tip_at[0] to tip_at[1] of the way), in tall soft flickering streaks `streak` metres wide; with glow > 0
    they also glow (that share of their colour)."""
    flicker = sh.node("ShaderNodeTexNoise", noise_dimensions="3D")
    flicker.inputs["Detail"].default_value = 2.0
    sh.link(sh.scaled_pos((1 / streak, 1 / streak, 1 / (streak * 3))), flicker.inputs["Vector"])
    red_orange = sh.mix(red, orange, sh.ramp(flicker.outputs["Fac"], 0.35, 0.6))
    tip = sh.math("ADD", sh.masks[along_mask], sh.math("MULTIPLY", sh.math("SUBTRACT", flicker.outputs["Fac"], 0.5), 0.5))
    fire = sh.mix(red_orange, yellow, sh.ramp(tip, *tip_at))
    inside = sh.edge(fire_mask, 0.3)
    sh.colour = sh.mix(sh.colour, fire, inside)
    if glow > 0:
        sh.add_glow(sh.math("MULTIPLY", inside, glow), (1.0, 0.55, 0.12))


FLAME_PALETTE = {  # a flame tongue's colours from its root to its tip, painted in one surface (flame_tongue)
    "M_FlameRed": ((0.55, 0.018, 0.004), 0.6, 0.0, 0.5),
    "M_FlameOrange": ((1.0, 0.2, 0.006), 0.6, 0.0, 0.9),
    "M_FlameYellow": ((1.0, 0.6, 0.07), 0.6, 0.0, 1.3),
}


def material_colour(mat: bpy.types.Material) -> tuple:
    """A flat material's linear colour."""
    return tuple(next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value[:3])


def _material_emission(mat: bpy.types.Material) -> float:
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"].default_value


def painted_like(mat: bpy.types.Material, name: str) -> bpy.types.Material:
    """A white material with `mat`'s roughness, for a part painted by vertex (part(colours=...))."""
    rough = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Roughness"].default_value
    return _made_material(name, ((1.0, 1.0, 1.0), rough, 0.0, 0.0))


def _made_material(name: str, spec: tuple) -> bpy.types.Material:
    """A material the kit makes for itself once a build (its painted eyes and flames)."""
    return bpy.data.materials.get(name) or materials({name: spec})[name]


def flame_tongue(base, out, side, length: float, width: float, mats: dict, name: str, label: str, group: str = "",
                 curl: float = 0.35, steps: int = 10, vary: int = 0, root: tuple | None = None) -> list:
    """One pointed, curling flame (the fire family's ears and tails): one smooth lick, painted from its
    root to its tip in the three FLAME_PALETTE colours mats holds (deep red at the root, so it grows out
    of the fur, or `root`: the fur's own colour there, which the orange then only warms; orange up its middle, yellow at the tip), a
    lighter streak up its front and back. Its
    UV tells the toon shader how far up the flame a point is (v, 0 to 1), so it glows more and licks
    more towards the tip. (One painted surface: nested flat-coloured layers read as paper.)"""
    base, out = Vector(base), Vector(out).normalized()
    side = (Vector(side) - out * Vector(side).dot(out)).normalized()
    across = out.cross(side)
    red, orange, yellow = (Vector(material_colour(mats[m])) for m in ("M_FlameRed", "M_FlameOrange", "M_FlameYellow"))
    red = Vector(root) if root else red
    glow = _made_material(FLAME_MATERIAL, ((1.0, 1.0, 1.0), 0.7, 0.0, 0.0))
    bend = curl * (1.0 + 0.12 * ((vary * 7) % 5 - 2))
    sides = 10
    bm = bmesh.new()
    colours, uvs = {}, {}

    def paint(v, t: float, face: float) -> None:
        """face: 1 on the front and back of the lick, 0 at its two edges."""
        hot = t + (0.3 if root else 0.16) * (face - 0.4)  # the streak: hotter up the middle
        c = red.lerp(orange, smoothstep(0.08, 0.42, hot) * (0.45 if root else 1.0)).lerp(yellow, smoothstep(0.5, 0.95, hot))
        colours[v] = tuple(c)

    rings = []
    for i in range(steps):
        t = i / steps
        sway = t * t - 0.3 * math.sin(math.pi * t) + 0.1 * math.sin(2 * math.pi * t)  # an S on the way to the curl
        centre = base + out * (length * t) + side * (bend * length * sway)
        r = width * 0.5 * (1.0 - t) ** 0.75 * (0.72 + 0.62 * math.sin(math.pi * min(1.0, t * 1.15 + 0.08)))
        if root:  # it swells out of the fur, instead of sitting on it like a petal
            r *= 0.7 + 0.3 * smoothstep(0.0, 0.32, t)
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides
            v = bm.verts.new(centre + side * (math.cos(a) * r * 0.62) + across * (math.sin(a) * r))
            ring.append(v)
            paint(v, t, abs(math.cos(a)))
            uvs[v] = (j / sides, t)
        rings.append(ring)
    tip = bm.verts.new(base + out * length + side * (bend * length))
    pole = bm.verts.new(base - out * (width * 0.25))
    paint(tip, 1.0, 1.0)
    paint(pole, 0.0, 0.0)
    uvs[tip], uvs[pole] = (0.5, 1.0), (0.5, -0.05)  # a little under the root ring: no empty UV faces
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(sides):
            bm.faces.new((r0[j], r0[(j + 1) % sides], r1[(j + 1) % sides], r1[j]))
    for j in range(sides):
        bm.faces.new((rings[-1][j], rings[-1][(j + 1) % sides], tip))
        bm.faces.new((rings[0][(j + 1) % sides], rings[0][j], pole))
    return [part(name, bm, glow, smooth=True, label=label, group=group, colours=colours, uvs=uvs)]


def flame_cluster(base, tongues: list, mats: dict, name: str, label: str, group: str = "",
                  root: tuple | None = None) -> list:
    """A bunch of flame_tongue()s from one spot: tongues = [(out, side, length, width, curl), ...]."""
    parts = []
    for i, (out, side_, length, width, curl) in enumerate(tongues):
        o = Vector(out).normalized()
        across = o.cross(Vector(side_)).normalized() if o.cross(Vector(side_)).length > 1e-4 else Vector((1, 0, 0))
        lean = Vector((o.x, o.y, 0.0))
        lean = lean.normalized() if lean.length > 1e-3 else Vector((0, 0, 0))
        # roots apart, each pushed out the way its flame leans: no two skins graze (z-fighting)
        b = Vector(base) + o * (0.006 * i) + across * (0.01 * ((i % 3) - 1)) + lean * (width * 0.22)
        parts += flame_tongue(b, out, side_, length, width, mats, f"{name}{i}", label, group, curl=curl, vary=i, root=root)
    return parts


# ---- 7c. body plans: bones, held feet and walks -------------------------------------------------
def quadruped_bones(spine: list, front: list, hind: list, tail: list | None = None, extra: list | None = None) -> tuple:
    """A four-legged skeleton (Blazehound's bone names, so its moves read the same):
    spine = 6 points [rump, waist, withers, neck base, head base, nose] giving hips (rump to waist),
    spine, chest, neck and head; front = [shoulder, elbow, wrist, toe tip] and hind = [hip, knee, hock,
    toe tip] on the +X side (mirrored); tail = points from its root (bones tail.1..n off the hips);
    extra = more (name, head, tail, parent) specs (ears, jaw). Returns (specs, legs) with legs the
    (upper, lower, paw) bones for plant_feet and lift_feet."""
    names = ["hips", "spine", "chest", "neck", "head"]
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None)]
    parent = "root"
    for i, name in enumerate(names):
        specs.append((name, tuple(spine[i]), tuple(spine[i + 1]), parent))
        parent = name
    for s, side_ in ((1, "L"), (-1, "R")):
        f = [tuple(mirror(p, s)) for p in front]
        h = [tuple(mirror(p, s)) for p in hind]
        specs += [(f"upperarm.{side_}", f[0], f[1], "chest"), (f"forearm.{side_}", f[1], f[2], f"upperarm.{side_}"),
                  (f"frontpaw.{side_}", f[2], f[3], f"forearm.{side_}"),
                  (f"thigh.{side_}", h[0], h[1], "hips"), (f"shin.{side_}", h[1], h[2], f"thigh.{side_}"),
                  (f"hindpaw.{side_}", h[2], h[3], f"shin.{side_}")]
    legs = [(f"upperarm.{s}", f"forearm.{s}", f"frontpaw.{s}") for s in "LR"] + \
        [(f"thigh.{s}", f"shin.{s}", f"hindpaw.{s}") for s in "LR"]
    parent = "hips"
    for i in range(len(tail or []) - 1):
        specs.append((f"tail.{i + 1}", tuple(tail[i]), tuple(tail[i + 1]), parent))
        parent = f"tail.{i + 1}"
    return specs + list(extra or []), legs


def biped_bones(spine: list, arm: list, leg: list, tail: list | None = None, extra: list | None = None) -> tuple:
    """A two-legged skeleton (Drageen's bone names): spine = 6 points [pelvis, waist, chest, neck
    base, head base, head top] giving hips, spine, chest, neck and head; arm = [shoulder, elbow,
    wrist, fingertips] and leg = [hip, knee, ankle, toe tip] on the +X side (mirrored); tail and extra
    as quadruped_bones. Returns (specs, legs) with legs the (thigh, shin, foot) bones."""
    names = ["hips", "spine", "chest", "neck", "head"]
    specs = [("root", (0, 0, 0), (0, 0.25, 0), None)]
    parent = "root"
    for i, name in enumerate(names):
        specs.append((name, tuple(spine[i]), tuple(spine[i + 1]), parent))
        parent = name
    for s, side_ in ((1, "L"), (-1, "R")):
        a = [tuple(mirror(p, s)) for p in arm]
        lg = [tuple(mirror(p, s)) for p in leg]
        specs += [(f"upperarm.{side_}", a[0], a[1], "chest"), (f"forearm.{side_}", a[1], a[2], f"upperarm.{side_}"),
                  (f"hand.{side_}", a[2], a[3], f"forearm.{side_}"),
                  (f"thigh.{side_}", lg[0], lg[1], "hips"), (f"shin.{side_}", lg[1], lg[2], f"thigh.{side_}"),
                  (f"foot.{side_}", lg[2], lg[3], f"shin.{side_}")]
    legs = [(f"thigh.{s}", f"shin.{s}", f"foot.{s}") for s in "LR"]
    parent = "hips"
    for i in range(len(tail or []) - 1):
        specs.append((f"tail.{i + 1}", tuple(tail[i]), tuple(tail[i + 1]), parent))
        parent = f"tail.{i + 1}"
    return specs + list(extra or []), legs


def tail_bones(specs: list) -> list:
    """The tail bones in a spec list, root first."""
    return [s[0] for s in specs if s[0].startswith("tail.")]


def quad_walk(t: float, swing: float = 20.0, fold: float = 30.0, bob: float = 0.012, sink: float = 0.014,
              tail: list | None = None, tail_swing: float = 12.0, roll: float = 3.0) -> tuple:
    """A trot on the spot for a quadruped_bones skeleton (one loop, two steps): diagonal legs
    together (front left with hind right), each lifting with the lower joint folding by `fold` degrees
    as it comes through and swinging `swing` degrees, the body riding lowest as a pair lands, the head
    bobbing a beat after it, the tail swinging against the hips. Returns (rot, loc, scale) to change
    or add to (a waddle: more roll; a heavy one: less swing, more bob)."""
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    lift_a, lift_b = max(0.0, c) ** 2, max(0.0, -c) ** 2  # pair A: front L + hind R
    rot = {
        "upperarm.L": (-swing * s, 0, 0), "upperarm.R": (swing * s, 0, 0),
        "forearm.L": (fold * lift_a, 0, 0), "forearm.R": (fold * lift_b, 0, 0),
        "frontpaw.L": (-fold / 2 * lift_a, 0, 0), "frontpaw.R": (-fold / 2 * lift_b, 0, 0),
        "thigh.R": (-swing * 0.9 * s, 0, 0), "thigh.L": (swing * 0.9 * s, 0, 0),
        "shin.R": (-fold * 0.87 * lift_a, 0, 0), "shin.L": (-fold * 0.87 * lift_b, 0, 0),
        "hindpaw.R": (fold * 0.67 * lift_a, 0, 0), "hindpaw.L": (fold * 0.67 * lift_b, 0, 0),
        "hips": (0, roll * s, 4 * s),
        "chest": (1.5 * math.cos(2 * w), 0, -5 * s),
        "neck": (2.5 * math.cos(2 * w - 0.8), 0, 2 * s),
        "head": (-2 * math.cos(2 * w - 1.2), 0, 2 * s),
    }
    for i, bone in enumerate(tail or [], start=1):
        rot[bone] = (2 * math.sin(2 * w - 0.6 * i), 0, -tail_swing * math.sin(w - 0.6 * i))
    loc = {"hips": (0, 0, bob * math.cos(2 * w) - sink)}
    return rot, loc, {}


def biped_walk(t: float, swing: float = 20.0, fold: float = 34.0, bob: float = 0.012, sink: float = 0.02,
               arm_swing: float = 8.0, sway: float = 0.02, tail: list | None = None, tail_swing: float = 9.0) -> tuple:
    """A stride on the spot for a biped_bones skeleton (one loop, two steps), as Drageen's: each leg
    swings `swing` degrees with the knee folding `fold` as the foot comes through, the body riding
    lowest as a foot lands and swaying `sway` metres over the standing leg, the chest turning against
    the hips, the arms swinging against the legs, the tail swinging. Returns (rot, loc, scale)."""
    w = 2 * math.pi * t
    s, c = math.sin(w), math.cos(w)
    lift_l, lift_r = max(0.0, c) ** 2, max(0.0, -c) ** 2
    rot = {
        "thigh.L": (-swing * s - 0.7 * swing * lift_l, 0, 0), "thigh.R": (swing * s - 0.7 * swing * lift_r, 0, 0),
        "shin.L": (fold * lift_l, 0, 0), "shin.R": (fold * lift_r, 0, 0),
        "foot.L": (swing * s - 0.65 * fold * lift_l, 0, 0), "foot.R": (-swing * s - 0.65 * fold * lift_r, 0, 0),
        "hips": (0, 3 * c, 5 * s),
        "spine": (2, 0, -2 * s),
        "chest": (2 + 1.5 * math.cos(2 * w), 0, -5 * s),
        "head": (-1.5 * math.cos(2 * w - 0.6), 0, 3 * s),
        "upperarm.L": (arm_swing * s, 0, 0), "upperarm.R": (-arm_swing * s, 0, 0),
    }
    for i, bone in enumerate(tail or [], start=1):
        rot[bone] = (1.5 * math.sin(2 * w - 0.7 * i), 0, -tail_swing * math.sin(w - 0.5 - 0.45 * i))
    loc = {"hips": (-sway * c, 0, bob * math.cos(2 * w) - sink)}
    return rot, loc, {}


def float_bob(t: float, height: float, bob: float = 0.035, squash: float = 0.018) -> tuple:
    """A floating titan's idle bob (Bubbo's): (location z of the body bone, its uniform scale) at t
    in 0..1 of the loop; it rides `height` above its rest, `bob` up and down once a loop, fullest at
    the bottom. Keep the floater's lowest point above the ground in every move."""
    b = math.sin(2 * math.pi * t)
    return height + bob * b, 1.0 - squash * b


# ---- 7d. wings and fins ---------------------------------------------------------------------------
def wing_skin(centre: Vector, outline: list, back: Vector, thickness: float, rings: int = 6,
              billow: float = 0.06) -> bmesh.types.BMesh:
    """A wing or fin skin (as Drageen's): a fan from `centre` (the wrist or fin root) to an
    outline, softly cupped (it billows `back` between the root and the rim) and thick at the root,
    thinning to a rounded rim, so it has no flat faces or hard edges. The outline runs round the root
    (star-shaped from it)."""
    back = Vector(back).normalized()
    centre = Vector(centre)
    bm = bmesh.new()
    n = len(outline)

    def point(i: int, j: int, side_: int) -> Vector:
        r = j / rings
        p = centre + (Vector(outline[i]) - centre) * r
        bow = billow * math.sin(math.pi * r) * (Vector(outline[i]) - centre).length
        puff = thickness * 0.5 * max(0.0, 1.0 - r * r) ** 0.6
        return p + back * bow + back * side_ * (puff + 0.0006)

    grid = {sd: [[bm.verts.new(point(i, j, sd)) for j in range(rings + 1)] for i in range(n)] for sd in (1, -1)}
    f, b = grid[1], grid[-1]
    for i in range(n - 1):
        for j in range(rings):
            bm.faces.new((f[i][j], f[i + 1][j], f[i + 1][j + 1], f[i][j + 1]))
            bm.faces.new((b[i][j + 1], b[i + 1][j + 1], b[i + 1][j], b[i][j]))
        bm.faces.new((f[i][rings], f[i + 1][rings], b[i + 1][rings], b[i][rings]))
    for i, flip in ((0, False), (n - 1, True)):
        for j in range(rings):
            q = (f[i][j], f[i][j + 1], b[i][j + 1], b[i][j])
            bm.faces.new(q[::-1] if flip else q)
    bmesh.ops.remove_doubles(bm, verts=[f[i][0] for i in range(n)] + [b[i][0] for i in range(n)], dist=1e-5)
    return bm


def scalloped(root: Vector, tips: list, end: Vector, sag: float = 0.18) -> list:
    """A wing or fin outline round `root`: each tip, then a scallop bowing back towards the root
    between it and the next (the last one towards `end`), then `end`."""
    root = Vector(root)
    out = []
    pts = [Vector(t) for t in tips] + [Vector(end)]
    for a, b in zip(pts, pts[1:]):
        out.append(a)
        mid = a.lerp(b, 0.5)
        out.append(mid + (root - mid).normalized() * (a - b).length * sag)
    out.append(pts[-1])
    return out


def wing(s: int, root, wrist, tips: list, body_end, mats: dict, skin: str, spar: str, tip: str | None = None,
         thickness: float = 0.016, spar_radius: float = 0.03, label: str = "wing") -> list:
    """One wing on side s (points given for the +X side): a membrane (material `skin`) between
    spars (material `spar`) from the shoulder `root` to the `wrist` and from it to each finger tip,
    each tip with a small flame-like point of material `tip` if given. Ride it on a wing bone (root to
    wrist) and merge that bone's skin weights into the chest (merge_groups)."""
    root, wrist, body_end = mirror(root, s), mirror(wrist, s), mirror(body_end, s)
    tips = [mirror(t, s) for t in tips]
    outline = scalloped(wrist, tips, body_end) + [root]
    normal = (tips[0] - wrist).cross(tips[-1] - wrist).normalized() * s
    w = {"label": f"{side(s)} {label}", "group": label.capitalize() + "s", "smooth": True}
    parts = [part(f"Membrane{s}", wing_skin(wrist, outline, normal, thickness), mats[skin], **w)]
    r = spar_radius
    parts.append(part(f"Arm{s}", tube([root, root.lerp(wrist, 0.5) + Vector((0, 0, 0.04)), wrist], [r, r * 0.8, r * 0.67], 8), mats[spar], **w))
    for i, t in enumerate(tips):
        parts.append(part(f"Spar{s}_{i}", tube([wrist, wrist.lerp(t, 0.5) + normal * 0.012, t], [r * 0.63, r * 0.5, r * 0.37], 8), mats[spar], **w))
        if tip:
            d = (t - wrist).normalized()
            parts.append(part(f"WingTip{s}_{i}", tongue(t - d * 0.04, d, normal, 0.11, 0.055, curl=0.2, thin=0.5, steps=5, sides=8), mats[tip], **w))
    return parts


def fin(root, tips: list, end, normal, mat, name: str, label: str, group: str = "", thickness: float = 0.02,
        billow: float = 0.08) -> bpy.types.Object:
    """A fin (a fish's side or back fin, a frill): a soft cupped skin from `root` through `tips`
    (scalloped between them) to `end`, cupped towards `normal`. Points are final (mirror them first)."""
    outline = scalloped(root, tips, end, sag=0.12)
    return part(name, wing_skin(root, outline, normal, thickness, rings=5, billow=billow), mat, smooth=True,
                label=label, group=group)


# ---- 7e. rock plates and leaves ---------------------------------------------------------------------
def rock(centre, half, seed: int = 0, lumps: float = 0.18, rot: Matrix | None = None) -> bmesh.types.BMesh:
    """A chunky rock (Magmaw's shoulder boulders, Emberclaw's plates): a once-subdivided icosphere
    with half-sizes `half`, each corner pushed in or out by up to `lumps` of its size (a seeded,
    repeatable pattern), flat faces (a rock's crisp facets; give its part smooth=False)."""
    import random
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    for v in bm.verts:
        n = v.co.normalized()
        v.co = n * (1.0 + lumps * (rnd.random() * 2 - 1))
        v.co.z = max(v.co.z, -0.55)  # a flatter underside, where it sits on the body
    bmesh.ops.scale(bm, vec=Vector(half), verts=bm.verts)
    if rot is not None:
        bmesh.ops.transform(bm, matrix=rot.to_4x4(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(centre), verts=bm.verts)
    return bm


def rock_on(bvh: BVHTree, inside, out, half, sink: float = 0.35, seed: int = 0, lumps: float = 0.18) -> bmesh.types.BMesh:
    """A rock plate sitting on the skin: found by a ray from `inside` towards `out`, its flat
    underside along the skin's normal, sunk by `sink` of its thickness (half[2]) so it never floats."""
    loc, nrm = surface(bvh, inside, out)
    m = frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    return rock(loc + nrm * Vector(half)[2] * (1.0 - sink - 0.45), half, seed, lumps, m)


def _plate_frame(bvh: BVHTree, inside, out, half, up) -> tuple:
    """Where a plate lies and which way it is turned: its height runs up the body, on a back or the top of a head (`out` more
    than 45 degrees up) towards the tail, or along `up`. Chosen from `out`, not from the one triangle the ray meets: that
    turns a plate on a back by 46 degrees for a triangle tipped 2 more, and the seat and the plate meet different ones."""
    if min(half) <= 0.0:
        raise ValueError(f"a plate needs a size in every direction, not {tuple(half)}")
    loc, nrm = surface(bvh, inside, out)
    way = Vector(up if up is not None else (0, 1, 0) if abs(Vector(out).normalized().z) > 0.7 else (0, 0, 1)).normalized()
    upward = way - nrm * nrm.dot(way)
    if upward.length < 0.3:
        raise ValueError("a plate's height would run straight into the skin here: say which way it lies with up=")
    upward.normalize()
    return loc, nrm, upward.cross(nrm), upward


def plate_on(bvh: BVHTree, inside, out, half, seed: int = 0, lumps: float = 0.12, sides: int = 7, *,
             up=None) -> bmesh.types.BMesh:
    """A chunky armour plate or rock that belongs to the body: its rim follows the skin wherever that bends (rock_on's flat
    underside leaves its edges in the air on a round limb), its edges are chamfered and its top is a low, uneven dome.
    `half`: half its width, half its height up the body, and how far it stands out (m); `sides` corners, moved by up to `lumps`
    of its size (seeded). `up`: which way its height runs (_plate_frame). Give its part smooth=True. Call plate_seat() with the
    same numbers in soft_body's `shape` step. 112 triangles at 7 sides."""
    import random
    if sides < 3:
        raise ValueError(f"plate_on: {sides} sides make no plate")
    rnd = random.Random(seed)
    loc, nrm, across, upward = _plate_frame(bvh, inside, out, half, up)
    back = bvh.ray_cast(loc - nrm * 1e-4, -nrm)[3]  # how thick the body is here: on an ear or a fin the underside stays inside it
    deep = half[2] if back is None else min(half[2], back * 0.9)
    corners = []
    for i in range(sides):
        a = math.tau * (i + 0.5 * (rnd.random() - 0.5)) / sides
        far = 1.0 + lumps * (rnd.random() * 2 - 1)
        corners.append((math.cos(a) * far, math.sin(a) * far))
    outline = []  # each corner cut off: two points, a fifth of the way to its neighbours
    for i, c in enumerate(corners):
        for other in (corners[i - 1], corners[(i + 1) % sides]):
            outline.append((c[0] + (other[0] - c[0]) * 0.2, c[1] + (other[1] - c[1]) * 0.2))
    tilt = (lumps * (rnd.random() * 2 - 1), lumps * (rnd.random() * 2 - 1))
    bm = bmesh.new()

    def at(a: float, b: float, lift: float):
        q = loc + across * (a * half[0]) + upward * (b * half[1])
        skin, n, _, _ = bvh.find_nearest(q)
        return bm.verts.new(skin + (n + nrm).normalized() * (lift * (deep if lift < 0.0 else half[2])))

    rings = []
    for size, lift in ((0.94, -0.35), (1.0, 0.5), (0.9, 0.86), (0.5, 1.0)):
        rings.append([at(a * size, b * size, lift * (1.0 + (a * tilt[0] + b * tilt[1]) * max(lift, 0.0))) for a, b in outline])
    for low, high in zip(rings, rings[1:]):
        for i in range(len(low)):
            j = (i + 1) % len(low)
            bm.faces.new((low[i], low[j], high[j], high[i]))
    top, under = at(0.0, 0.0, 1.06), at(0.0, 0.0, -0.4)
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        bm.faces.new((rings[-1][i], rings[-1][j], top))
        bm.faces.new((rings[0][j], rings[0][i], under))
    return bm


def plate_seat(body: bpy.types.Object, inside, out, half, lip: float = 0.22, *, up=None) -> None:
    """Raises the skin in a soft lip round the place where plate_on(bvh, inside, out, half) will lie, so the plate grows out
    of the body. `lip` is its height as a share of how far the plate stands out. In soft_body's `shape` step, once for each plate."""
    loc, nrm, across, upward = _plate_frame(body_bvh(body), inside, out, half, up)
    reach = max(half[0], half[1])
    for v in body.data.vertices:
        rel = v.co - loc
        if rel.length > reach * 1.9 or v.normal.dot(nrm) < 0.1:
            continue
        r = math.hypot(rel.dot(across) / half[0], rel.dot(upward) / half[1])
        v.co += v.normal * (half[2] * lip * math.exp(-((r - 1.12) / 0.2) ** 2))
    body.data.update()


def leaf(base, direction, normal, length: float, width: float, curl: float = 0.15, fold: float = 0.25,
         steps: int = 6, thickness: float = 0.008) -> bmesh.types.BMesh:
    """A leaf (for grass titans): pointed at both ends, widest at 40 %, folded along its mid-rib by
    `fold` of its half-width, curling back by `curl` of its length; a closed thin solid (single-sided
    material is fine)."""
    d = Vector(direction).normalized()
    nrm = Vector(normal)
    nrm = (nrm - d * nrm.dot(d)).normalized()
    across = d.cross(nrm)
    bm = bmesh.new()
    rows = []
    for i in range(steps + 1):
        t = i / steps
        half = width * 0.5 * math.sin(math.pi * t ** 0.8)
        centre = Vector(base) + d * (length * t) + nrm * (curl * length * t * t)
        row = []
        for j, a in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
            p = centre + across * (a * half) + nrm * (fold * half * abs(a) ** 1.5)
            row.append((p + nrm * thickness * 0.5, p - nrm * thickness * 0.5))
        rows.append(row)
    top = [[bm.verts.new(r[0]) for r in row] for row in rows]
    bot = [[bm.verts.new(r[1]) for r in row] for row in rows]
    for i in range(steps):
        for j in range(4):
            bm.faces.new((top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j]))
            bm.faces.new((bot[i + 1][j], bot[i + 1][j + 1], bot[i][j + 1], bot[i][j]))
    for i in range(steps):  # the two edges
        for j, flip in ((0, True), (4, False)):
            q = (top[i][j], top[i + 1][j], bot[i + 1][j], bot[i][j])
            bm.faces.new(q[::-1] if flip else q)
    for i, flip in ((0, True), (steps, False)):  # the two ends
        for j in range(4):
            q = (top[i][j], top[i][j + 1], bot[i][j + 1], bot[i][j])
            bm.faces.new(q if flip else q[::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=thickness * 0.02 + 1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# ---- 7f. eyes that read as drawn ----------------------------------------------------------------
def _up_on(nrm: Vector) -> Vector:
    """Up along the skin where it faces nrm; towards the back for an eye right on top of the head."""
    way = Vector((0, 0, 1)) if abs(nrm.z) < 0.999 else Vector((0, 1, 0))
    return (way - nrm * nrm.dot(way)).normalized()


def _eye_frame(nrm: Vector, s: int) -> tuple:
    """(towards the eye's outer corner, up) along the skin. The two are only square to each other where the skin faces
    forward or to the side; every titan's eyes are built with them, so it stays, and a build says when an eye leans."""
    lateral = (Vector((s, 0, 0)) - nrm * nrm.x * s).normalized()
    upward = _up_on(nrm)
    if abs(lateral.dot(upward)) > 0.5:
        print(f"WARNING: an eye where the skin faces up ({nrm.x:.2f}, {nrm.y:.2f}, {nrm.z:.2f}) is drawn askew: point it more forward")
    return lateral, upward


def eye_rest(body: bpy.types.Object, head, out, size: tuple, amount: float = 0.45) -> None:
    """Flattens the skin where cartoon_eye(head, out, size) will lie, fading out round it, so a big eye
    keeps its oval from the side instead of wrapping round the head. Call it on the soft body before
    paint_fields and bake_body; `amount` 0 to 1."""
    loc, nrm = surface(body_bvh(body), head, out)
    upward = _up_on(nrm)
    across = upward.cross(nrm)
    for v in body.data.vertices:
        rel = v.co - loc
        depth = rel.dot(nrm)
        if abs(depth) > max(size):
            continue
        r = math.hypot(rel.dot(across) / size[0], rel.dot(upward) / size[1])
        v.co += nrm * ((-0.05 * min(size) - depth) * amount * smoothstep(1.75, 0.95, r))
    body.data.update()


def eye_socket(body: bpy.types.Object, head, out, size: tuple, depth: float = 0.2, rim: float = 0.4) -> None:
    """Sets the place where cartoon_eye(head, out, size, bulge=0.2) will lie into the head: a shallow hollow with soft
    walls and a low swell of skin round it, highest over the top (the brow's side of the lid), so from the side the head
    covers the eye's edge and it is no disc stuck on. `depth` and `rim` (the hollow's depth, and the swell as a share
    of it) in shares of the eye's smaller half size. Call it for each eye in soft_body's `shape` step;
    eye_rest() first when the head is much rounder than the eye."""
    loc, nrm = surface(body_bvh(body), head, out)
    upward = _up_on(nrm)
    across = upward.cross(nrm)
    deep = depth * min(size)
    for v in body.data.vertices:
        rel = v.co - loc
        if abs(rel.dot(nrm)) > max(size) * 1.2 or v.normal.dot(nrm) < 0.0:
            continue
        a, b = rel.dot(across) / size[0], rel.dot(upward) / size[1]
        r = math.hypot(a, b)
        over = 0.6 + 0.4 * max(0.0, b / max(r, 1e-6))
        v.co += nrm * (-deep * smoothstep(1.32, 1.0, r) + deep * rim * over * math.exp(-((r - 1.42) / 0.2) ** 2))
    body.data.update()


def cartoon_eye(bvh: BVHTree, head: Vector, out, mats: dict, s: int, size: tuple = (0.05, 0.06), iris: str = "M_Iris",
                pupil: str = "M_Pupil", glint: str = "M_Glint", lid: str = "M_Dark", lid_width: float = 0.006,
                tag: str = "", sink: float = 0.012, slant: float = 0.0, white: tuple | None = None,
                iris_share: tuple = (0.8, 0.9), look: tuple = (0.0, 0.0), segs: int = 44, blink: bool = True,
                bulge: float = 0.42) -> list:
    """A big, shiny, drawn eye laid on the skin where a ray from `head` towards `out` leaves it, every
    bit of it painted by vertex in one material (EYE_MATERIAL: one draw call): a dark line round it, an
    iris in the colour of material `iris` (deep under the lid, bright and warm low down, a darker ring at
    its edge, fine fibres), a pupil, a big and a small catch light, and a bold lid line over the top,
    thickest towards the outer corner, tapering past it. size = (half width, half height) of the
    whole eye; its edge lies on the skin all the way round however the face curves, and it bulges
    gently out of it. `white` (a linear colour) gives it a white, the iris then `iris_share` of the eye
    and shifted by `look` (+x to the titan's own side, +y up). `slant` (degrees) tips it so its inner
    corner sits lower: an angry eye (Magmaw's). The toon shader blinks it (`blink`; an eye laid on
    a separate white does not). `bulge` is how far its middle stands out, a share of its smaller half size: 0.42 stands
    off the head like goggles from the side; with eye_socket() use 0.2. `sink` is only used by a glowing iris (its material has emission), which is built in
    layers (_layered_eye). Returns the parts, labelled "<Left|Right> eye" in group "Eyes"."""
    if _material_emission(mats[iris]) > 0.0:
        if white:
            raise ValueError("cartoon_eye: a glowing iris (_layered_eye) cannot have a white")
        return _layered_eye(bvh, head, out, mats, s, size, iris, pupil, glint, lid, lid_width, tag, sink, slant, bulge / 0.42)
    loc, nrm = surface(bvh, head, out)
    e = {"label": f"{side(s)} eye", "group": "Eyes", "smooth": True}
    sx_, sy_ = size
    lateral, upward = _eye_frame(nrm, s)
    if slant:
        a = math.radians(slant)
        lateral, upward = (lateral * math.cos(a) + upward * math.sin(a)).normalized(), \
            (upward * math.cos(a) - lateral * math.sin(a)).normalized()
    mat = _made_material(EYE_MATERIAL if blink else EYE_STILL_MATERIAL, ((1.0, 1.0, 1.0), 0.3, 0.0, 0.0))
    c_iris, c_pupil, c_lid = (Vector(material_colour(mats[m])) for m in (iris, pupil, lid))
    reach = max(size) * 4.0
    swell = min(size) * bulge

    def skin(a: float, b: float) -> Vector:
        """The skin under the eye's point (a, b: shares of its half sizes)."""
        at = loc + lateral * (a * sx_) + upward * (b * sy_)
        hit, hn, _, _ = bvh.ray_cast(at + nrm * reach, -nrm)
        if hit is None or hn.dot(nrm) < 0.1:  # off the edge of what it lies on
            hit = bvh.find_nearest(at)[0]
        return hit

    def dome(a: float, b: float, lift: float = 0.0) -> Vector:
        r2 = min(1.0, a * a + b * b)
        return skin(a, b) + nrm * (0.0012 + swell * math.sqrt(1.0 - r2 * 0.96) * (1.0 - r2 ** 4) + lift)

    share = iris_share if white is not None else (0.93, 0.93)
    at_iris = look if white is not None else (0.0, 0.0)

    def spot(r: float, t: float) -> tuple:
        """The point (a, b) at angle t: r 0 to 1 out over the iris, 1 to 2 from its edge to the eye's edge, so
        the rings of points run exactly along the painted edges."""
        ca, cb = math.cos(t), math.sin(t)
        ia, ib = at_iris[0] + share[0] * min(r, 1.0) * ca, at_iris[1] + share[1] * min(r, 1.0) * cb
        out_ = max(0.0, r - 1.0)
        return ia + (ca - ia) * out_, ib + (cb - ib) * out_

    def paint(r: float, t: float) -> Vector:
        """The eye's colour there."""
        if r >= (1.0 if white is None else 1.72):
            return c_lid  # the line round it
        if r > 1.0:
            b = spot(r, t)[1]
            return Vector(white) * (0.5 + 0.5 * smoothstep(0.95, 0.15, b))  # the white, in the lid's shade at the top
        if r <= PUPIL:
            return c_pupil
        low = smoothstep(0.35, -0.85, r * math.sin(t))  # the light pooled low in the iris
        c = c_iris * (0.3 + 0.47 * smoothstep(0.75, -0.2, r * math.sin(t)))  # deep in the lid's soft shade
        warm = Vector((min(1.0, c_iris.x * 2.1 + 0.07), min(1.0, c_iris.y * 2.1 + 0.05), min(1.0, c_iris.z * 1.7 + 0.02)))
        c = c.lerp(warm, low * 0.9) * (1.0 + 0.09 * math.sin(t * 16.0))  # and its fine fibres
        return c.lerp(c_iris * 0.16, smoothstep(0.84, 0.97, r) * 0.9)  # the darker ring at its edge

    PUPIL = 0.57
    rows = [0.3, PUPIL, PUPIL + 0.035, 0.72, 0.86, 0.94, 1.0]  # tight at the painted edges
    rows += [1.06, 1.4, 1.71, 1.78, 2.0] if white is not None else [1.35, 2.0]
    bm = bmesh.new()
    colours, uvs = {}, {}

    def vert(co: Vector, c: Vector):
        """uv: metres from the eye's middle, across and up, 0.5 in the middle (a flat projection, so with one
        shading normal over the whole eye the tangents run exactly across and up it: the blink needs both)."""
        v = bm.verts.new(co)
        colours[v] = tuple(max(0.0, min(1.0, x)) for x in c)
        uvs[v] = (0.5 + (co - loc).dot(lateral), 0.5 + (co - loc).dot(upward))
        return v

    middle = vert(dome(*at_iris), c_pupil)
    angles = [2 * math.pi * i / segs for i in range(segs)]
    rings = [[vert(dome(*spot(r, t)), paint(r, t)) for t in angles] for r in rows]
    skirt = [vert(skin(math.cos(t) * 1.02, math.sin(t) * 1.02) - nrm * 0.006, c_lid) for t in angles]
    deepest = min((v.co - loc).dot(nrm) for v in skirt)
    back = vert(loc + nrm * (deepest - 0.004), c_lid)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((middle, rings[0][i], rings[0][j]))
        for r0, r1 in zip(rings, rings[1:]):
            bm.faces.new((r0[i], r1[i], r1[j], r0[j]))
        bm.faces.new((rings[-1][i], skirt[i], skirt[j], rings[-1][j]))
        bm.faces.new((skirt[i], back, skirt[j]))
    parts = [part(f"Eye{tag}{s}", bm, mat, colours=colours, uvs=uvs, facing=nrm, **e)]

    def catch_light(name: str, a: float, b: float, r: float) -> None:
        """A round white spot, a thin lens standing just proud of the eye."""
        nonlocal bm, colours, uvs
        bm, colours, uvs = bmesh.new(), {}, {}
        n = 14
        ra, rb = r / sx_, r / sy_
        glow = Vector((1, 1, 1))
        top = vert(dome(a, b, 0.0022), glow)
        rims = [[vert(dome(a + ra * wide * math.cos(2 * math.pi * i / n), b + rb * wide * math.sin(2 * math.pi * i / n), lift), glow)
                 for i in range(n)] for wide, lift in ((0.92, 0.0018), (1.0, -0.002))]
        under = vert(dome(a, b, -0.004), glow)
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((top, rims[0][i], rims[0][j]))
            bm.faces.new((rims[0][i], rims[1][i], rims[1][j], rims[0][j]))
            bm.faces.new((rims[1][i], under, rims[1][j]))
        parts.append(part(name, bm, mat, colours=colours, uvs=uvs, facing=nrm, **e))

    small = min(sx_, sy_)
    catch_light(f"Glint{tag}{s}", at_iris[0] - 0.3 * s * share[0], at_iris[1] + 0.4 * share[1], small * 0.23)  # both eyes' on the same side
    catch_light(f"Glint2{tag}{s}", at_iris[0] + 0.3 * s * share[0], at_iris[1] - 0.42 * share[1], small * 0.1)
    # the lid: a tapering tube along the eye's top edge, past the outer corner
    bm, colours, uvs = bmesh.new(), {}, {}
    count, sides = 19, 8
    tubes, centres = [], []
    for i in range(count):
        t = i / (count - 1)
        a = math.radians(168 - 160 * t)
        out_ = 1.0 + 0.1 * smoothstep(0.82, 1.0, t)  # the flick at the outer corner
        ca, cb = math.cos(a) * out_, math.sin(a) * out_
        centres.append((skin(ca, cb) + nrm * 0.0015, lid_width * (0.12 + 1.25 * math.sin(math.pi * t ** 1.25) ** 0.8 * (0.62 + 0.38 * t))))
    for i, (p, r) in enumerate(centres):
        d = (centres[min(count - 1, i + 1)][0] - centres[max(0, i - 1)][0]).normalized()
        over = (nrm - d * nrm.dot(d)).normalized()
        across = d.cross(over)
        tubes.append([vert(p + (across * math.cos(2 * math.pi * j / sides) + over * math.sin(2 * math.pi * j / sides) * 0.8) * r, c_lid)
                      for j in range(sides)])
    for r0, r1 in zip(tubes, tubes[1:]):
        for j in range(sides):
            bm.faces.new((r0[j], r0[(j + 1) % sides], r1[(j + 1) % sides], r1[j]))
    bm.faces.new(tubes[0][::-1])
    bm.faces.new(tubes[-1])
    ends = [f for f in bm.faces if len(f.verts) > 4]
    bmesh.ops.triangulate(bm, faces=ends)
    parts.append(part(f"Lid{tag}{s}", bm, mat, colours=colours, uvs=uvs, facing=nrm, **e))
    return parts


def _layered_eye(bvh: BVHTree, head: Vector, out, mats: dict, s: int, size: tuple = (0.05, 0.06), iris: str = "M_Iris",
                pupil: str = "M_Pupil", glint: str = "M_Glint", lid: str = "M_Dark", lid_width: float = 0.006,
                tag: str = "", sink: float = 0.012, slant: float = 0.0, stand: float = 1.0) -> list:
    """The eye with a glowing iris (cartoon_eye), in layers: on the skin where a ray from
    `head` towards `out` leaves it, a coloured iris (material `iris`), a dark pupil, a big and a small catch light, and a bold lid line
    over the top, thickest towards the outer corner (docs/art-style.md, faces). size = (half width,
    half height). `slant` (degrees) tips the eye so its inner corner sits lower: an angry eye
    (Magmaw's); `stand` is how far it stands out (1: as cartoon_eye's `bulge` of 0.42). Returns the parts, labelled "<Left|Right> eye" in group "Eyes"."""
    loc, nrm = surface(bvh, head, out)
    rot = frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    e = {"label": f"{side(s)} eye", "group": "Eyes", "smooth": True}
    sx_, sy_ = size
    lateral, upward = _eye_frame(nrm, s)
    if slant:
        a = math.radians(slant)
        lateral, upward = (lateral * math.cos(a) + upward * math.sin(a)).normalized(), \
            (upward * math.cos(a) - lateral * math.sin(a)).normalized()
        x_axis = lateral * s
        rot = Matrix((x_axis, upward, x_axis.cross(upward).normalized())).transposed()
    depth = sx_ * 0.45 * stand
    centre = loc - nrm * (sink * stand)

    def on_iris(a: float, b: float, lift: float) -> Vector:
        """A point on the iris's front, a and b shares of its half width and height."""
        h = depth * math.sqrt(max(0.0, 1.0 - a * a - b * b))
        return centre + lateral * (a * sx_) + upward * (b * sy_) + nrm * (h + lift)

    parts = [part(f"Iris{tag}{s}", ellipsoid(centre, Vector((sx_, sy_, depth)), (24, 12), rot), mats[iris], **e)]
    pd = sx_ * 0.3  # deep enough that the pupil's back sits well inside the head (no hidden face on the skin)
    parts.append(part(f"Pupil{tag}{s}", ellipsoid(on_iris(0.0, -0.05, 0.0018 - pd), Vector((sx_ * 0.56, sy_ * 0.62, pd)), (20, 10), rot),
                      mats[pupil], **e))
    g1, g2 = sx_ * 0.27, sx_ * 0.12
    parts.append(part(f"Glint{tag}{s}", ellipsoid(on_iris(0.3, 0.38, 0.003 - g1 * 0.6), Vector((g1, g1, g1 * 0.6)), (12, 6), rot),
                      mats[glint], **e))
    parts.append(part(f"Glint2{tag}{s}", ellipsoid(on_iris(-0.32, -0.42, 0.003 - g2 * 0.6), Vector((g2, g2, g2 * 0.6)), (8, 4), rot),
                      mats[glint], **e))
    line, radii = [], []
    for i in range(9):
        a = math.radians(160 - 140 * i / 8)
        outer = 0.5 + 0.5 * math.cos(a)
        hit, hn = surface(bvh, head, loc + (lateral * math.cos(a) * sx_ * 1.02 + upward * math.sin(a) * sy_ * 1.02) - Vector(head))
        line.append(hit + hn * 0.003)
        radii.append(lid_width * (0.6 + 0.8 * outer))
    parts.append(part(f"Lid{tag}{s}", tube(line, radii, 8), mats[lid], **e))
    return parts


def curve_on(bvh: BVHTree, inside, dirs: list, lift: float = 0.002) -> list:
    """Points on the skin along rays from `inside` (a smile, a brow, a stripe), lifted off it."""
    out = []
    for d in dirs:
        hit, n = surface(bvh, inside, d)
        out.append(hit + n * lift)
    return out


def open_smile(bvh: BVHTree, inside, out, mats: dict, width: float, height: float, mouth: str = "M_Mouth",
               tongue_mat: str = "M_Tongue", lip: str = "M_Dark", lip_width: float = 0.0045, curl: float = 0.35) -> list:
    """A wide happy open mouth (a "D" lying on its back) where a ray from `inside` towards `out`
    leaves the skin: a dark opening `width` by `height` (half sizes) set into the skin, a tongue in
    its lower half, and a lip line along its top that curls up past each corner by `curl` of the
    height. Every piece is placed by its own ray, so it sits on the skin however the face curves.
    Returns the parts, labelled "Mouth"."""
    loc, nrm = surface(bvh, inside, out)
    lateral = Vector((1, 0, 0)) - nrm * nrm.x
    lateral.normalize()
    up = nrm.cross(lateral).normalized() if nrm.cross(lateral).z > 0 else -nrm.cross(lateral).normalized()
    rot = frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    m = {"label": "Mouth", "smooth": True}
    inside = Vector(inside)
    c, cn = surface(bvh, inside, loc - up * height * 0.35 - inside)
    parts = [part("Mouth", ellipsoid(c - cn * height * 0.45, Vector((width, height, height * 0.6)), (20, 10), rot), mats[mouth], **m)]
    t, tn = surface(bvh, inside, loc - up * height * 0.75 - inside)
    # the tongue stands a little proud of the opening (its front 0.25 height out, the opening's 0.15): never level with it
    parts.append(part("Tongue", ellipsoid(t - tn * height * 0.2, Vector((width * 0.55, height * 0.4, height * 0.45)), (14, 7), rot),
                      mats[tongue_mat], **m))
    line, radii = [], []
    for i in range(25):
        a = -1.15 + 2.3 * i / 24
        target = loc + lateral * (a * width) + up * (height * 0.25 + curl * height * max(0.0, abs(a) - 0.45) ** 2 * 3.3)
        hit, hn = surface(bvh, inside, target - inside)
        line.append(hit)  # centred on the skin: the line's sides cross it steeply, never grazing it (z-fighting)
        radii.append(lip_width * (0.45 + 0.55 * math.sin(math.pi * (i + 1) / 26) ** 0.6))
    parts.append(part("Smile", tube(line, radii, 8), mats[lip], **m))
    return parts


def on_skin(bvh: BVHTree, inside, bm: bmesh.types.BMesh, facing, front: float = 0.004, back: float = -0.008) -> None:
    """Lays a thin shape (a flattened ellipsoid: a mouth, a patch) onto the skin, like a decal: each
    corner is moved to where a ray from `inside` through it leaves the skin, its front half (the side
    towards `facing`) `front` metres out and its back half `back` (negative: under the skin). A plain
    shape on a round jaw bulges off it; this one hugs it, clear of the skin (z-fighting is 1 mm)."""
    inside, facing = Vector(inside), Vector(facing).normalized()
    centre = sum((v.co for v in bm.verts), Vector()) / max(1, len(bm.verts))
    for v in bm.verts:
        hit, hn = surface(bvh, inside, v.co - inside)
        v.co = hit + hn * (front if (v.co - centre).dot(facing) >= 0 else back)


def toothy_mouth(bvh: BVHTree, inside, out, mats: dict, width: float, height: float, teeth: tuple = (6, 5),
                 tooth: tuple = (0.06, 0.022), mouth: str = "M_Mouth", tooth_mat: str = "M_Tooth",
                 lower: tuple | None = None, jut: float = 0.12) -> list:
    """A big open grin full of pointed teeth (Magmaw's) where a ray from `inside` towards `out` leaves
    the skin: a dark (or glowing) opening `width` by `height` (half sizes) set into the skin, a row of
    teeth[0] cones hanging from its top edge and teeth[1] standing on its bottom edge, each tooth
    (length, radius) and the middle ones longest; `lower` (length, radius) gives the bottom row its own
    size (Magmaw's big lower fangs); `jut` tips the teeth out of the face (0: along the skin; a
    round jaw wants more, or the lower teeth run down the chin). Every tooth is placed by its own ray, its root sunk
    into the lip, so none floats. Returns the parts, labelled "Mouth"."""
    loc, nrm = surface(bvh, inside, out)
    rot = frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    lateral, up = rot.col[0].normalized(), rot.col[1].normalized()
    inside = Vector(inside)
    m = {"label": "Mouth", "smooth": True}
    opening = ellipsoid(loc, Vector((width, height, 0.01)), (28, 12), rot)
    on_skin(bvh, inside, opening, nrm, front=0.005, back=-0.004)
    parts = [part("Mouth", opening, mats[mouth], **m)]
    bms = []
    for row, count in ((1, teeth[0]), (-1, teeth[1])):
        for i in range(count):
            a = -0.82 + 1.64 * (i + 0.5) / count
            rim = math.sqrt(max(0.0, 1.0 - a * a))  # the lip's edge on the ellipse
            target = loc + lateral * (a * width) + up * (row * height * rim * 0.92)
            hit, hn = surface(bvh, inside, target - inside)
            size = lower if (row < 0 and lower is not None) else tooth
            length = size[0] * (0.7 + 0.3 * rim)
            direction = (-up * row * 1.0 + hn * jut + lateral * (a * 0.15)).normalized()
            bms.append(cone(hit - hn * size[1] * 0.6 - direction * length * 0.18, direction, length, size[1], 6))
    tb = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("t")
        b.to_mesh(me)
        b.free()
        tb.from_mesh(me)
        bpy.data.meshes.remove(me)
    parts.append(part("Teeth", tb, mats[tooth_mat], label="Mouth"))
    return parts


def fang(base: Vector, direction: Vector, across: Vector, length: float, radius: float,
         flat: float = 0.45) -> bmesh.types.BMesh:
    """A flat triangle tooth: a pyramid on a base `radius` wide across `across` and `flat` of that
    deep, its tip `length` along `direction`: from the front it reads as a bold triangle."""
    d = Vector(direction).normalized()
    a = (Vector(across) - d * Vector(across).dot(d)).normalized()
    b = d.cross(a).normalized()
    bm = bmesh.new()
    base = Vector(base)
    ring = [bm.verts.new(base + a * x * radius + b * y * radius * flat) for x, y in ((1, 0), (0, 1), (-1, 0), (0, -1))]
    tip = bm.verts.new(base + d * length)
    bm.faces.new(list(reversed(ring)))
    for i in range(4):
        bm.faces.new((ring[i], ring[(i + 1) % 4], tip))
    return bm


RIM_SPREAD = 0.04  # how far apart (m, in depth) the rim rays of a carved laughing_mouth may land


def laughing_mouth(bvh: BVHTree, inside, out, mats: dict, width: float, height: float, teeth: tuple = (4, 3),
                   tooth: tuple = (0.09, 0.05), tusk: tuple | None = (0.2, 0.06), jut: float = 0.5,
                   mouth: str = "M_Mouth", throat: str = "M_Throat", lip: str = "M_Lip", tooth_mat: str = "M_Tooth",
                   lip_width: float = 0.014, carved: bool = False) -> list:
    """A wide open laughing mouth (Magmaw's card) where a ray from `inside` towards `out` leaves the
    skin: a dark opening `width` by `height` (half sizes) with a smaller glowing `throat` in it, so
    it reads as sunk into the head; a lip tube round its rim that follows the face; a few big flat
    triangle teeth (k.fang) with gaps between them, teeth[0] on the top jaw and teeth[1] on the
    bottom; and two big tusks (length, radius) standing at the bottom corners. Thin, close teeth read
    as a grille. Without `carved` the palette needs `mouth` and `throat`. carved=True: the opening is
    a real hollow in the sculpt (k.hollow, painted from the body's masks), so there are no opening and
    throat parts; then `inside` is the hollow's centre, `out` the way the mouth faces, width and height
    the opening's half sizes, and the lip and teeth are found by rays coming in from the front; the
    build stops when those land more than RIM_SPREAD apart in depth (not all on the rim). Returns the parts, labelled "Mouth" (put
    them on attach_parts' "skin")."""
    inside = Vector(inside)
    if carved:
        loc, nrm = inside, Vector(out).normalized()
    else:
        loc, nrm = surface(bvh, inside, out)
    rot = frame_to(nrm, Vector((0, 0, 0))).to_3x3()
    lateral, up = rot.col[0].normalized(), rot.col[1].normalized()

    depths: list = []  # carved: how deep each rim ray landed, to check they all found the rim

    def at(p: Vector) -> tuple:
        """The skin at a point of the mouth's outline: from the front (carved) or from inside."""
        if carved:
            hit, hn, _, _ = bvh.ray_cast(p + nrm * 0.6, -nrm)
            if hit is None:
                raise RuntimeError(f"laughing_mouth: no skin in front of {tuple(p)}")
            depths.append((hit - loc).dot(nrm))
            return hit, hn
        return surface(bvh, inside, p - inside)

    m = {"label": "Mouth", "smooth": True}
    parts = []
    if not carved:
        opening = ellipsoid(loc, Vector((width, height, 0.01)), (32, 14), rot)
        on_skin(bvh, inside, opening, nrm, front=0.004, back=-0.004)
        glow = ellipsoid(loc, Vector((width * 0.62, height * 0.55, 0.01)), (24, 10), rot)
        on_skin(bvh, inside, glow, nrm, front=0.0065, back=-0.006)
        parts += [part("Mouth", opening, mats[mouth], **m), part("Throat", glow, mats[throat], **m)]
    line = []
    for i in range(41):
        t = 2 * math.pi * i / 40
        hit, hn = at(loc + lateral * (math.cos(t) * width * 1.04) + up * (math.sin(t) * height * 1.06))
        line.append(hit + hn * 0.002)
    parts.append(part("Lip", tube(line, [lip_width] * len(line), 8), mats[lip], **m))
    bms = []

    def place(a: float, row: int, length: float, radius: float, lean: float) -> None:
        rim = math.sqrt(max(0.0, 1.0 - a * a))
        hit, hn = at(loc + lateral * (a * width) + up * (row * height * rim * (1.05 if carved else 0.9)))
        direction = (-up * row + hn * jut + lateral * lean).normalized()
        bms.append(fang(hit - hn * radius * 0.3 - direction * length * 0.15, direction, lateral, length, radius))

    for row, count, spread in ((1, teeth[0], 0.75), (-1, teeth[1], 0.5)):  # the bottom row clear of the tusks
        for i in range(count):
            a = spread * (-1.0 + 2.0 * (i + 0.5) / count)
            place(a, row, tooth[0] * (0.8 + 0.2 * math.cos(a * 2)), tooth[1], 0.0)
    if tusk is not None:
        for a in (-0.78, 0.78):
            place(a, -1, tusk[0], tusk[1], a * 0.35)
    if depths and max(depths) - min(depths) > RIM_SPREAD:
        raise RuntimeError(f"laughing_mouth: the lip and teeth landed {min(depths):.3f} to {max(depths):.3f} m "
                           "deep, not on one rim: width and height must match the carved opening")
    tb = bmesh.new()
    for b in bms:
        me = bpy.data.meshes.new("t")
        b.to_mesh(me)
        b.free()
        tb.from_mesh(me)
        bpy.data.meshes.remove(me)
    parts.append(part("Teeth", tb, mats[tooth_mat], label="Mouth"))
    return parts


GROUND_SKIN_TOLERANCE = 0.002  # how far skin may stay under the ground after ground_soles (m)


def ground_soles(rig: bpy.types.Object, body: bpy.types.Object, clips: list, legs: list, tolerance: float = 0.0005,
                 margin: float = 0.002,
                 near: float = 0.12, loops: tuple = ("idle", "walk")) -> dict:
    """No skin below the ground: run after plant_feet and lift_feet, which hold and lift the foot
    bones; a sole's skin can still dip when the hips sink (a heel or a paw's back partly weighted to
    the shin or forearm, a wide sole rolling, an elbow folding down in a slam). In each clip and
    frame this poses the skinned body, finds each leg's lowest point (the skin within `near` metres
    of the ground at rest, nearest that leg's foot) and, where it is more than `tolerance` below the ground, raises that foot by
    the dip and `margin` (the game's skin, four weights a vertex, sits a few mm lower than Blender's),
    its leg bent to reach (_reach). Returns {clip: the most a foot was raised, metres}.
    Raises, as plant_feet does, when a raised foot is out of reach or a loop no longer meets itself,
    and when skin still sits more than GROUND_SKIN_TOLERANCE under the ground after the raises."""
    scene = bpy.context.scene
    bones = rig.pose.bones
    world = body.matrix_world
    feet = [Vector(bones[leg[2]].bone.tail_local.xy) for leg in legs]
    soles: dict = {leg: [] for leg in legs}
    for v in body.data.vertices:
        co = world @ v.co
        if co.z < near:
            d = [(co.xy - f).length for f in feet]
            soles[legs[d.index(min(d))]].append(v.index)
    active = rig.animation_data.action
    raised = {}
    for name in clips:
        act = bpy.data.actions[name]
        rig.animation_data.action = act
        f0, f1 = (int(x) for x in act.frame_range)
        most = 0.0
        for f in range(f0, f1 + 1):
            for again in range(8):  # once more: a raised foot moves its neighbours' skin a little; more only where it would fail
                scene.frame_set(f)
                ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
                me = ev.to_mesh()
                dips = {leg: -min(((world @ me.vertices[i].co).z for i in idx), default=0.0) for leg, idx in soles.items()}
                ev.to_mesh_clear()
                worst = [(leg, d) for leg, d in dips.items() if d > tolerance]
                if not worst or (again > 1 and max(dips.values()) <= GROUND_SKIN_TOLERANCE):
                    break
                for leg, dip in worst:
                    most = max(most, dip)
                    foot = bones[leg[2]]
                    missed = _reach(bones[leg[0]], bones[leg[1]], foot, bones[leg[1]].tail + Vector((0.0, 0.0, dip + margin)),
                                    foot.matrix.to_quaternion())
                    if missed > REACH_TOLERANCE:
                        raise RuntimeError(f"ground_soles: in '{name}' frame {f} {leg[2]} sits {missed:.3f} m out of its leg's reach")
                    for b in leg:
                        bones[b].keyframe_insert("rotation_quaternion", frame=f, group=b)
                        bones[b].keyframe_insert("location", frame=f, group=b)
            scene.frame_set(f)  # what is left after the raises must clear the ground too
            ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
            me = ev.to_mesh()
            left = -min(((world @ me.vertices[i].co).z for idx in soles.values() for i in idx), default=0.0)
            ev.to_mesh_clear()
            if left > GROUND_SKIN_TOLERANCE:
                raise RuntimeError(f"ground_soles: in '{name}' frame {f} skin stays {left:.3f} m under the ground")
        raised[name] = round(most, 4)
        if name in loops:
            seam = _seam(rig, act, [b for leg in legs for b in leg], f0, f1)
            if seam > SEAM_TOLERANCE:
                raise RuntimeError(f"ground_soles: loop '{name}' legs differ by {seam:.4f} rad at the seam")
    rig.animation_data.action = active
    scene.frame_set(0)
    return raised
