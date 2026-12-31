class_name GamePlaces
extends RefCounted
## The island's places, as data: the pause menu's map draws them, the signposts travel between them
## (PlaceTravel), and the save's "place" field (where the tamer stood when the game was left) names
## one. Hearthfield is always open; another place opens when the save has its road flag (the story
## sets it) or the badge before it (so an old save with the Sprout Badge can go on to Shellport).
## Where each place's town and wild area stand is PlaceMaps (scripts/game/place_maps.gd). Change a
## name, a map spot, a road or a goal line here and the map and the signposts follow.
## The ids never change (saves, flags and tests hold them); "name" and "wild" are only what the player
## reads. The story's lines (data/story) say the same names.
##
## The save's "place" field, as Party keeps it:
##   {"area": <place id>, "room": "" or a building (BuildingList.NAMES), "x", "y", "z", "yaw"}
## clean() checks one; anything odd gives {} (the town's start).

const HEARTHFIELD: String = "hearthfield"

## In story order. map: where the place sits on the map (0..1 across and down). gym: its gym
## (GameGyms). road: the story flag that opens it; opens_with: the badge that opens it too.
const ORDER: Array[String] = [HEARTHFIELD, "shellport", "cinder-hollow", "galecrest", "starfall-summit"]

const PLACES: Dictionary[String, Dictionary] = {
	HEARTHFIELD: {"name": "Hearthfield", "wild": "Whisper Meadow", "map": Vector2(0.22, 0.72), "gym": "first",
			"road": "", "opens_with": ""},
	"shellport": {"name": "Shellport", "wild": "Tide Flats", "map": Vector2(0.12, 0.34), "gym": "tide",
			"road": "road_shellport", "opens_with": "first"},
	"cinder-hollow": {"name": "Cinder Hollow", "wild": "Ash Trail", "map": Vector2(0.52, 0.5), "gym": "ember",
			"road": "road_cinder-hollow", "opens_with": "tide"},
	"galecrest": {"name": "Galecrest", "wild": "Windy Pass", "map": Vector2(0.8, 0.7), "gym": "gale",
			"road": "road_galecrest", "opens_with": "ember"},
	"starfall-summit": {"name": "Starfall Summit", "wild": "Summit Trail", "map": Vector2(0.72, 0.18), "gym": "star",
			"road": "road_starfall-summit", "opens_with": "gale"},
}
## The road's miles between the places and to Fernwick (whole miles, "about"; one
## table, every signpost reads it). Fernwick is not a place to go to: the
## signposts name it as the far end of the old rail trail.
const FERNWICK: String = "fernwick"
const FERNWICK_NAME: String = "Fernwick"
const MILES: Dictionary[String, Dictionary] = {
	HEARTHFIELD: {"shellport": 4, "cinder-hollow": 9, "galecrest": 14, "starfall-summit": 11, FERNWICK: 20},
	"shellport": {HEARTHFIELD: 4, "cinder-hollow": 13, "galecrest": 18, "starfall-summit": 8, FERNWICK: 24},
	"cinder-hollow": {HEARTHFIELD: 9, "shellport": 13, "galecrest": 10, "starfall-summit": 21, FERNWICK: 14},
	"galecrest": {HEARTHFIELD: 14, "shellport": 18, "cinder-hollow": 10, "starfall-summit": 26, FERNWICK: 5},
	"starfall-summit": {HEARTHFIELD: 11, "shellport": 8, "cinder-hollow": 21, "galecrest": 26, FERNWICK: 30},
}
## How a signpost says a distance: the place's name and its miles.
const MILES_WORDS: String = "%s, about %d miles"

## The small places behind the star gates (StarGate): what is left to explore once the story is done. They are at no
## signpost and have no town, no gym and no spot of their own on the map. home: the place whose wild area the gate
## stands in (the map shows the tamer there); opens: the story flags that open the gate for good, all of them (the last
## gate's: the other four places' guardians are awake). What stands in one
## is its own file (PlaceMaps.BEYOND). docs/after-the-ending.md tells how they work.
const BEYOND: Dictionary[String, Dictionary] = {
	"lantern-hollow": {"name": "Lantern Hollow", "home": HEARTHFIELD, "opens": ["game_complete"]},
	"moonwater-cove": {"name": "Moonwater Cove", "home": "shellport", "opens": ["game_complete"]},
	"thunder-shelf": {"name": "Thunder Shelf", "home": "galecrest", "opens": ["game_complete"]},
	"ember-deep": {"name": "Ember Deep", "home": "cinder-hollow", "opens": ["game_complete"]},
	"star-garden": {"name": "The Star Garden", "home": "starfall-summit", "opens": ["hollow_lit", "cove_dry", "deep_calm", "shelf_awake"]},
}
## Why a star gate is still shut.
const GATE_SHUT: String = "The star gate opens for the Island Champion."
const LAST_GATE_SHUT: String = "The last star gate opens once the four guardians are awake."

## What a closed signpost says; %s is the badge's name (GameGyms).
const CLOSED: String = "The road is closed. Win the %s first."

## In Hearthfield, south of this line is the town and north of it the wild area (the town's north
## hedge, TownLayout.GROUND_NORTH). The other places say where their wild area starts (PlaceMaps).
const WILD_NORTH_OF: float = TownLayout.GROUND_NORTH

## The goal line: the first gym (GameGyms.ORDER) whose badge the player does not have says what to do;
## %s is the name (PLACES) of the place that gym stands in.
const GOALS: Dictionary[String, String] = {
	"first": "Win the Sprout Badge at the gym in %s.",
	"tide": "Find the road to %s and win the Tide Badge.",
	"ember": "Go to %s and win the Ember Badge.",
	"gale": "Climb to %s and win the Gale Badge.",
	"star": "Reach %s and win the Star Badge.",
}
const ALL_DONE: String = "Finish your Titan-dex!"

## A room's name as the player says it.
const ROOM_WORDS: Dictionary[String, String] = {
	"home": "at home", "shop": "in the shop", "medical": "in the Medical Center", "gym": "in the gym", "daycare": "at the Titan Daycare",
}
## A saved spot further than this from the middle of the world is not a real spot.
const WORLD_REACH: float = 500.0


static func has(id: String) -> bool:
	return PLACES.has(id) or BEYOND.has(id)


static func title(id: String) -> String:
	if BEYOND.has(id):
		return str(BEYOND[id]["name"])
	return str(PLACES[id]["name"]) if PLACES.has(id) else id


## The name of place `id`'s wild area (a place behind a star gate is all wild: its own name).
static func wild_name(id: String) -> String:
	return str(PLACES[id]["wild"]) if PLACES.has(id) else title(id)


## The place of the map that `id` belongs to: itself, or where the star gate to it stands.
static func on_map(id: String) -> String:
	return str(BEYOND[id]["home"]) if BEYOND.has(id) else id


## True when place `id` is open for a player with these badges and story flags: Hearthfield always;
## another place with its road flag, or the badge before it.
static func is_open(id: String, badges: Array[String] = [], flags: Array[String] = []) -> bool:
	if BEYOND.has(id):
		return (BEYOND[id]["opens"] as Array).all(func(flag: String) -> bool: return flags.has(flag))
	if not PLACES.has(id):
		return false
	var road: String = PLACES[id]["road"]
	var badge: String = PLACES[id]["opens_with"]
	return road.is_empty() or flags.has(road) or badges.has(badge)


## Every open place, in story order.
static func opened(badges: Array[String], flags: Array[String]) -> Array[String]:
	var out: Array[String] = []
	for id: String in ORDER:
		if is_open(id, badges, flags):
			out.append(id)
	return out


## Every place the tamer may stand in: the open ones, and those behind an open star gate.
static func reachable(badges: Array[String], flags: Array[String]) -> Array[String]:
	var out: Array[String] = opened(badges, flags)
	for id: String in BEYOND:
		if is_open(id, badges, flags):
			out.append(id)
	return out


## The road's miles from place `from` to `to` (a place or FERNWICK); -1 when the table has none.
static func miles(from: String, to: String) -> int:
	return int((MILES.get(from, {}) as Dictionary).get(to, -1))


## A place's name with its miles from `from` ("Cinder Hollow, about 9 miles"); the name alone when the
## table has none.
static func miles_words(from: String, to: String) -> String:
	var name: String = FERNWICK_NAME if to == FERNWICK else title(to)
	var far: int = miles(from, to)
	return name if far < 0 else MILES_WORDS % [name, far]


## Why place `id` is closed, in words a child reads ("" for an open one or one that is not a place).
static func why_closed(id: String, badges: Array[String] = [], flags: Array[String] = []) -> String:
	if not has(id) or is_open(id, badges, flags):
		return ""
	if BEYOND.has(id):
		return GATE_SHUT if (BEYOND[id]["opens"] as Array).size() == 1 else LAST_GATE_SHUT
	var gym: Dictionary = GameGyms.of(str(PLACES[id]["opens_with"]))
	return CLOSED % str(gym.get("badge_name", "badge"))


## The gym of place `id` (GameGyms), Hearthfield's for one that is not a place.
static func gym_of(id: String) -> String:
	return str(PLACES[id]["gym"]) if PLACES.has(id) else GameGyms.FIRST


static func map_spot(id: String) -> Vector2:
	var at: String = on_map(id)
	return PLACES[at]["map"] if PLACES.has(at) else Vector2(0.5, 0.5)


## What to do next, from the badges the player has.
static func goal(badges: Array[String]) -> String:
	for gym: String in GameGyms.ORDER:
		var badge: String = str(GameGyms.of(gym).get("badge", gym))
		if not badges.has(badge):
			return GOALS[gym] % title(place_of_gym(gym)) if GOALS.has(gym) else ALL_DONE
	return ALL_DONE


## The place whose gym is `gym` (GameGyms), Hearthfield for one no place has.
static func place_of_gym(gym: String) -> String:
	for id: String in ORDER:
		if str(PLACES[id]["gym"]) == gym:
			return id
	return HEARTHFIELD


## Where the tamer is, in words: a building's room, the town or its wild area.
static func where(area: String, room: String, at: Vector3) -> String:
	var town: String = title(area)
	if not room.is_empty():
		return "%s, %s" % [town, ROOM_WORDS.get(room, room)]
	if in_wild(area, at) and PLACES.has(area) and not str(PLACES[area]["wild"]).is_empty():
		return str(PLACES[area]["wild"])
	return town


## True when `at` (in the world) is in place `area`'s wild area, not its town.
static func in_wild(area: String, at: Vector3) -> bool:
	if area == HEARTHFIELD or not PlaceMaps.has(area):
		return at.z < WILD_NORTH_OF
	return at.z < PlaceMaps.wild_from(area)


## A saved place checked: one of the `open` places, a known room or none, and real numbers near the
## world. Anything else gives {} (the caller then starts at Hearthfield's start).
static func clean(raw: Variant, open: Array[String] = [HEARTHFIELD]) -> Dictionary:
	if not raw is Dictionary:
		return {}
	var d: Dictionary = raw
	var area: Variant = d.get("area")
	var room: Variant = d.get("room", "")
	if not area is String or not has(area) or not open.has(area):
		return {}
	if not room is String or (not (room as String).is_empty() and not BuildingList.knows(room)):
		return {}
	var out: Dictionary = {"area": area, "room": room}
	for key: String in ["x", "y", "z", "yaw"]:
		var value: Variant = d.get(key)
		if not (value is float or value is int) or not is_finite(float(value)):
			return {}
		out[key] = float(value)
	if Vector2(out["x"], out["z"]).length() > WORLD_REACH or absf(out["y"]) > WORLD_REACH:
		return {}
	return out


## The feet position of a cleaned place.
static func feet(place: Dictionary) -> Vector3:
	return Vector3(place["x"], place["y"], place["z"])
