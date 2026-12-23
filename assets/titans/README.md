# Titan models: knobs and part maps

Each titan's model is `<id>.glb`, made by its build script, `scripts/titans/blender/build_<id>.py`. Godot takes its
baked pictures out next to it (`<id>_<id>-colour.jpg`, `-normal.jpg`, `-glow.jpg`). `look/` holds the shaders, pictures
and field props of the toon look, `compare/` the plain block-outs for the titan showcase.

Bubbo, Blazehound, Drageen and Diamondknite have two more files, made by the same script: shape knobs and a part map.
The game does not read them; they are for changing a titan's shape without editing its script, and for tools that need
to know which part of the titan a point belongs to. The GLB and how the game loads it are the same with or without them.

## `<id>.knobs.json`: the shape knobs
```
{"version": 1, "titan": "bubbo", "knobs": [
  {"name": "side_fin_size", "label": "Side fin size", "part": "Side fins",
   "min": 0.19, "max": 0.31, "default": 0.25, "unit": "m"}, ...]}
```
- 4 to 8 knobs for each titan. Each is a real number of the build (`unit` "m": a length in metres) or a factor on a
  group of them (`unit` "x", default 1.0). `default` is the number the committed model is made with, so a build with
  no overrides makes that model.
- `part` is a part name or group in the part map.
- The list lives in one place, the script's `KNOBS`; this file is what `--knobs-out` writes from it (a test compares
  them).
- The model stays sound at both ends of every range (every bone and clip kept, under 25k triangles and 6 MB, and the
  part moves at least 5 mm between them). Check: `python3 tests/titans/titan_shapes.py extremes` (needs Blender). Knobs are
  tested one at a time: when a mix of them hides a part (a small blob sinks into a big one), the build stops with
  `KNOB ERROR` and exit 2 instead.
- These two files sit under `res://`, so a game export without an exclude filter packs them too (about 1.6 MB, never
  loaded): to leave them out, add `assets/titans/*.parts.json` and `assets/titans/*.knobs.json` to `exclude_filter` in
  `export_presets.cfg`.

## Rebuilding with changed knobs
```
blender -b --factory-startup --python-exit-code 1 -P scripts/titans/blender/build_<id>.py -- \
    --out <scratch>/<id>.glb --overrides <changes>.json [--parts-out <scratch>/<id>.parts.json]
```
- `<changes>.json` is `{"side_fin_size": 0.3}`; knobs left out keep their default; an empty file changes nothing.
- An unknown name, a value that is not a number, a value outside the knob's `min`..`max`, or a file that cannot be read
  (missing, not JSON, not UTF-8, a number longer than Python reads, nested too deep) is refused, never clamped:
  the build prints `KNOB ERROR: <why, in plain words>` and exits with code 2 before it makes anything.
- It prints `triangles: <n>` and an `@@JSON@@{...}` line (bytes, triangles, bones, clips, the knob values used). It
  writes only where it is told (`--out`, `--parts-out`; the `.blend` and baked pictures go to `--blend-dir`, or to a
  temporary folder removed when the build ends: pass `--blend-dir` to keep the `.blend`). A build takes 15 to 30 s on a
  desktop PC (about 13 s with `--texture-size 512`, for a quick look).
- The same input twice gives the same model; the GLB bytes can still differ in the order the exporter writes the
  triangles and in float noise in the normals and tangents (Blender's glTF exporter), never in positions, UVs, bone
  weights, clips or pictures.

## `<id>.parts.json`: the part map
```
{"version": 1, "titan": "bubbo", "space": "...",
 "parts": [{"id": 0, "name": "Body", "group": "Body", "kind": "soft", "materials": ["M_Body"], "vertices": 2349},
           {"id": 6, "name": "Left eye", "group": "Eyes", "kind": "hard", "materials": [...], "vertices": 732}, ...],
 "vertices": [[x_mm, y_mm, z_mm, part id], ...],
 "texture": {"image": "bubbo-colour", "triangles": [[u0, v0, u1, v1, u2, v2, part id], ...]}}
```
- Space: glTF model space (the GLB's own, also Godot's): +Y up, the titan faces +Z, its own left is +X. Vertices are
  in millimetres, at rest.
- A point on the model: the part of its nearest vertex. A pixel of the body texture: the part of the triangle that
  holds its UV (UVs in 1/10000 of the image, 0,0 at its top left).
- `kind` "soft": a region of the sculpted body (the body texture paints it); "hard": a separate piece with flat
  colours (`materials`). `group` joins parts a knob changes together ("Left fin" and "Right fin" are "Side fins").
- Made during the build: each body vertex takes the part of the sculpt blob it lies deepest inside (or, outside every
  blob, the one whose surface is nearest; blobs are labelled in the script with `k.labelled`; unlabelled blobs are "Body"), each hard part its label from
  `k.part(..., label=...)`. Every vertex of the build has a part; the test allows at most 0.5% of the GLB's vertices
  to have no part-map vertex within 2 mm, so a tool should still treat "nothing near" as "Body".
- Rewrite both files after changing a build script: run it with `--parts-out assets/titans/<id>.parts.json
  --knobs-out assets/titans/<id>.knobs.json`. `tests/check.sh` fails when they no longer match the script.
