# After the ending: the star gates

Once Darklord is beaten and the credits have rolled, there is more to explore: every wild area has an old star gate at its
far end. Each gym badge wakes one of its five crests from the start of the game, so a player sees them fill up long
before the gates open. Four of them open for the Island Champion. The fifth, on the summit, opens once the guardians
behind the other four are awake, and its crests count them.

Behind each gate is one small place that is like nowhere on the island, with strong wild titans, something to do, and a
guardian that wakes when it is done. Two people wait in each: one who looks after the place, and a trainer.

| Gate stands | Place | What the player does | Lives there |
|---|---|---|---|
| Whisper Meadow, by the cliff | **Lantern Hollow**: a wood where it is always evening | lights five lantern flowers by walking up to them | Rooktan, Boulderback, Thornbeast, Voltjaw; guardian Grovecolossus |
| above Shellport, right of the falls | **Moonwater Cove**: a sea cave with a round hole to the moon | steps on five singing shells; each sends the sea back to the next | Gnashor, Splashfin, Abyssa; guardian Tsunamaw |
| the top of the mountain trail, by Cinder Hollow | **Ember Deep**: a cave of warm crystals, three rivers of lava across it | pushes three great crystals along their grooves; each one, home, cools its river to stone | Magmaw, Blazehound, Rock Ceen; guardian Emberclaw |
| the end of Windy Pass, by Galecrest | **Thunder Shelf**: six rocks that float in a storm | walks up to five wind stones; the wind of each carries them to the next rock, and back | Skarn, Voltjaw, Galeforce; guardian Stormzilla |
| Starfall Summit | **The Star Garden**: six islands under the stars | follows a falling star from island to island over the roads of light it lays | Obsidraan, Drageen, Cristal Lord, Diamond Head; guardian Crownadon |

## The rules for a place behind a star gate

- **Small.** 30 to 38 m wide and 35 to 54 m long, no town, no gym, no signpost. The gate leads home.
- **One idea.** One light, one thing to do with the feet (no reading needed), one guardian.
- **No wall at the edge.** Something that belongs there closes it in, such as thickets, rock and water, or cloud.
- **Strong titans**, level 31 and up, among them some that live nowhere else, so there is something new for the Titan-dex.
- **Old saves just work.** A gate reads `game_complete`; a save from before it gets Grandpa Rowan's message once.

## How it is built

- `GamePlaces.BEYOND`: each place's name, the place its gate stands in, and the flags that open it. They are in no list
  of the island's places (no road, no signpost, no spot on the map); the map shows the tamer at the gate's place.
- `PlaceMaps.BEYOND` and `assets/story/places/<id>/place.gd`: the place's data, in the world kit's keys
  (docs/world-kit.md, "A place behind a star gate").
- `StarGate` (scripts/story/star_gate.gd): the gate, its crests, its door, Look and the way through.
- `BeyondTask` (scripts/story/beyond_task.gd): what there is to do in a place, saved, counted, and the guardian's coming;
  `HollowLanterns` (the lantern flowers), `TideShells` (the shells and the sea) and `WindStones` (the wind that carries the
  tamer: `Tamer.carried_to`) and `PushCrystals` (the great crystals, the lava and the cold; `Tamer.asked` is the way the
  player leans) and `StarTrail` (the falling star and its roads: `PlaceIsles.road`) are its kinds. `MoonPool`: the moon.
- `PlaceIsles` (scripts/story/place_isles.gd): ground that is rocks in the air, each with its own wavy rim that nobody can
  walk off. Its models use the same rims (scripts/story/blender/isle_kit.py). `StormClouds`: the clouds round and below them. `StarSky`: the
  stars all round, and the constellation the last star completes.
- `data/story/chapter6.json`: the messages, the goals, Wick and Tansy, Ebb and Flo, Nim and Dash, Garnet and Smudge, Twyla and Orin, and the prizes.
  Rowan tells of the next gate once a place is done; the first four are open from the ending on, in any order.
- `FightPlaces.LOOKS`: the stage its fights stand on.

Tests: `test_star_gate.gd` (shut and open, old saves, there and back), `test_lantern_hollow.gd`, `test_moonwater_cove.gd`,
`test_ember_deep.gd`, `test_thunder_shelf.gd` and `test_star_garden.gd` (the places themselves),
`test_story_walk.py` (the goals and gifts in any order). Pictures: `capture_place.gd -- lantern-hollow`; a film:
`capture_star_gate.gd`.
