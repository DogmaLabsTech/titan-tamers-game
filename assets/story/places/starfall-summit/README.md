# Starfall Summit (place id `starfall-summit`)

Starfall Summit's own look, built with the world kit (`docs/world-kit.md`).
`place.gd` holds the kit keys; every model it names lies in this folder, next to its `.import` file.

| Models | What | Made by |
|---|---|---|
| `gap-shop`, `star-dome`, `cloud-inn`, `ranger-post` | the four buildings' outsides (the rooms stay the shared ones) | `blender/summit_buildings.py` |
| `summit-arch`, `gap-cairn`, `star-lookout`, `cloudtop-ruins`, `trail-shelter`, `garden-loop` | the landmarks | `blender/summit_landmarks.py` |
| `cloud-sea-*`, `town-ground`, `wild-ground` | the cloud sea past the edges (with starlit glints over it); flat ground details (the glowing star mosaic, the grassy bank past the fences, puddles with stars in them, flowers, rhododendron petal drifts, the spring's stones) | `blender/summit_landmarks.py` |
| `trail`, `meadow-town`, `meadow-wild` | the stony, rooty trail over the kit's plain strip; heather, oat grass, ferns, berries, flowers and flat stones over the lawns and balds, one model each | `blender/summit_meadow.py` |
| `cloud-bank` | a low bank of cloud, only for the fight stage's far side | `blender/summit_meadow.py` |
| `fog-drift`, `star-sparks` | landmarks that turn slowly ("spin"): low wisps of fog round the edges and over the balds, star glints in the air | `blender/summit_landmarks.py` |
| props (`lantern-post`, `stone-lantern`, `log-bench`, `cairn`, `rail-fence`, six rhododendrons (`rhodo-dome`, `rhodo-catawba`, `rhodo-blush`, `rhodo-thicket`, `rhodo-old`, `rhodo-sprig`), `bloom-tub`, `bee-hives`, `hiker-packs`, `star-picnic`, `kite-post`, `notice-board`, ...), trees (`fir-slim`, `fir-full`, `fir-young`, `fir-flagged`), hats (`beanie`, `felt-hat`, `hood`, `climb-helmet`, `bobble-hat`) | everything small | `blender/summit_props.py` |

## Rebuilding

Each builder's header gives its command (headless Blender, `blender -b --factory-startup ...`, with `--only` for a
few models); `blender/summit_kit.py` is their shared helper (Starfall Summit's colours, the buildings' contracts, logs, stars,
lanterns, windows) over `scripts/story/blender/hearth_kit.py`. Each builder fails when a model is over its triangle
budget, outside its footprint or floating. After a rebuild run `blender/imports.sh`: it gives every model's `.import`
file Starfall Summit's import script, `summit_import.gd`, and imports. That script does all the town pieces' import does
(`scripts/story/piece_import.gd`: vertex colours, Glow, Beam, Glass) and then: the fog's Glass is a thin mist,
the fog, the sparks, the cloud sea and everything flat on the ground (ground details, trail, boardwalk, meadow) cast
no shadow (each shadow draws all their triangles again), and the cloud sea takes no ambient light, only the sun's and moon's let through
softly (white by day, dark at night). Its lists name the models by file. The stars' cold glow needs no import
step: their Glow surfaces are star blue (`STARGLOW` in `summit_kit.py`), and the night light glows each surface its
own strong colour (docs/world-kit.md, "Light at night"); the lanterns' amber glass glows warm. Small glow
surfaces (up to 1.3 m across) get the night light's pool on the ground, in their own colour: so amber pools
lie under the lanterns and cold blue ones in the star yard, under the star stones, the telescopes and the
armillary. That is on purpose: the star yard lies in starlight at night.

`tests/story/test_summit_town.gd` checks the models' budgets and colours, the buildings' doors and clear fronts, that
nothing floats, that the cloud sea stays low and outside the hedges, the hats, the edge, the fight stage, Starfall Summit's
own look (cool light, its benches and lanterns, mixed rhododendrons, cairns, flagged spruce, drifting fog)
and its night (starlight, sparks, the dark cloud sea); `tests/story/test_summit_meadow.gd` the green and gold ground, the
trail over the strip, the meadow's plants off the paths, the rhododendron drifts, the bank and what casts no shadow;
`tests/game/test_place_roads.gd` the layout (paths, door steps, homes and grass kept clear), and
`tests/story/test_place_walk_starfall_summit.gd` and `test_place_visit_starfall_summit.gd` walking and visiting it.
