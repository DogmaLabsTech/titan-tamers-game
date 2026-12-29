class_name PlaceMaps
extends RefCounted
## Where everything stands in the island's other places (Shellport, Cinder Hollow, Galecrest and
## Starfall Summit), as data: PlaceArea builds one from here when the tamer travels there. Each
## place lies far from Hearthfield in the same Story scene (its "origin"), on flat ground (y = 0), a
## town with its four buildings in the south and a wild area behind an opening in its north hedge.
## Every spot below is in metres from the place's origin (x right, -z north, as TownLayout's); the
## functions add the origin. Change a number here and the place, its tests and its stills follow.
##
## The buildings are the town's own four (BuildingList): their doors lead into the same rooms, so a
## new place needs no new room. The home is the place's inn.
##
## The world kit (docs/world-kit.md): each place may add or change keys in its own file,
## assets/story/places/<id>/place.gd (`const PLACE: Dictionary`), merged over its entry here (a key
## there replaces the same key here). Every kit key is optional, and a place without them is built
## from its entry here alone: buildings (own models per building), landmarks, props with own models, trees of
## several kinds, ground, terrain, sky, light, ambient, music and people. A place's details go into its own
## folder and file; this one need not change for them.

## The town inside its hedge: from -TOWN_HALF to TOWN_HALF across and along.
const TOWN_HALF: float = 16.0
## The wild area behind it: WILD_HALF either side, from the town's north hedge to WILD_NORTH.
const WILD_HALF: float = 20.0
const WILD_NORTH: float = -56.0
## The opening in the town's north hedge into the wild area (half its width).
const OPENING_HALF: float = 2.2
## The ground reaches this far past the hedges, so the camera never sees its edge.
const GROUND_PAST: float = 16.0
const HEDGE_THICKNESS: float = 1.0
const HEDGE_HEIGHT: float = 1.4
## The town's paths: the main one from the south hedge to the opening, the cross path north of the
## middle and the south path; each building's door has a short path down to the next one south.
const PATH_WIDTH: float = 3.0
const MAIN_PATH: Array = [Vector2(0.0, 0.0), Vector2(PATH_WIDTH, 2.0 * TOWN_HALF)]
const CROSS_PATH: Array = [Vector2(0.0, -1.0), Vector2(26.0, PATH_WIDTH)]
const SOUTH_PATH: Array = [Vector2(0.0, 10.0), Vector2(24.0, PATH_WIDTH)]
## The wild area's dirt path is this wide.
const WILD_PATH_WIDTH: float = 2.6
## Where the tamer arrives (on the main path near the south hedge, facing north) and the signpost
## beside it (the travel panel opens within SIGN_REACH of it).
const START: Vector2 = Vector2(0.0, 12.5)
const SIGN: Vector2 = Vector2(-2.9, 12.6)
const SIGN_REACH: float = 2.2
## A pond blocks the tamer this far inside its water's edge.
const WATER_BLOCK: float = 0.35

## Each place: origin (where its middle lies in the world, far from Hearthfield and the rooms);
## look (the ground's, the hedges' and the wild path's colours, and a tint over the tall grass); edge ("hedge" or "rock", what
## closes the wild area in); houses ([building, middle]); props (the town's, [model, (x, z),
## turned]: TownLayout.PROP_BLOCKS's models); trees (the town's and the wild area's, (x, z));
## rocks ([model, (x, z), turned, size]: WildLayout.PROP_BLOCKS's models, and flowers and reeds
## which block nothing); water ([middle, radius]: a pond the tamer stops at); wild_path (its
## corners, from the opening north); grass (tall grass patches, [middle, size]); homes (where
## wild titans wander); pool (the titans met there, from data/titans.json) and levels (their
## levels, lowest and highest); sea (a strip of water past the hedge, [middle, size], or none).
const PLACES: Dictionary[String, Dictionary] = {
	"shellport": {
		"origin": Vector3(-250.0, 0.0, 0.0),
		"look": {
			"grass": [Color(0.42, 0.55, 0.26), Color(0.78, 0.8, 0.5), Color(0.92, 0.85, 0.62)],
			"leaves": [Color(0.12, 0.32, 0.2), Color(0.32, 0.58, 0.36), Color(0.56, 0.76, 0.48)],
			"dirt": Color(0.86, 0.78, 0.58),
			"tall_grass": Color(1.0, 1.0, 0.9),
		},
		"edge": "hedge",
		"houses": [["shop", Vector2(8.6, -6.5)], ["gym", Vector2(-8.6, -9.5)], ["home", Vector2(8.2, 5.0)],
				["medical", Vector2(-8.6, 4.5)]],
		"props": [["lamp-post", Vector2(2.2, 5.0), 0.0], ["lamp-post", Vector2(-2.2, -6.0), 0.0],
				["lamp-post", Vector2(13.0, 1.3), 0.0], ["lamp-post", Vector2(-13.0, 1.3), 0.0],
				["bench", Vector2(4.5, 1.4), 180.0], ["well", Vector2(-4.4, 3.0), 0.0],
				["flower-bed", Vector2(13.8, -9.5), 90.0], ["fence", Vector2(-13.0, 13.4), 0.0],
				["fence", Vector2(-11.0, 13.4), 0.0], ["fence", Vector2(11.0, 13.4), 0.0], ["fence", Vector2(13.0, 13.4), 0.0]],
		"trees": [Vector2(-14.2, -4.5), Vector2(13.5, -14.0), Vector2(-14.0, 8.0), Vector2(14.0, -2.5),
				Vector2(-16.5, -24.0), Vector2(17.0, -30.0), Vector2(-17.0, -46.0), Vector2(16.5, -52.0)],
		"rocks": [["rock-big", Vector2(-6.0, -34.0), 20.0, 1.0], ["rock-small", Vector2(4.5, -22.0), 0.0, 1.0],
				["rock-small", Vector2(-3.5, -46.0), 110.0, 1.2], ["log", Vector2(13.5, -22.5), 80.0, 1.0],
				["reeds", Vector2(8.6, -38.5), 0.0, 1.0], ["reeds", Vector2(13.8, -41.0), 120.0, 1.1],
				["reeds", Vector2(10.5, -45.2), 240.0, 0.9], ["flowers", Vector2(-12.0, -31.0), 0.0, 1.0]],
		"water": [[Vector2(11.5, -41.5), 3.6], [Vector2(-12.5, -50.0), 2.4]],
		"wild_path": [Vector2(0.0, -16.0), Vector2(0.0, -27.0), Vector2(3.5, -34.0), Vector2(2.0, -54.0)],
		"grass": [[Vector2(-10.5, -24.0), Vector2(7.0, 6.0)], [Vector2(10.5, -28.5), Vector2(6.0, 6.0)],
				[Vector2(-9.0, -41.0), Vector2(7.0, 6.0)], [Vector2(10.0, -51.0), Vector2(6.0, 4.0)]],
		"homes": [Vector2(-6.0, -28.5), Vector2(6.5, -24.0), Vector2(-4.0, -39.0), Vector2(7.0, -33.5),
				Vector2(-7.5, -47.5), Vector2(6.0, -46.0)],
		"pool": ["bubbo", "driplet", "frostnip", "frostfang", "splashfin", "vinelet", "mossling", "gillagrin"],
		"levels": Vector2i(6, 9),
		"sea": [Vector2(0.0, 27.5), Vector2(110.0, 21.0)],
	},
	"cinder-hollow": {
		"origin": Vector3(250.0, 0.0, 0.0),
		"look": {
			"grass": [Color(0.36, 0.26, 0.18), Color(0.62, 0.46, 0.28), Color(0.7, 0.62, 0.52)],
			"leaves": [Color(0.32, 0.14, 0.06), Color(0.62, 0.3, 0.1), Color(0.86, 0.5, 0.16)],
			"dirt": Color(0.38, 0.33, 0.32),
			"tall_grass": Color(1.15, 0.72, 0.4),
		},
		"edge": "rock",
		"houses": [["shop", Vector2(-8.8, -6.5)], ["gym", Vector2(8.6, -9.5)], ["home", Vector2(8.2, 5.0)],
				["medical", Vector2(-8.6, 4.5)]],
		"props": [["lamp-post", Vector2(2.2, 5.0), 0.0], ["lamp-post", Vector2(-2.2, -6.0), 0.0],
				["lamp-post", Vector2(2.2, -12.0), 0.0], ["lamp-post", Vector2(2.2, 13.6), 0.0],
				["bench", Vector2(-4.5, 1.4), 180.0], ["well", Vector2(3.6, 2.6), 0.0],
				["flower-bed", Vector2(-13.8, -9.5), 90.0]],
		"trees": [Vector2(-13.5, -14.0), Vector2(14.0, 9.0), Vector2(-14.0, 9.5), Vector2(-16.5, -38.0),
				Vector2(17.0, -46.0)],
		"rocks": [["rock-big", Vector2(-7.0, -30.0), 20.0, 1.1], ["rock-big", Vector2(8.0, -40.0), 140.0, 0.9],
				["rock-big", Vector2(-12.5, -44.0), 75.0, 1.2], ["rock-big", Vector2(14.0, -24.0), 210.0, 1.0],
				["rock-small", Vector2(-4.0, -22.0), 0.0, 1.2], ["rock-small", Vector2(5.0, -30.0), 110.0, 1.3],
				["rock-small", Vector2(4.0, -44.0), 50.0, 1.0], ["rock-small", Vector2(12.0, -52.0), 200.0, 1.1],
				["log", Vector2(-14.0, -21.5), 80.0, 1.0], ["log", Vector2(9.5, -47.0), 175.0, 1.0]],
		"water": [],
		"wild_path": [Vector2(0.0, -16.0), Vector2(0.0, -24.0), Vector2(-3.0, -36.0), Vector2(0.5, -54.0)],
		"grass": [[Vector2(-10.5, -25.0), Vector2(7.0, 5.0)], [Vector2(9.0, -33.5), Vector2(6.0, 6.0)],
				[Vector2(-9.0, -50.5), Vector2(7.0, 5.0)], [Vector2(6.5, -50.5), Vector2(5.0, 4.0)]],
		"homes": [Vector2(-5.5, -27.0), Vector2(5.0, -21.0), Vector2(3.0, -38.0), Vector2(-7.0, -38.5),
				Vector2(-5.0, -46.0), Vector2(13.5, -35.0)],
		"pool": ["magmite", "coalcub", "cinderpup", "chugbug", "magmaw", "blazehound", "boilhorn"],
		"levels": Vector2i(10, 13),
		"sea": [],
	},
	"galecrest": {
		"origin": Vector3(-250.0, 0.0, -250.0),
		"look": {
			"grass": [Color(0.3, 0.5, 0.26), Color(0.62, 0.8, 0.46), Color(0.8, 0.84, 0.6)],
			"leaves": [Color(0.08, 0.26, 0.14), Color(0.22, 0.46, 0.26), Color(0.42, 0.64, 0.36)],
			"dirt": Color(0.7, 0.66, 0.54),
			"tall_grass": Color(0.85, 1.05, 0.9),
		},
		"edge": "hedge",
		"houses": [["shop", Vector2(-8.8, -6.5)], ["gym", Vector2(8.6, -9.5)], ["home", Vector2(-8.2, 5.0)],
				["medical", Vector2(8.6, 4.5)]],
		"props": [["fence", Vector2(-13.0, -2.9), 0.0], ["fence", Vector2(-11.0, -2.9), 0.0],
				["fence", Vector2(11.0, -2.9), 0.0], ["fence", Vector2(13.0, -2.9), 0.0],
				["lamp-post", Vector2(2.2, 5.0), 0.0], ["lamp-post", Vector2(-2.2, -6.0), 0.0],
				["bench", Vector2(4.5, 1.4), 180.0], ["flower-bed", Vector2(-3.4, 2.6), 0.0],
				["flower-bed", Vector2(4.0, 13.6), 0.0]],
		"trees": [Vector2(-13.5, -14.0), Vector2(14.5, -1.5), Vector2(-14.5, -1.5), Vector2(14.0, 9.5),
				Vector2(-14.0, 9.5), Vector2(-16.5, -22.0), Vector2(16.5, -26.0), Vector2(-16.0, -34.0),
				Vector2(16.0, -38.0), Vector2(-16.5, -48.0), Vector2(16.0, -52.0), Vector2(-5.0, -54.0)],
		"rocks": [["rock-big", Vector2(5.0, -44.0), 60.0, 1.0], ["rock-small", Vector2(-4.5, -32.0), 0.0, 1.0],
				["log", Vector2(-7.0, -21.5), 80.0, 1.0], ["flowers", Vector2(6.0, -22.0), 0.0, 1.0],
				["flowers", Vector2(-10.0, -36.0), 90.0, 1.1], ["flowers", Vector2(10.0, -36.0), 200.0, 1.0]],
		"water": [[Vector2(-10.0, -45.0), 2.6]],
		"wild_path": [Vector2(0.0, -16.0), Vector2(0.0, -30.0), Vector2(-2.0, -40.0), Vector2(2.0, -54.0)],
		"grass": [[Vector2(-9.5, -27.0), Vector2(7.0, 6.0)], [Vector2(10.0, -30.0), Vector2(6.0, 7.0)],
				[Vector2(10.0, -46.5), Vector2(7.0, 6.0)], [Vector2(-6.0, -52.0), Vector2(4.0, 3.0)]],
		"homes": [Vector2(-4.0, -25.5), Vector2(5.0, -26.0), Vector2(-5.0, -40.0), Vector2(6.0, -38.5),
				Vector2(12.0, -40.5), Vector2(-12.0, -31.0)],
		"pool": ["zaplet", "gustling", "sparkit", "galeforce", "voltjaw", "thundeer", "diamondhead", "cristallord"],
		"levels": Vector2i(14, 17),
		"sea": [],
	},
	"starfall-summit": {
		"origin": Vector3(250.0, 0.0, -250.0),
		"look": {
			"grass": [Color(0.36, 0.36, 0.5), Color(0.66, 0.64, 0.78), Color(0.84, 0.8, 0.86)],
			"leaves": [Color(0.16, 0.18, 0.32), Color(0.36, 0.38, 0.6), Color(0.6, 0.62, 0.84)],
			"dirt": Color(0.62, 0.6, 0.66),
			"tall_grass": Color(0.8, 0.85, 1.15),
		},
		"edge": "rock",
		"houses": [["shop", Vector2(8.6, -6.5)], ["gym", Vector2(-8.6, -9.5)], ["home", Vector2(-8.2, 5.0)],
				["medical", Vector2(8.6, 4.5)]],
		"props": [["lamp-post", Vector2(2.2, 5.0), 0.0], ["lamp-post", Vector2(-2.2, 5.0), 0.0],
				["lamp-post", Vector2(2.2, -6.0), 0.0], ["lamp-post", Vector2(-2.2, -6.0), 0.0],
				["lamp-post", Vector2(13.0, 1.3), 0.0], ["lamp-post", Vector2(-13.0, 1.3), 0.0],
				["well", Vector2(4.4, 13.0), 0.0], ["bench", Vector2(-4.5, 1.4), 180.0]],
		"trees": [Vector2(14.0, -14.0), Vector2(-16.0, -30.0), Vector2(16.5, -44.0)],
		"rocks": [["rock-big", Vector2(-6.5, -24.0), 30.0, 1.2], ["rock-big", Vector2(13.5, -33.0), 160.0, 1.0],
				["rock-big", Vector2(-11.0, -40.0), 75.0, 1.3], ["rock-big", Vector2(12.0, -50.0), 210.0, 1.1],
				["rock-big", Vector2(-3.5, -50.0), 300.0, 0.9], ["rock-small", Vector2(4.0, -22.0), 0.0, 1.0],
				["rock-small", Vector2(-13.5, -20.5), 110.0, 1.2], ["rock-small", Vector2(14.0, -27.5), 50.0, 1.0],
				["rock-small", Vector2(-1.5, -36.0), 200.0, 1.1], ["rock-small", Vector2(9.0, -42.0), 30.0, 1.2],
				["flowers", Vector2(-8.0, -30.0), 0.0, 1.0], ["flowers", Vector2(9.0, -24.0), 120.0, 1.0]],
		"water": [],
		"wild_path": [Vector2(0.0, -16.0), Vector2(0.0, -28.0), Vector2(3.0, -42.0), Vector2(0.0, -54.0)],
		"grass": [[Vector2(-11.0, -30.0), Vector2(6.0, 6.0)], [Vector2(11.0, -21.5), Vector2(6.0, 4.0)],
				[Vector2(-9.0, -48.0), Vector2(6.0, 6.0)], [Vector2(11.0, -38.0), Vector2(5.0, 5.0)]],
		"homes": [Vector2(-5.0, -29.0), Vector2(6.0, -27.5), Vector2(-6.0, -42.5), Vector2(5.0, -47.5),
				Vector2(-12.5, -26.0), Vector2(13.0, -45.0)],
		"pool": ["drageen", "cristallord", "diamondhead", "rockceen", "rockcor", "skarn", "gnashor", "abyssa", "trisnap",
				"thornbeast", "magmaw"],
		"levels": Vector2i(18, 22),
		"sea": [],
	},
}

## The small places behind the star gates (GamePlaces.BEYOND): each one's whole data is its own file (OWN_FILE), with every
## key a PLACES entry has. They have no town, no signpost and no houses: "walk" (a Rect2, from the origin) is all the
## ground there is, wild from end to end, and "start" where the tamer steps out of the gate.
const BEYOND: Array[String] = ["lantern-hollow", "moonwater-cove", "thunder-shelf", "ember-deep", "star-garden"]

## The pause menu's painted map (MapView) from here on: only how the island is drawn, nothing of where things stand in
## the world. Spots are the map's own shares, as GamePlaces' "map".
## The roads as they are painted (scripts/game/map/island.py ROADS, as the picture shows them): [place, place, spots].
const MAP_ROADS: Array[Array] = [
	["hearthfield", "shellport", [Vector2(0.22, 0.711), Vector2(0.206, 0.689), Vector2(0.188, 0.658), Vector2(0.175, 0.625),
			Vector2(0.176, 0.597), Vector2(0.182, 0.562), Vector2(0.185, 0.533), Vector2(0.179, 0.505), Vector2(0.17, 0.481),
			Vector2(0.16, 0.457), Vector2(0.151, 0.435), Vector2(0.143, 0.417), Vector2(0.135, 0.402), Vector2(0.129, 0.376),
			Vector2(0.124, 0.354), Vector2(0.12, 0.338)]],
	["shellport", "starfall-summit", [Vector2(0.12, 0.338), Vector2(0.131, 0.319), Vector2(0.147, 0.29), Vector2(0.165, 0.258),
			Vector2(0.183, 0.233), Vector2(0.203, 0.209), Vector2(0.225, 0.19), Vector2(0.249, 0.173), Vector2(0.274, 0.161),
			Vector2(0.3, 0.156), Vector2(0.328, 0.156), Vector2(0.356, 0.163), Vector2(0.385, 0.17), Vector2(0.414, 0.173),
			Vector2(0.442, 0.173), Vector2(0.47, 0.175), Vector2(0.496, 0.173), Vector2(0.52, 0.172), Vector2(0.545, 0.171),
			Vector2(0.571, 0.177), Vector2(0.596, 0.187), Vector2(0.62, 0.193), Vector2(0.64, 0.203), Vector2(0.658, 0.21),
			Vector2(0.675, 0.195), Vector2(0.692, 0.191), Vector2(0.709, 0.187), Vector2(0.72, 0.184)]],
	["hearthfield", "cinder-hollow", [Vector2(0.22, 0.711), Vector2(0.239, 0.705), Vector2(0.267, 0.696), Vector2(0.29, 0.68),
			Vector2(0.303, 0.657), Vector2(0.313, 0.628), Vector2(0.325, 0.598), Vector2(0.343, 0.574), Vector2(0.364, 0.55),
			Vector2(0.385, 0.532), Vector2(0.406, 0.528), Vector2(0.428, 0.532), Vector2(0.45, 0.533), Vector2(0.476, 0.52),
			Vector2(0.502, 0.502), Vector2(0.52, 0.488)]],
	["cinder-hollow", "galecrest", [Vector2(0.52, 0.488), Vector2(0.533, 0.496), Vector2(0.552, 0.509), Vector2(0.57, 0.532),
			Vector2(0.586, 0.541), Vector2(0.601, 0.565), Vector2(0.615, 0.59), Vector2(0.625, 0.613), Vector2(0.633, 0.634),
			Vector2(0.645, 0.653), Vector2(0.665, 0.665), Vector2(0.689, 0.701), Vector2(0.715, 0.719), Vector2(0.745, 0.719),
			Vector2(0.777, 0.703), Vector2(0.8, 0.69)]],
]
## Where each place's wild area is on the map, and the sights that get a name when the map is near: [name, spot].
const MAP_WILDS: Dictionary[String, Vector2] = {
	"hearthfield": Vector2(0.245, 0.555), "shellport": Vector2(0.235, 0.355), "cinder-hollow": Vector2(0.445, 0.385),
	"galecrest": Vector2(0.80, 0.545), "starfall-summit": Vector2(0.80, 0.075),
}
const MAP_SIGHTS: Dictionary[String, Array] = {
	"hearthfield": [["Fossil Dig", Vector2(0.345, 0.728)]],
	"shellport": [["Covered Bridge", Vector2(0.150, 0.428)], ["Old Mill", Vector2(0.275, 0.425)]],
	"cinder-hollow": [["Star Dome", Vector2(0.485, 0.348)], ["Fire Tower", Vector2(0.600, 0.292)]],
	"galecrest": [["Race Bowl", Vector2(0.885, 0.855)], ["Rock Arch", Vector2(0.735, 0.512)]],
	"starfall-summit": [["Star Lookout", Vector2(0.80, 0.110)]],
}


## Where each place's own file lives (the world kit: its `const PLACE` is merged over PLACES[id]).
const OWN_FILE: String = "res://assets/story/places/%s/place.gd"

## Every place's data as built (PLACES with its own file merged in), worked out once per run.
static var _merged: Dictionary[String, Dictionary] = {}
## Places that exist only while a test runs (add_test_place): made-up data, never saved.
static var _test_places: Dictionary[String, Dictionary] = {}


static func has(id: String) -> bool:
	return PLACES.has(id) or BEYOND.has(id) or _test_places.has(id)


## True for a place that is one small wild area with no town (it has its own "walk").
static func is_pocket(id: String) -> bool:
	return of(id).has("walk")


## Every place id: the island's, then any test place.
static func ids() -> Array[String]:
	var out: Array[String] = []
	out.assign(PLACES.keys())
	out.append_array(BEYOND)
	out.append_array(_test_places.keys())
	return out


## Place `id`'s data: its entry in PLACES with its own file's keys over it (OWN_FILE), or a test
## place's; {} for none.
static func of(id: String) -> Dictionary:
	if _test_places.has(id):
		return _test_places[id]
	if not PLACES.has(id) and not BEYOND.has(id):
		return {}
	if not _merged.has(id):
		var data: Dictionary = (PLACES.get(id, {}) as Dictionary).duplicate()
		data.merge(own_keys(id), true)
		_merged[id] = data
	return _merged[id]


## The keys in place `id`'s own file (OWN_FILE), {} when it has none.
static func own_keys(id: String) -> Dictionary:
	var path: String = OWN_FILE % id
	if not ResourceLoader.exists(path):
		return {}
	var script: GDScript = load(path) as GDScript
	var constants: Dictionary = script.get_script_constant_map() if script != null else {}
	if not constants.get("PLACE") is Dictionary:
		push_warning("PlaceMaps: %s has no `const PLACE: Dictionary`; its keys are left out" % path)
		return {}
	return constants["PLACE"]


## Adds a made-up place for a test (it must have every key a PLACES entry has, and lie away from the
## others); remove_test_place takes it away again.
static func add_test_place(id: String, data: Dictionary) -> void:
	_test_places[id] = data


static func remove_test_place(id: String) -> void:
	_test_places.erase(id)


## Where place `id`'s middle lies in the world.
static func origin(id: String) -> Vector3:
	return of(id).get("origin", Vector3.ZERO)


## A spot of place `id` (x, z from its origin) in the world, on its flat ground.
static func world(id: String, at: Vector2) -> Vector3:
	return origin(id) + Vector3(at.x, 0.0, at.y)


## Where the tamer arrives in place `id` (in the world), facing north.
static func start(id: String) -> Vector3:
	return world(id, of(id).get("start", START))


## The signpost of place `id` (in the world).
static func sign(id: String) -> Vector3:
	return world(id, SIGN)


## North of this z (in the world) is place `id`'s wild area, south of it its town.
static func wild_from(id: String) -> float:
	if is_pocket(id):
		return INF
	return origin(id).z - TOWN_HALF


## The whole ground of place `id` on the map (x and z in the world): what the camera may see.
static func ground_rect(id: String) -> Rect2:
	var o: Vector3 = origin(id)
	if is_pocket(id):
		var walk: Rect2 = of(id)["walk"]
		return Rect2(walk.position + Vector2(o.x, o.z), walk.size).grow(GROUND_PAST)
	var west: float = o.x - WILD_HALF - GROUND_PAST
	var north: float = o.z + WILD_NORTH - GROUND_PAST
	return Rect2(west, north, 2.0 * (WILD_HALF + GROUND_PAST), TOWN_HALF + GROUND_PAST - WILD_NORTH + GROUND_PAST)


## True when `at` (in the world) is inside place `id`'s hedges: its town or its wild area.
static func contains(id: String, at: Vector3, margin: float = 0.0) -> bool:
	if not has(id):
		return false
	var local: Vector3 = at - origin(id)
	if is_pocket(id):
		var spot := Vector2(local.x, local.z)
		if not (of(id)["walk"] as Rect2).grow(-margin).has_point(spot):
			return false
		# Islands in the air: there is nothing to stand on between them.
		return not of(id).has("isles") or margin < 0.0 or PlaceIsles.isle_at(of(id), spot, margin) >= 0 or PlaceIsles.on_road(of(id), spot, margin)
	var town := Rect2(-TOWN_HALF, -TOWN_HALF, 2.0 * TOWN_HALF, 2.0 * TOWN_HALF).grow(-margin)
	var wild := Rect2(-WILD_HALF, WILD_NORTH, 2.0 * WILD_HALF, WILD_NORTH * -1.0 - TOWN_HALF).grow(-margin)
	var flat := Vector2(local.x, local.z)
	return town.has_point(flat) or wild.has_point(flat)


## The place whose hedges hold `at`, or "" (Hearthfield and the rooms are in none).
static func place_at(at: Vector3) -> String:
	for id: String in ids():
		if contains(id, at, -GROUND_PAST):
			return id
	return ""


## The hedges (or rock walls) as [middle, size] from the origin: the town's south, west and east
## sides, its north side in two halves round the opening (running out to the wild area's sides),
## and the wild area's west, east and north sides.
static func hedges() -> Array[Array]:
	var h: float = HEDGE_HEIGHT
	var t: float = HEDGE_THICKNESS
	var town_long: float = 2.0 * TOWN_HALF + t
	var half_north: float = WILD_HALF - OPENING_HALF + t / 2.0
	var north_middle: float = OPENING_HALF + half_north / 2.0
	var wild_long: float = -TOWN_HALF - WILD_NORTH + t
	var wild_middle: float = (WILD_NORTH - TOWN_HALF) / 2.0
	return [
		[Vector3(0.0, h / 2.0, TOWN_HALF), Vector3(town_long, h, t)],
		[Vector3(-TOWN_HALF, h / 2.0, 0.0), Vector3(t, h, town_long)],
		[Vector3(TOWN_HALF, h / 2.0, 0.0), Vector3(t, h, town_long)],
		[Vector3(-north_middle, h / 2.0, -TOWN_HALF), Vector3(half_north, h, t)],
		[Vector3(north_middle, h / 2.0, -TOWN_HALF), Vector3(half_north, h, t)],
		[Vector3(-WILD_HALF, h / 2.0, wild_middle), Vector3(t, h, wild_long)],
		[Vector3(WILD_HALF, h / 2.0, wild_middle), Vector3(t, h, wild_long)],
		[Vector3(0.0, h / 2.0, WILD_NORTH), Vector3(2.0 * WILD_HALF + t, h, t)],
	]


## The edges of place `id`, as hedges(): a pocket's are the four sides of its "walk".
static func hedges_of(id: String) -> Array[Array]:
	if not is_pocket(id):
		return hedges()
	var h: float = HEDGE_HEIGHT
	var t: float = HEDGE_THICKNESS
	var walk: Rect2 = of(id)["walk"]
	var middle: Vector2 = walk.get_center()
	return [
		[Vector3(middle.x, h / 2.0, walk.end.y), Vector3(walk.size.x + t, h, t)],
		[Vector3(walk.position.x, h / 2.0, middle.y), Vector3(t, h, walk.size.y + t)],
		[Vector3(walk.end.x, h / 2.0, middle.y), Vector3(t, h, walk.size.y + t)],
		[Vector3(middle.x, h / 2.0, walk.position.y), Vector3(walk.size.x + t, h, t)],
	]


## Place `id`'s town paths as [middle, size] from the origin: the three long ones and each door's (none in a pocket).
static func paths(id: String) -> Array[Array]:
	if is_pocket(id):
		return []
	var out: Array[Array] = [MAIN_PATH, CROSS_PATH, SOUTH_PATH]
	for house: Array in of(id).get("houses", []):
		var door: Vector2 = door_spot_in(id, house)
		var to_z: float = INF
		for path: Array in [CROSS_PATH, SOUTH_PATH]:
			var middle: Vector2 = path[0]
			if middle.y > door.y and absf(door.x - middle.x) < (path[1] as Vector2).x / 2.0:
				to_z = minf(to_z, middle.y)
		if is_finite(to_z):
			out.append([Vector2(door.x, (door.y + to_z) / 2.0), Vector2(1.2, to_z - door.y)])
	return out


## Where a house's door is (from the origin, on its footprint's front edge): its building's
## door across and the footprint's front (every door faces south).
static func door_spot(house: Array) -> Vector2:
	var shape: Dictionary = TownLayout.building_shape(str(house[0]))
	return (house[1] as Vector2) + Vector2(float(shape["door_x"]), float(shape["front"]))


## The door of a house of place `id` (as door_spot), from the place's own building when it has one
## (building_shape).
static func door_spot_in(id: String, house: Array) -> Vector2:
	var shape: Dictionary = building_shape(id, str(house[0]))
	return (house[1] as Vector2) + Vector2(float(shape["door_x"]), float(shape["front"]))


## The measures (TownLayout.building_shape) of building `building` in place `id`: the shared
## building's, or the place's own ("buildings" key: model, footprint, door, door_width, scale),
## with "sign" (the words over its door, "" for none), "sign_model" and "sign_at" added.
static func building_shape(id: String, building: String) -> Dictionary:
	var shape: Dictionary = TownLayout.building_shape(building).duplicate()
	var own: Dictionary = (of(id).get("buildings", {}) as Dictionary).get(building, {})
	if own.is_empty():
		return shape
	for key: String in ["model", "sign", "sign_model", "sign_at", "sign_size"]:
		if own.has(key):
			shape[key] = own[key]
	if own.has("model"):
		shape["plain"] = false
	if not ["footprint", "door", "door_width", "scale"].any(func(key: String) -> bool: return own.has(key)):
		return shape
	var grow: float = float(own.get("scale", 1.0))
	var size: Vector3 = shape["size"]
	if own.has("footprint"):
		var f: Array = own["footprint"]
		size = Vector3(float(f[0]), float(f[1]), float(f[2]))
	var door_x: float = float(shape["door_x"])
	var wall: float = float(shape["wall"])
	if own.has("door"):
		door_x = float(own["door"][0])
		wall = float(own["door"][1])
	var width: float = float(own.get("door_width", 2.0 * float(shape["half"])))
	size *= grow
	shape["size"] = size
	shape["door_x"] = door_x * grow
	shape["wall"] = wall * grow
	shape["front"] = size.z / 2.0
	shape["half"] = width * grow / 2.0
	shape["hall"] = minf(width * grow + 0.05, wall * grow + size.z / 2.0 - 0.3)
	shape["scale"] = grow
	return shape


## The painted road from one place to another on the pause menu's map, through the places between (they are joined like
## the branches of a tree, so there is one way); empty when it is the same place or not on the map.
static func map_road(from: String, to: String) -> PackedVector2Array:
	var came: Dictionary[String, String] = {from: ""}
	var next: Array[String] = [from]
	while not next.is_empty() and not came.has(to):
		var at: String = next.pop_front()
		for road: Array in MAP_ROADS:
			for way: Array in [[road[0], road[1]], [road[1], road[0]]]:
				if way[0] == at and not came.has(way[1]):
					came[way[1]] = at
					next.append(way[1])
	var out: PackedVector2Array = []
	if from == to or not came.has(to):
		return out
	var end: String = to
	while end != from:
		var start: String = came[end]
		for road: Array in MAP_ROADS:
			if (road[0] == start and road[1] == end) or (road[1] == start and road[0] == end):
				var part: PackedVector2Array = PackedVector2Array(road[2])
				if road[0] == start:
					part.reverse()
				out.append_array(part)
		end = start
	out.reverse()
	return out
