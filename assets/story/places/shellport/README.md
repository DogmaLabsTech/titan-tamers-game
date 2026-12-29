# Shellport (place id `shellport`)

Shellport's own look, built with the world kit (`docs/world-kit.md`).
`place.gd` holds the kit keys; everything it names lives in this folder.

| Folder | What | Made by |
|---|---|---|
| `buildings/` | Mill Gym, River Shop, River Inn, Clinic (with a furnished room inside each, `blender/rooms.py`, seen when the building is cut away over the tamer; the rooms one enters stay the shared ones), each with its baked shade (`-light.png`) and lamplight (`-night.png`) | `blender/build_houses.py` |
| `landmarks/` | covered bridge and its roof (a landmark of its own that fades), mill wheel, millrace, bandstand, market, town walls and banks, the trail arch and the rope bridge (landmarks of their own that fade over the tamer), town dressing (lanterns, signs, bunting), Main Street's boardwalk, blockhouse, trestle and its deck (a landmark of its own that fades; its legs always stand), gorge cliffs and falls, gorge dressing, gorge scenes (the fishing dock and rowboat, the step under the falls' pool), the old mill's ruins, the swimming hole (rope swing, beaver lodge), the spring brook and its footbridge, mist and the gorge's night light, the Tide River's paper lanterns, lantern strings and night light, the Tide River's gravel shores, valley | `blender/build_landmarks.py`; the covered bridge, its roof and the bandstand: `blender/build_house_marks.py` |
| `landmarks/bank-plants.glb`, `landmarks/valley-forest.glb` | thickets no one walks among: many plants in a few meshes, which cast no shadow | `blender/build_plants.py` |
| `props/` | benches, canoes, rowboats, crates, millstone, palisade, stepping stones, heron, river rocks, driftwood, mossy boulders, a mushroom stump, a hollow log, trilliums, lily pads, trail markers and lantern posts, foxfire, a creel, hats for the townspeople... and `block.glb` (an empty marker: the blocking box of a post drawn inside a landmark) | `blender/build_props.py` |
| `plants/` | sycamore (upright and leaning), river birch, hemlock (and a young one), rhododendron, laurel, fern, cattails, meadow flowers, long grass | `blender/build_plants.py` |
| `marks/` | ground pictures: gravel (the gorge trail), plank walks, puddles, drain grate, shoals | `blender/build_textures.py` |
| `paint/` | the painted sheets every model is drawn with, and `falls.png`, the streaks and lace of the falls and all white water: `trim.png` (grain, boards, shingles, stone, blocks, leaves, bark; greys that the vertex colours tint) and `plants.png` (leaf sprays, blossom, bark) | `blender/build_paint.py` |

## Rebuilding

The four buildings are made as every town's are: from `scripts/story/blender/house_kit.py` and the
painted sheets all towns share, with `scripts/story/house_import.gd` as their import script. The covered bridge, its roof and the bandstand
are built from the same parts (`blender/build_house_marks.py`, import script `shell_mark_import.gd`: the houses' import and a
shadow from the coarse copy). What follows is about the rest.

Each builder's header gives its command (headless Blender, `blender -b --factory-startup ...`); `blender/shell_kit.py` is
their shared helper (shapes in Godot's axes, vertex colours, where each part lies on the trim sheet, export), and
`blender/paint_kit.py` the brushes of the two picture builders. `shell_kit.lay` picks a part's band by its colour and shape
(`stuff`, `band_for`); a builder overrides it with `m.paint = "shingle"` and back with `m.paint = ""`. After a rebuild:

1. `godot --headless --path . --audio-driver Dummy --import`
2. A new model's `.import` file needs its import script (then touch the `.glb` and import again: a model imported
   without it draws white): `shell_piece_import.gd` for props (the trim sheet), `shell_import.gd` for
   landmarks (the same, and their shadow, light and water), `shell_plant_import.gd` for plants and the two thickets.

`shell_import.gd` does what `shell_piece_import.gd` does, then gives a landmark a cheap shadow: the builder adds a coarse copy
named `...ShadowCaster` that only casts the shadow, and the detailed meshes cast none. At full detail the landmarks'
shadows alone took 88k of a view's 132k triangle budget.

The plants are bent limbs with leaf cards on puffs round a dark heart (`Plant.crown` in `build_plants.py`), drawn with the
shared `look_leaves.gdshader`, so they sway and take the day's shade; the vertex red says how much sun a leaf gets.
The falls and all white water (`Model.foam`) are meshes of their own with `falls.gdshader`. Rocks are `Model.boulder` (worn,
with broken faces, one picture over the whole rock, moss with a ragged edge). Long landmarks are cut
into stretches (`parts` and `stretches` at the end of `build_landmarks.py`; a face that reaches far over a cut is cut too), so a view draws only
those it sees; the forest beside the town and the gorge is parted the same way (`FOREST_CUT` in `build_plants.py`). `place.gd`'s `cuts` do it for the
props and trees, and its `no_shadow` names the small ones that cast none. The mist is the kit's third material, `Glass` (see-through, so it casts no shadow),
its vertex alpha fading each band out at its sides and ends (`Model.mist` in `shell_kit.py`).

`tests/story/test_place_shellport.gd` checks the models' budgets, the shadow copies, the buildings against their
footprints and doors, that nothing floats, that every model is painted, that the falls run, that the covered bridge's roof fades at the start and comes back (and the trail arch and the rope bridge over the trail), that the
gorge is full (its props, scenes, tree kinds), the own tune, the fight stage's own models, the mist, that the shade is
not navy, that the night's light fades out and every floating lantern stands in it, the brook's water, that ground marks
never lie on each other, that doors, paths and people stand clear, the signpost, a trainer, and old saves.

Budget, as measured (the check's Compatibility renderer, 1920x1080, the worst of all runs; the cap is 245 draw calls
and 132k triangles): street 174 / 98.2k, gym 187 / 106.9k, wild 212 / 111.4k, market (6, -9) 229 / 117.3k, the falls
126 / 91.5k. The two views through the trail gate are the nearest to the cap: (0, -17) 231 / 128.8k and (0, -13) 239 /
129.2k at noon, up to 98 % of it (a usual run is 89 to 96 %). A wandering titan adds up to 5 draw calls and 11k
triangles, so several heavy ones in the gate at once could still pass the cap: add nothing there without taking
something out.

## Good to know before you change it

- **The covered bridge's roof** is its own landmark (`covered-bridge-roof.glb`, everything above 2.6 m) with a box
  over the tamer's head: Story Mode's camera looks over it at the town's start, and it fades as a house roof does.
- **Main Street** is a cedar boardwalk (a landmark lying flush on the ground) over the kit's cobble, and the cross paths
  are rounded river cobble, loose stones at their edges and no kerb (gravel looks plain beige from the game
  camera, and grey stones look like Starfall Summit's).
- **Music:** no `music` key: Shellport's own tunes (`river`, `river_wild`, `river_room`) come from the shared
  per-place table (`StoryMusic.PLACE_TUNES`); a key here would hide them.
- **Footsteps** on the boardwalk sound as the cobble under it (the kit's step sound is one per place, for all its paths).
- **Night** is the river's: everything on the water is `Beam` light (gone by day, fading out by vertex alpha, no haze:
  `shell_import.gd`). `gorge-mist.glb` holds the gorge's (a teal glow along the river and the brook, low blue mist, moon
  glints, fireflies, a soft moonbeam on the falls' pool), `river-night.glb` the Tide River's and the millrace's. Paper lanterns
  float in their warm rings and streaks (`TIDE_LANTERNS`, `RACE_LANTERNS`, `GORGE_LANTERNS` in `build_landmarks.py`), lantern
  strings hang over Main Street (`STRINGS`; `place.gd` has their blocking posts), and foxfire (the woods' glowing mushrooms, a
  prop) lights old wood teal. The lanterns are in the landmarks (the gorge's in
  `spring-brook.glb`), not props: as props they cost 20 more draw calls.
- **Shade:** the light's `ambient` takes blue out on purpose (it holds all day: more red turns the dusk orange): the day's own ambient light is blue, and a blue tint over it turned
  the cobbles navy in every shadow.
- **The spring brook** (`spring-brook.glb`) is scenery: shallow water the tamer may wade (the kit's rivers block). Its water
  is a mesh of its own with `brook.gdshader`, its flow in the vertex colours (the glTF exporter drops the alpha of a mesh
  whose other materials have none).

- **The gorge's cliffs** (`_cliff`, `_buttress`) wear a painted picture of their own, sandstone with the moss of its ledges
  (`scripts/story/blender/build_stone_paint.py`; `ROCKS` in `shell_import.gd`), and not the trim sheet.
- **Hedges:** none are drawn (`"edge": "none"`), but the kit's boxes for them still block: the stone walls, the river wall,
  the rhododendron banks and the gorge's cliffs stand where they would.
- **The trail** (`wild_path`) ends under the trestle; its spur to the falls' overlook is gravel marks only. The shared
  walk test walks in straight lines from the trail's last corner to every grass patch, so that corner must stand in the
  open middle of the gorge.
- **The shoals:** the gorge river stops between z -41.1 and -34.6 (its blocking reaches 2.15 m past the north end, 1.65 m
  past the south one), leaving a crossing about 2 m wide over the stepping stones, which the test walks; the shoals mark paints the gap as shallow water.
- **The trailhead's fallen log** is the old mill's hollow log (`hollow-log.glb`), not the shared one, which has three times its triangles.
- **The first tree** is one in the shared style: the shared place tests read `trees[0]` as a plain spot.
- **People:** only the named people dress for Shellport (a place-wide look would reach every visitor, and the kit's
  test expects Shellport's others unchanged).
- **The market's** box starts 0.6 m east of Captain Pim (the story's data puts him at the market's west end).
- **The kit's layout test** (`tests/game/test_place_roads.gd`) keeps every blocker 0.35 m from water and others:
  - the gorge's style tree (-16.7,-21.3), the laurel (-5.1,-30.9), and the boulder (-7.4,-25.3) stand that far
    off the gorge river and the falls pool;
  - the falls pool stands at (-8,-52.85), just inside the wild area's edge;
  - the waterwheel pit's box ends at x -9.45, at the west edge of the gym door's step;
  - the box of the lantern by the race (0.4 m) sits 0.1 m east of it, clear of the race wall and the barrel;
  - the wheel, the race and the four trestle footings in the river are marked `against` (the kit's key: built against the
    gym's wall, holding or standing in the water).
- **Town trees** stand at the corners: a tree of the place's own does not fade when it hides
  the tamer, so no crown may lie over a path on the screen.
- **Signpost:** two arms (Hearthfield 10, Fernwick 58) over the kit's own signpost; the kit draws its post and label.
- **Fight stage:** its own sycamores, hemlocks and birch, river rocks, a mossy boulder, a trail marker, a lantern, a
  mushroom stump, trilliums and ferns stand round the field (`scripts/battle/fight_places.gd`); the weather stays
  "bubbles" (there is no "mist").
- **What the kit cannot do:** tints on trees, moving props (wheel, bunting, heron, the rope swing), chimney
  smoke for own buildings, a per-path ground material, music volume, particles (so there is no spray, the fireflies
  are still specks and the mist is bands).
