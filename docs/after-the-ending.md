# After the ending: the star gates

Once Darklord is beaten and the credits have rolled, there is more to explore. An old star gate stands by the cliff at
the far end of Whisper Meadow. Each gym badge wakes one of its five crests from the start of the game, so a player sees
them fill up long before the gate opens. It opens for the Island Champion.

## Lantern Hollow

Behind the gate lies a wood where it is always evening. The tamer lights five lantern flowers by walking up to them.
When all five shine, the guardian of the wood wakes: Grovecolossus. Rooktan, Boulderback, Thornbeast and Voltjaw live
there, level 31 and up. Two people wait there: Wick, who looks after the lanterns, and Tansy, a trainer.

## The rules for a place behind a star gate

- **Small.** About 30 by 35 m, one screen and a half each way, no town, no gym, no signpost. The gate leads home.
- **One idea.** One light, one thing to do with the feet (no reading needed), one guardian.
- **No wall at the edge.** Something that belongs there closes it in, such as thickets, rock and water, or cloud.
- **Strong titans**, level 31 and up, among them some that live nowhere else, so there is something new for the Titan-dex.
- **Old saves just work.** A gate reads `game_complete`; a save from before it gets Grandpa Rowan's message once.

## How it is built

- `GamePlaces.BEYOND`: each place's name, the place its gate stands in, and the flag that opens it. They are in no list
  of the island's places (no road, no signpost, no spot on the map); the map shows the tamer at the gate's place.
- `PlaceMaps.BEYOND` and `assets/story/places/<id>/place.gd`: the place's data, in the world kit's keys
  (docs/world-kit.md, "A place behind a star gate").
- `StarGate` (scripts/story/star_gate.gd): the gate, its crests, its door, Look and the way through.
- `HollowLanterns` (scripts/story/hollow_lanterns.gd): the lanterns and the guardian's waking.
- `data/story/chapter6.json`: the message, the goals, Wick, Tansy and the prize.
- `FightPlaces.LOOKS`: the stage its fights stand on.

Tests: `test_star_gate.gd` (shut and open, old saves, there and back), `test_lantern_hollow.gd` (the place itself),
`test_story_walk.py` (the goals and gifts in any order). Pictures: `capture_place.gd -- lantern-hollow`; a film:
`capture_star_gate.gd`.
