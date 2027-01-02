# The world kit: making a place its own

The island's four other places (Shellport `shellport`, Cinder Hollow `cinder-hollow`, Galecrest `galecrest`, Starfall
Summit `starfall-summit`) are built at run time by `PlaceArea` (`scripts/story/place_area.gd`) from their data in
`PlaceMaps` (`scripts/game/place_maps.gd`). The world kit lets each place look and sound like
a town of its own **by data and its own models alone**: no engine file changes.

Hearthfield (`hearthfield`) is not built this way: it is the Story scene itself (`scenes/story/build_story.gd`), and
these keys do not apply to it.

## Where a place's own data goes

Each place has its own folder and file:

```
assets/story/places/<id>/place.gd      # const PLACE: Dictionary = {...}
assets/story/places/<id>/              # its own models (.glb), in folders of their own if you like
```

(Galecrest's `place.gd` is written by `make_place.gd` from `gale_layout.gd` beside it: change those and run it again.)

`PlaceMaps.of(id)` merges `PLACE` over the place's entry in `PlaceMaps.PLACES`: a key in `place.gd` replaces the same
key there. So a place can also replace its base keys (`houses`, `props`, `trees`, `rocks`, `look`, `edge`, ...) in
its own file without touching `place_maps.gd`. Keep the ids, `origin`, `pool` and `levels` as they are (saves,
fights and the story use them).

Every kit key is optional; a place without it takes the default given below. A made-up place, `zorblax`
(`tests/story/world_kit_demo.gd`), uses every key: a working example of each.

These tests check a place's data:

- `tests/story/test_place_files.gd` checks every `place.gd` (`PlaceKit.problems`): known keys only, also inside each
  part (`PlaceKit.INNER_KEYS`), the keys an entry needs, model, texture and sound files that exist, tunes the game has.
- `tests/game/test_place_roads.gd` checks the layout: nothing that blocks stands on a path, a door step or the wild
  path, or too near another blocker to pass (terrain and landmarks may stand past the hedges). It reads each `block` box
  as the game builds it (its `block_at` and `turn`); a box higher than the tamer's head (a bridge's deck) blocks nothing
  on the ground. Water may touch water (a river's stretches, the pond it runs into).
- `tests/story/test_world_kit.gd` and `tests/story/test_world_kit_more.gd` check the kit itself on `zorblax`, and
  `tests/battle/test_fight_own_props.gd` a fight stage with a place's own model.

Spots are metres from the place's middle (`Vector2(x, z)`: x right, -z north, as everywhere in `PlaceMaps`); the
town is `-16..16` across and along, the wild area north of it reaches `z = -56`, `x = -20..20`. Turns are degrees.
Colours are `Color(r, g, b)` (0..1). A model is a `res://` path to a `.glb`.

## The keys

### `buildings`: the place's own shop, gym, inn and Medical Center

`{building: {...}}` for any of `home` (the inn), `shop`, `medical`, `gym`. Where each stands stays the `houses` key.
The room inside is the shared one; the door outside, the step and walking in and out work as at the shared buildings.

| Field | Default | Meaning |
|---|---|---|
| `model` | the shared building | its own model. **It must hold a mesh named `Door`** (origin on the hinge, swinging into the hall) for the door to open, as the shared buildings do; materials named `Glow` light up at night |
| `footprint` | the shared one | `[width, height, depth]` (m), the box that blocks |
| `door` | the shared one | `[x across from the middle, z of the door's wall]` |
| `door_width` | the shared one | m |
| `scale` | 1 | sizes the model, footprint and door together |
| `sign` | "Inn", "Shop", "Gym" (none for medical) | the words over the door; `""` for none |
| `sign_size` | 64 | font size of the words |
| `sign_model` | none | a sign board model of its own |
| `sign_at` | over the door | `Vector3` from the building's middle, for the words and the sign model |

```gdscript
"buildings": {
	"gym": {"model": "res://assets/story/places/shellport/buildings/gym.glb", "footprint": [8.2, 8.3, 7.95],
			"door": [0.0, 3.575], "door_width": 1.6, "sign": "Water Gym"},
},
```

### `turned_houses`: a house turned any way

`"houses"` stand with their door to the south. A house beside them may be turned: `"turned_houses": [[kind, Vector2 spot, turn], ...]`
(degrees about the up axis; -90 looks west). Its door, step, room and walk out all turn with it. The Titan Daycare in Shellport is one
(`"daycare"`, a building of the game's own in `BuildingList.LATER`, whose room is built when its town opens: `DaycareLife`).

### `landmarks`: structures to look at

`[{...}]`, not enterable. Drawn with the model's own materials (as the buildings); one with a `block` fades when it
hides the tamer (its box is what the camera checks), one without never fades, so keep those low. That is the high
camera. With the low one, which the game opens with, whatever stands between it and the tamer, a landmark with or
without a `block`, gets the soft hole and no cut roof (`scripts/story/clear_view.gd`), and the camera stops at every
`block`. With the high one, fading is a cutaway: what stands higher than 2.2 m over the tamer's feet (a roof, its
shadow too) goes altogether, walls below stay solid but for a soft hole round the tamer (`SeeThrough.CUT_HEIGHT`,
`see_through.gdshaderinc`); a building needs a floor and inside walls worth seeing from above.

| Field | Default | Meaning |
|---|---|---|
| `model` | (needed) | the model |
| `at` | (needed) | `Vector2` |
| `turn` | 0 | degrees |
| `scale` | 1 | |
| `block` | none: walk through | `Vector3` size of the box that blocks |
| `block_at` | centred on the foot, resting on the ground | `Vector3` middle of the box from the foot (turns with it) |
| `against` | false | true: built against a building or another landmark, or standing in the water, on purpose (a waterwheel on a mill's wall, a millrace's walls round its water). The layout test then lets its box touch those; it still keeps it off paths, door steps and the start, and apart from props, trees and rocks. Use it only where the touching is meant |
| `spin` | 0 | degrees a second the model turns about its own y at its pivot (a carousel); its `block` box stays still |
| `backdrop` | true | false: never stands behind a fight here (a ground or path model laid over the area, hills): see below. Hearthfield's pieces (HearthTown) do not read it: name its fight backdrop in `FightPlaces.LOOKS` instead |
| `clock` | false | true: its hands follow the day's time (`ClockHands`, as Hearthfield's clock tower). The hands are meshes named `HourHand<i>` and `MinuteHand<i>`, face `i` looking out along +z turned `i` x 90 degrees, each pointing at twelve at rest (a hand keeps its own size and tilt, and may sit under a turned node; the turn goes on top); a face without hands is skipped. `assets/story/places/hearth/clock-tower.glb` is a working example |

Materials named `Glow` in a landmark glow at night as the buildings' windows do.

A fight in the place shows up to three of its landmarks (`FightPlaces.backdrop_of`). The first stands behind the foe,
scaled to fit **whole in the gap between the two HP bars** (`FightStage.gap_size`; `tests/story/test_fy_common.gd`
measures it at 1366x1024 and 1920x1080); the others behind the camera, for the shots that look back. The fight's look
for the place (`FightPlaces.LOOKS`) names the ones to choose from: `"backdrop": {"wild": [<model paths>], "town":
[<model paths>]}`, nearest to where the fight started first; a low or wide one fills the gap best, a tower ends up thin.
Without it they are picked from all of them, the fight's own side first (not those with `"backdrop": false`), under
16,000 triangles together. Nothing to add in `place.gd`; `tests/story/test_fx_common.gd` checks it.

```gdscript
"landmarks": [{"model": "res://assets/story/places/shellport/landmarks/blockhouse.glb", "at": Vector2(13.5, -30.5),
		"turn": 90.0, "block": Vector3(3.7, 3.0, 3.7)},
		{"model": "res://assets/story/places/cinder-hollow/landmarks/carousel-ride.glb", "at": Vector2(-9.6, -12.3),
		"spin": 18.0}],
```

### `edge`: what stands round the place

Where the edges stand is the same for every place (`PlaceMaps.hedges()`: the town's square and the wild area's sides);
each line always blocks with its box, whatever is drawn. The value is:

| Value | Drawn |
|---|---|
| `"hedge"` (default) | the hedge in the place's `look.leaves` |
| `"rock"` | a wall of big rocks |
| `"none"` | nothing (terrain, landmarks or trees of the place's own show the edge instead) |
| `{model, step, height, toon, vary}` | the place's own model laid along every line, one every `step` m (2), spread evenly to fill it, standing on the ground; the model's length runs along its x and its origin is at its foot (on the ground, the middle of its length). `height` (m) stretches it up to that height (the model's own when left out); `toon` (true) draws it in the toon shading as own props are, false with its own materials; `vary` (false) turns every other piece about and makes each a little higher or lower. Drawn by `ModelRows` (one draw call per mesh of the model); its `Glow` materials glow at night. Without `model` it is a hedge (with a warning) |

```gdscript
"edge": {"model": "res://assets/story/places/cinder-hollow/landmarks/town-wall.glb", "step": 2.0, "height": 1.4},
```

### `props`: the town's small things

The base list's entries stay `[model, Vector2 spot, turn]` with a shared model name (`bench`, `fence`, `lamp-post`,
`flower-bed`, `sign`, `well`: `assets/story/props/`). The kit adds:

- `[model, spot, turn, scale]` and `[model, spot, turn, scale, tint]`;
- a dictionary `{model, at, turn, scale, tint, block, block_at, against}` (fields as for landmarks, `against` too: a
  bridge leg's footing standing in the river; `tint` multiplies the model's colours);
- `model` may be a `res://` path of the place's own.

Shared models untinted are drawn by the shared prop rows (lamps glow at night, the tall ones fade). Own or tinted models
are drawn by `ModelRows`: one MultiMesh per model and tint (and per stretch, with `cuts`), in the toon shading
(see-through materials keep their own; materials named `Glow`, lit windows and lamp glass, keep theirs and glow at night
as the buildings' windows do); they never fade, so keep tall ones off the street's near side. A shared model blocks with
its own box (sized with `scale`); an own model blocks only with `block`.

```gdscript
"props": [["lamp-post", Vector2(2.2, 5.0), 0.0], ["bench", Vector2(4.5, 1.4), 180.0, 1.0, Color(0.6, 0.8, 1.0)],
		{"model": "res://assets/story/places/shellport/props/canoe.glb", "at": Vector2(9.0, 12.0), "turn": 30.0,
		"block": Vector3(3.2, 0.6, 0.9)}],
```

### `trees`: kinds and sizes

Entries are a `Vector2` (the style tree) or `{at, kind, size, turn, block, radius}`:

| Field | Default | Meaning |
|---|---|---|
| `kind` | `"style"` | `"style"` (the art style's tree: fades when it hides the tamer), or, never fading, so keep them off the street's near side: a shared kind `"tree"`, `"tree-pine"`, `"tree-fruit"`, `"bush"`, or a `res://` model of the place's own |
| `size` | style: about 0.8 (varied); others: 1 | |
| `turn` | varied | |
| `block` | true | blocks at its trunk |
| `radius` | 0.9 | the trunk's blocking circle |

Shared kinds and own models are drawn with their own materials (the shared ones sway in the wind), one MultiMesh per
model (and per stretch, with `cuts`).

```gdscript
"trees": [Vector2(-14.2, -4.5), {"at": Vector2(-17.0, -30.0), "kind": "tree-pine", "size": 1.3},
		{"at": Vector2(5.0, -20.0), "kind": "res://assets/story/places/shellport/plants/rhododendron.glb", "block": false}],
```

### `ground`: its own paths and grass

| Field | Default | Meaning |
|---|---|---|
| `path` | `"cobble"` | `cobble`, `brick`, `planks`, `flagstone`, `gravel`, `ash` or `asphalt`: what the town paths are made of |
| `colours` | the cobbles' sandy ones | `[stone a, stone b, gaps]`: the pieces' two colours and the gaps (mortar, sand, ash) |
| `piece` | per material | `Vector2(along, across)` size of one piece (m): brick 0.25 x 0.12, planks 0.22 wide, flagstone 0.7 x 0.55 |
| `worn`, `moss` | the cobbles' | cobble only: the worn middle and the moss in the gaps |
| `kerb` | 0 (none) | width (m) of a kerb along every path's edge |
| `kerb_colour` | grey stone | |
| `lines` | false | asphalt: dashes down the middle and lines along the edges |
| `line_colour` | warm white | |
| `second` | none | a second ground colour (soil, moss, ash, sand) in soft patches over the grass |
| `second_share` | 0.35 | how much of the ground it takes |
| `second_size` | 6 | how big its patches are (m) |
| `sand` | `false` | sand in the grass's three colours (`look.grass`) instead of grass: soft mounds and ripples, no blades |
| `marks` | none | painted marks: `[{at, size (Vector2), turn, colour (with alpha), texture, paint, water}]`, flat see-through quads just over the ground (a line, arrows, puddles, leaf litter); `paint` says what it is made of (`pavers`, `walk`, `stone`, `boards`, `gravel`, `earth`, `grass`, or a picture of those by number), so it has the paths' grain up close; `"water": true` lays the hour's sky on it (a puddle, shallows) |
| `trail` | `true` | `false`: the kit paints no wild path, the place's own marks do |
| `step` | by material | the footstep sound on the paths: `cobble`, `wood`, `dirt`, `grass` (planks sound as wood, gravel and ash as dirt) |

The grass's own three colours stay `look.grass`. Without `ground` the place keeps Hearthfield's cobbles in its
colours.

```gdscript
"ground": {"path": "brick", "colours": [Color(0.62, 0.28, 0.2), Color(0.52, 0.22, 0.16), Color(0.7, 0.66, 0.6)],
		"kerb": 0.3, "second": Color(0.4, 0.34, 0.26), "second_share": 0.3,
		"marks": [{"at": Vector2(0.0, 0.0), "size": Vector2(32.0, 0.25), "colour": Color(1.0, 1.0, 1.0, 0.9)}]},
```

### `terrain`: the edges and the water

The ground the tamer walks on stays flat; each shape blocks where it rises, so put them at the edges and in the wild
area (not across the paths, doors or the wild path).

| Shape | Fields | Meaning |
|---|---|---|
| `hills` | `at`, `size` (`Vector2` across), `height` (1.5), `colour` (the darkest grass, lighter), `block` (true) | low round mounds |
| `banks` | `at`, `size` (`Vector3`), `turn`, `colour` | raised strips: a river bank, a terrace, a stone wall |
| `steps` | `at`, `size` (width, rise of one step, depth of one step), `count` (4), `turn`, `colour` (stone) | a flight of steps going up north, to look at |
| `rivers` | `points` (`Vector2`s), `width` (3) | flowing water (the river's own shader); the tamer stops at its edge; footsteps know it is water |
| `ponds` | `at`, `radius` (3) | still water in the wild area's water look (the base `water` key's ponds too) |

```gdscript
"terrain": {"rivers": [{"points": [Vector2(-21.0, -38.0), Vector2(-6.0, -40.0), Vector2(6.0, -36.0), Vector2(21.0, -37.0)],
		"width": 3.0}], "hills": [{"at": Vector2(-18.0, -50.0), "size": Vector2(8.0, 6.0), "height": 2.0}]},
```

A river across the whole wild area cuts the wild path: give it a bridge (a landmark with no `block` over the gap
between two river stretches).

### `sky` and `light`: its own air

Over the day cycle's values (`DayCycle.moody`), outdoors only (the rooms keep their light and the plain haze). Colours
multiply, the others scale; times of day still change.

| Key | Field | Default | Meaning |
|---|---|---|---|
| `light` | `sun` | white | the sun's (and moon's) colour |
| | `sun_energy` | 1 | how strong |
| | `sun_turn` | 0 | degrees the sun's path turns round (shadows fall another way) |
| | `ambient`, `ambient_energy` | white, 1 | the shade's light |
| | `fog` | white | the haze's colour |
| | `fog_density`, `fog_begin`, `fog_end` | the style's plain haze | how thick the haze is and where it starts and ends (m from the camera) |
| | `mist` | 0 | how much of Hearthfield's morning valley mist (thicker, nearer haze at dawn and early morning) the place has: 0 none, 1 all of it. The fog keys above still win over it |
| | `exposure`, `saturation` | 1 | brighter, more colourful |
| | `hour` | the day's own | a time of day (0 to 1, 0.5 noon) it always is there: Lantern Hollow's lasting evening (0.8) |
| | `beams` | 1 | how many times stronger than `DayCycle.BEAM_NIGHT` its "Beam" surfaces are at night: 1 for shafts of crossed planes, more for single panes and pools of light (Cinder Hollow's firelight) |
| `sky` | `tint` | white | a colour, or `{dawn, noon, dusk, night}` blended through the day, over the sky and the haze |
| | `clouds` | white | over the clouds |

```gdscript
"light": {"sun": Color(1.0, 0.8, 0.62), "ambient": Color(1.0, 0.85, 0.75), "fog_density": 0.6},
"sky": {"tint": {"dawn": Color(1.0, 0.8, 0.7), "noon": Color(1.0, 0.92, 0.85), "dusk": Color(1.0, 0.6, 0.45),
		"night": Color(0.9, 0.7, 0.7)}},
```

### `ambient`: its own sounds

`[{sound, volume, at, reach}]`, looped on the game's sound volume. `sound` is a name from `assets/story/audio/`
(`river`, `water`, `wind`, `birds`, `leaves`, `bell`, ...) or `assets/audio/` (`nature`, `storm`, `fire`, `water`,
...), or a `res://` file. Without `at` it plays everywhere in the place at `volume` (0.3); with `at` it is placed
there and is half as loud `reach` m away (6), quiet past three times that. All of them are quiet in rooms, unless `walls`
(0) says what share comes through (the rain on the roof).

```gdscript
"ambient": [{"sound": "river", "at": Vector2(0.0, -38.0), "reach": 6.0, "volume": 0.5}, {"sound": "wind", "volume": 0.15}],
```

### `music`: its own tunes

`{town, wild, room}`: pieces from `GameAudio.LOOPS` (`title`, `town`, `wild`, `fight`, `gym`, `villain`, `ending`, and
the towns' own: `forge`, `forge_wild`, `forge_room` (Cinder Hollow), `river`, `river_wild`, `river_room` (Shellport),
`thunder`, `thunder_wild`, `thunder_room` (Galecrest); `assets/audio/game/SOURCES.md`). Defaults: the place's own tunes
in `StoryMusic.PLACE_TUNES` when it has them, else `town`, `wild`, `town`; a `music` key naming only those plain
defaults does not hide the place's own. A story event's music and fights still play their own.

```gdscript
"music": {"wild": "title"},
```

### `people`: how its townspeople look

For the story's people standing in this place (`data/story`, their `area`), not the titans:

| Field | Default | Meaning |
|---|---|---|
| `tint` | white | over each person's own tint |
| `scale` | 1 | |
| `hat` | none | a model worn on the head |
| `hat_at` | on top of the head | `Vector3` from the person's feet |
| `who` | none | `{person id: {tint, scale, hat, hat_at}}`: one person's own, over the place's |

```gdscript
"people": {"tint": Color(0.9, 0.95, 1.0), "hat": "res://assets/story/places/galecrest/models/hat-straw.glb",
		"who": {"dot": {"scale": 0.9}}},
```

### `signpost`: its own words on the signpost

`{"words": [...]}`: up to 2 lines shown under "Signpost" over the place's signpost and at the top of its travel
panel (a nearby sight, a trail's name). Keep each word to 8 letters or fewer, except place names.

The miles are not a key: every signpost reads them from one table, `GamePlaces.MILES` (`scripts/game/game_places.gd`).
The panel shows each other place the player has opened with its miles from here ("Cinder Hollow, about 9 miles"; a
closed one says "(closed)"), and a line for the road's far end, Fernwick, with its miles.

```gdscript
"signpost": {"words": ["Tide Flats"]},
```

### `cuts`: rows that do not reach over the whole place

`[z, ...]` (none by default). Every copy of an own prop or tree (and of the edge of a place behind
a star gate) is drawn in one row for the whole place, and a row is
drawn whole when any copy of it is in view: a view of the town then pays for the wild area's boulders too. No row
reaches over a cut, so each side is drawn only when it is seen. A model in view on both sides costs more draw calls, so
one whose copies come to under 1,000 triangles together (`ModelRows.SPLIT_FROM`) keeps its one row.

```gdscript
"cuts": [-16.5, -36.0],	# the town, the trail, the falls
```

### `no_shadow`: small things that cast none

`[model path, ...]` (none by default): the own props, trees and edge among them cast no shadow. Each model costs a
draw call for every pass of the sun's shadow (up to two a view), whatever its size: name what lies flat or stands no
higher than the grass.

```gdscript
"no_shadow": ["res://assets/story/places/shellport/plants/tuft.glb"],
```

### A place behind a star gate

One small wild area with no town (`GamePlaces.BEYOND`, `PlaceMaps.BEYOND`; `docs/after-the-ending.md` has the idea).
All its data is its own file; besides the keys above it has:

| Key | What it is |
|---|---|
| `walk` | all the ground there is, a `Rect2` from the place's origin; its four sides are its edges |
| `start` | where the tamer steps out of the gate |
| `gate` | `{at, to}`: the gate home (`StarGate`) |
| `lanterns` | `[[spot, turned], ...]`: flowers to walk up to and light (`HollowLanterns`) |
| `shells`, `tides` | `[spot, ...]`, nearest first, and `[z, ...]`, one more: shells to step on, and how far south the sea reaches before the first and after each (`TideShells`). Put each next shell at least 2.5 m past the line before it (the tamer wades 1 m in), 2 m short of the line after it |
| `moon` | `{at, radius, face, wide}`: moonlight on a pool: the pool's spot and radius, where the moon hangs (`Vector3`) and how wide it is (`MoonPool`) |
| `isles`, `isle_model` | `[{at, half, seed}, ...]`: rocks in the air, the only ground there is (`PlaceIsles`): the middle, half as wide and deep, and what makes the rim its own; and the models' path with `%d` for the number, built on the same rims by `isle_kit.py`. Nobody walks off a rim |
| `winds` | `[[from, to], ...]`: wind stones (`WindStones`), each with a ring at the edge of one rock and one on the next, 1.2 m or more inside the rims |
| `storm` | `{level, banks}`: a sea of cloud at that height, two rounds of cloud banks this far out, soft lightning (`StormClouds`) |
| `crystals`, `lava` | `[[corner, corner, ...], ...]`: the groove of each great crystal, its seat last, straight stretches of 1.5 m or more with room for the tamer behind every corner; and `[[z, half as wide], ...]`, the river each one cools, right past its seat (`PushCrystals`) |
| `stars` | `[spot, ...]`, one on each of the `isles`, in order: where the falling star lands (`StarTrail`). Its road runs straight from each isle's middle to the next one's: keep 1.6 m each side of that line clear of what blocks |
| `cosmos` | `{at, figure, lines}`: stars all round, `at` the dome's middle; the constellation's stars in degrees (east of north, up) and the pairs its lines join (`StarSky`) |
| `guardian` | `{titan, at, level, tall, flag}`: the big wild titan that comes out when all of it is done (`BeyondTask`), and the story flag that sets |

An island place has a star gate of its own with the same key: `"gate": {at, to, steps}`, `to` the place beyond and `steps`
flat stones that lead to its round floor (2.75 m south of `at`, 2.3 m round: keep it and the arch's foot, 5 m wide, clear).

## Fights: the place's own models on its stage

Each place's stage has its own layout, from generic keys in its look (`FightPlaces.LOOKS`; the comment over it lists
every field): `path` (the way through the field: its turn, bends and width, and its kind: `earth`, `asphalt` with
painted lines, `slabs`, `planks`), `water` (a creek the path crosses), `patches` (a second ground colour), `tree_spots`,
and `town` (the square's paving, `slabs`, `brick`, `cobble`, `asphalt` or `flags`, and where its shop, home, lamps,
benches and trees stand). The square's buildings are the place's own. Leave the middle of the back open: the landmark
stands there.

The fight stage's look is `scripts/battle/fight_places.gd` (`FightPlaces.LOOKS`, per place: sun, haze, ground,
weather, ring, `wild_props`, ...). Each `wild_props` entry is `[model, x, z, turned, size]` round the wild field, and
`model` is a name in `assets/story/wild/` (`rock-big`, `log`, `reeds`, ...: drawn as Story Mode's wild props) or a
`res://` model of the place's own (`assets/story/places/<id>/...`): drawn with its own materials, solid as a whole (no
camera looks through it). Keep the fight's ring and the trainers' spots clear (about 6 m round the middle).

```gdscript
"wild_props": [["res://assets/story/places/shellport/props/canoe.glb", -3.0, -8.0, 30.0, 1.0],
		["reeds", -6.8, -5.5, 0.0, 1.1]],
```

## Light at night

`DayCycle` (`scripts/story/day_cycle.gd`) lights every place the same way from dusk to dawn; a model only names its
materials:

- **`Glow`** (or `Glow` and a suffix: `Glow.001`, `Glow-pink`, `Glow_cyan`): lit windows, lamp glass, neon, embers. Dim
  by day, bright at night, and bright things bloom at night. Each glow surface glows **its own colour** (its vertex
  colours' average times its albedo) when that colour is strong and bright (cyan or pink neon, ember orange, a green
  signal); pale, grey or dark glass glows the warm window light (`DayCycle.glow_colour_of`). One surface glows one
  colour: give each neon colour its own material (`Glow-pink`, `Glow-cyan`). The light is drawn deeper than the colour
  and never strong (`DayCycle.glow_light_of`, `NIGHT_GLOW` 1.0): brighter would turn white in the tonemap. What makes it
  read as bright is its halo, so paint neon in a strong colour; a near-white letter glows warm, not in its neighbour's
  colour.
- **`Beam`** (or `Beam` and a suffix): floodlight cones and light shafts. Drawn added to what is behind, unlit,
  two-sided, writing no depth and casting no shadow, in its vertex colour; not there by day, up to `BEAM_NIGHT` at
  night (times the place's `light` `beams`). Works in buildings, landmarks and own props (`ModelRows`).
- **A shader of your own** that multiplies colours: read them with `LOOK_IN`, write them with `LOOK_OUT`
  (`assets/titans/look/look_space.gdshaderinc`, `docs/art-style.md`), or it is near black at night on opengl3.
- **Pools of lamplight** (`LampPools`): every glowing surface no bigger than 1.3 m (a lamp's glass, not a wall of
  windows) gets a soft round pool on the ground under it at night, in its glow colour, and a small halo round its glass.
  All pools of a place are one draw call, hidden by day; nothing to set.

## Budget (performance)

**Every place stays under 245 draw calls and 132,000 triangles in every game-camera view** (the overview is for looking
only, not a budget). Aim for 90 % of it, so the next prop does not break it. Check it with

```
tests/check_budget.sh [<place id>...]
```

It goes through noon, dusk and night at 1366x1024 and 1920x1080 for each place (`capture_place.gd <id> --check`), prints
each view's worst case with where it was, and fails when one is over. It is not part of `tests/check.sh`: it draws on a
hidden screen and takes several minutes a place. Run it after any change to a place. 1920x1080 is nearly always the
worst.

About what the places use, at their worst (draw calls / triangles in a frame, shadow passes included):

| Place | Street | Gym | Wild |
|---|---|---|---|
| Hearthfield | 157 / 110k | 184 / 109k | 179 / 108k |
| Shellport | 174 / 98k | 187 / 107k | 212 / 111k |
| Cinder Hollow | 176 / 93k | 193 / 101k | 178 / 120k |
| Galecrest | 188 / 105k | 208 / 100k | 172 / 109k |
| Starfall Summit | 188 / 102k | 192 / 102k | 168 / 122k |
| **Budget** | **245 / 132k** | **245 / 132k** | **245 / 132k** |

**The wild view changes from run to run**: its three wandering titans are picked at random (`WildLife`), and some have
far more triangles than others, so the same view can differ by 15,000 triangles or more. One passing run does not prove
a wild view near the limit: run it a few times more ("Seeing a place" has the full command) with
`--check --no-stills --spot wild --size 1920x1080 --time <time>`.

These are the Compatibility renderer's numbers; the Mobile renderer (the iPad, the ROG Ally) draws fewer calls for the
same view, so the check is on the safe side.

Many copies of one model cost one draw call (props and trees are MultiMesh rows: `PropRows`, `ModelRows`), but each
landmark, building and distinct model costs its own (and its shadow's); prefer a few detailed landmarks and many shared
props, and keep models lean.

**That budget, its check and the table are for the high camera** (`capture_place.gd` opens with it unless given
`--camera=a`). The low camera, which the game opens with, sees further and goes over it in a third to three quarters
of its views; it has no cap of its own, so keep an eye on its numbers when you add to a place. What it draws in the
Mobile renderer at 1920x1080 at noon, from 13 to 17 spots in each place and 5 in the rooms, 8 ways round (draw calls /
triangles):

| Place | Most | Middle view | Views over 245 / 132k |
|---|---|---|---|
| Hearthfield | 293 / 201k | 148 / 141k | 74 of 112 |
| Galecrest | 138 / 210k | 68 / 135k | 56 of 104 |
| Cinder Hollow | 175 / 181k | 88 / 127k | 53 of 136 |
| Shellport | 189 / 215k | 118 / 143k | 76 of 104 |
| Starfall Summit | 141 / 188k | 86 / 137k | 63 of 104 |
| The rooms | 63 / 188k | 41 / 126k | 13 of 40 |

`tests/story/camera_look.gd` measures them again (`--mode round --place <id> --out <folder>`; the whole command is at
its top).

## Seeing a place

`tests/story/capture_place.gd` builds a place and takes stills from the game's own camera and a high overview, the
same views for every place, so places can be compared (its top comment has every option):

```
env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --display-driver x11 --rendering-driver opengl3 \
	--audio-driver Dummy --path . --script tests/story/capture_place.gd -- shellport --spot overview --time noon --out <folder>
```

`--spot` is `all` (overview, street, gym and wild), one of them, or `x,z,yaw`; `--time` dawn, noon, dusk or night;
`--size 1366x1024` or `1920x1080`; `--profile` prints the numbers above (all three times and both sizes unless one is
given); `--no-stills` saves no pictures. To see the place as the iPad draws it, use `--rendering-method mobile
--rendering-driver vulkan` in place of `--rendering-driver opengl3` (it works under xvfb on a computer with a graphics
card, and is faster). `zorblax` works as a place id here too.
