class_name WorldKitDemo
extends RefCounted
## A made-up place, "zorblax", that uses every key of the world kit (docs/world-kit.md), over a copy
## of Shellport's layout moved to ORIGIN (away from every other place): tests/story/test_world_kit.gd
## builds, walks and visits it, and tests/story/capture_place.gd takes its stills (`-- zorblax`).
## Shared models only, so it needs no files of its own.

const ID: String = "zorblax"
const ORIGIN: Vector3 = Vector3(0.0, 0.0, -250.0)
const SHOP: String = "res://assets/story/buildings/shop/outside.glb"
const TINT: Color = Color(1.0, 0.55, 0.3)
## A wall model along the edges, a clock that tells the day's time, a turning landmark, an own prop with lit
## windows and the signpost's own words.
const WALL: String = "res://assets/story/props/fence.glb"
const WALL_HEIGHT: float = 1.4
const CLOCK: String = "res://assets/story/places/hearth/clock-tower.glb"
const SPINNER: String = "res://assets/story/props/well.glb"
const SPIN: float = 90.0
const LIT: String = "res://assets/story/places/hearth/caboose.glb"
## Tinted, so its windows are its own copy, not Hearthfield's caboose's (lit with the town at home).
const LIT_TINT: Color = Color(0.9, 0.95, 1.0)
const SIGN_WORDS: Array[String] = ["Zorb Falls"]
## Its own props and trees are drawn in rows of their own on each side of this line.
const CUT: float = -16.0


## Every key of the kit, over a copy of Shellport's layout moved to ORIGIN.
static func data() -> Dictionary:
	var place: Dictionary = PlaceMaps.PLACES["shellport"].duplicate(true)
	place["origin"] = ORIGIN
	place["sea"] = []
	var shop: Dictionary = BuildingList.building("shop")
	place["buildings"] = {"gym": {"model": SHOP, "footprint": shop["footprint"], "door": shop["door"],
			"door_width": BuildingList.door_width("shop"), "scale": 1.1, "sign": "Zorblax Hall",
			"sign_model": "res://assets/story/props/sign.glb", "sign_at": Vector3(0.0, 4.2, 2.6)}}
	place["landmarks"] = [{"model": "res://assets/story/house-red.glb", "at": Vector2(-15.0, -33.0), "turn": 90.0,
			"scale": 0.6, "block": Vector3(2.6, 2.0, 3.2)},
			{"model": CLOCK, "at": Vector2(14.0, -12.0), "scale": 0.5, "clock": true},
			{"model": SPINNER, "at": Vector2(-14.0, -12.0), "spin": SPIN}]
	place["edge"] = {"model": WALL, "step": 2.0, "height": WALL_HEIGHT}
	place["signpost"] = {"words": SIGN_WORDS}
	place["cuts"] = [CUT]
	place["no_shadow"] = ["res://assets/story/props/well.glb"]
	(place["props"] as Array).append_array([
		{"model": "res://assets/story/props/well.glb", "at": Vector2(5.5, 13.2), "tint": TINT, "block": Vector3(1.7, 1.2, 1.7)},
		["bench", Vector2(-6.0, 13.6), 0.0, 1.2, TINT],
		["lamp-post", Vector2(-13.0, 6.0), 0.0, 1.25],
		{"model": LIT, "at": Vector2(15.0, 9.0), "turn": 90.0, "scale": 0.5, "tint": LIT_TINT},
	])
	(place["trees"] as Array).append_array([
		{"at": Vector2(-17.5, -27.0), "kind": "tree-pine", "size": 0.9},
		{"at": Vector2(17.5, -36.0), "kind": "bush", "block": false},
		{"at": Vector2(17.5, -47.5), "kind": "res://assets/story/tree-fruit.glb", "size": 0.8},
		{"at": Vector2(-18.0, -54.0), "kind": "style", "size": 0.6},
	])
	place["ground"] = {"path": "planks", "kerb": 0.3, "kerb_colour": Color(0.5, 0.45, 0.4),
			"colours": [Color(0.62, 0.46, 0.3), Color(0.52, 0.38, 0.24), Color(0.25, 0.18, 0.12)],
			"second": Color(0.45, 0.38, 0.3), "second_share": 0.4,
			"marks": [{"at": Vector2(0.0, 6.0), "size": Vector2(1.0, 2.5), "colour": Color(1.0, 1.0, 0.9, 0.8)}]}
	place["terrain"] = {
		"hills": [{"at": Vector2(-17.0, -19.0), "size": Vector2(5.0, 4.0), "height": 1.2}],
		"banks": [{"at": Vector2(18.0, -40.0), "size": Vector3(2.0, 0.6, 4.0)}],
		"steps": [{"at": Vector2(-6.0, -55.0), "size": Vector3(3.0, 0.2, 0.4), "count": 3}],
		"rivers": [{"points": [Vector2(-19.5, -37.5), Vector2(-13.5, -37.5)], "width": 2.4}],
		"ponds": [{"at": Vector2(16.5, -26.0), "radius": 1.6}],
	}
	place["sky"] = {"tint": {"noon": Color(0.8, 0.85, 1.2), "night": Color(0.7, 0.6, 1.0)}, "clouds": Color(0.9, 0.9, 1.0)}
	place["light"] = {"sun": Color(1.0, 0.8, 0.7), "sun_energy": 0.8, "ambient": Color(0.8, 0.9, 1.1),
			"fog_density": 0.5, "sun_turn": 20.0}
	place["ambient"] = [{"sound": "river", "at": Vector2(-16.5, -37.5), "reach": 4.0, "volume": 0.5},
			{"sound": "wind", "volume": 0.2}]
	place["music"] = {"wild": "gym"}
	place["people"] = {"tint": Color(0.8, 0.9, 1.0), "scale": 1.1, "who": {"zorbie": {"scale": 0.9, "hat": "res://assets/story/props/sign.glb"}}}
	return place
