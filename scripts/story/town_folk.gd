class_name TownFolk
extends Node3D
## Passers-by: three pairs in each town who stand and chat, so it feels lived in (StoryLife.place_people puts them
## there). Those a quest's file or passers-by.json gives a name have something to say (QuestBook.PASSER_BY); the others have
## no lines and no Talk button. They take turns talking, and stop to look and wave when the tamer
## comes by (PersonLife). They stand beside the main road, clear of it, of the doors and the story's own people, and no two near
## each other share a model. Taking a pair out of PAIRS is all it takes to have fewer.

## Their ids start with this; the rest is the place, the pair and which of the two ("folk_hearthfield_0a").
const ID: String = "folk_"
## Half the way between the two of a pair (m).
const APART: float = 0.58
## Seconds one of them talks before the other does, and how near (m) the tamer comes before both stop.
const TURN: Vector2 = Vector2(3.2, 6.5)
const HUSH: float = 4.6
## They wave at a tamer this near (m): one who walks by on the road.
const GREET: float = 4.15
## Place: [[middle (x, z from the place's middle), the turn of the line between them (degrees),
## [model, skin, hair, bottom, {parts}, their main piece's colour], the same for the other]].
const PAIRS: Dictionary[String, Array] = {
	"hearthfield": [
		[Vector2(-3.7, -8.20), 5.0, ["puffs_girl", "deep", "black", "", {"top": "8a5aa0", "extra": "f2a7b8", "socks": "f2a7b8"}, "f2c14e"],
				["crop_boy", "tan", "dark", "d8c49a", {"under": "2f3f5e", "wears": ["hair_b", "scarf"]}, "c8402f"]],
		[Vector2(5.1, -8.30), -4.0, ["bun_lady", "honey", "chestnut", "5a4a6e", {"wears": ["shawl"]}, "d9776a"],
				["neat_man", "brown", "black", "2f3a4e", {}, "d9a63c"]],
		[Vector2(-10.6, 0.25), 4.0, ["bob_girl", "fair", "ginger", "", {"wears": ["hair_b", "bag"]}, "6fa8dc"],
				["curls_boy", "brown", "black", "6a5a44", {"shoes": "f6eedd", "wears": ["scarf"]}, "e8894a"]],
	],
	"shellport": [
		[Vector2(3.8, -6.40), 4.0, ["girl", "honey", "chestnut", "f3ead6", {"extra": "f4d06f", "socks": "2f4a6e", "wears": ["back"]}, "e04f62"],
				["cap_boy", "deep", "black", "e8e0d0", {"wears": ["bag"]}, "e8745a"]],
		[Vector2(3.8, 0.60), -4.0, ["beard_man", "fair", "ginger", "4a5a6e", {"wears": ["hat"]}, "4f86a8"],
				["short_lady", "brown", "black", "e8e0d0", {"wears": ["hair_b"]}, "6aa0b8"]],
		[Vector2(-7.0, 0.30), 4.0, ["puffs_girl", "tan", "dark", "", {"top": "c8463a", "extra": "3fa09a", "socks": "3fa09a", "wears": ["bag"]}, "e8b23a"],
				["curl_granny", "honey", "silver", "2f3f5e", {"extra": "2f6f86", "wears": ["hair_b"]}, "c8503a"]],
	],
	"cinder-hollow": [
		[Vector2(-3.9, -7.70), 5.0, ["waves_girl", "tan", "black", "", {"extra": "f0c05a", "wears": ["bag"]}, "d9574a"],
				["curtains_boy", "fair", "straw", "6a4a3c", {"wears": ["back"]}, "e0a04a"]],
		[Vector2(3.9, 0.60), -4.0, ["knit_grandpa", "fair", "white", "", {"extra": "a8433a"}, "6a5a4c"],
				["bob_girl", "deep", "black", "", {"wears": ["back"]}, "f0a03c"]],
		[Vector2(-4.4, 4.50), 4.0, ["neat_man", "tan", "ginger", "5a4a40", {"wears": ["hair_b", "back"]}, "a8583c"],
				["puffs_girl", "peach", "ginger", "", {"top": "f0d8a8", "extra": "e8c25a", "socks": "e8c25a", "wears": ["back", "scarf"]}, "3f7a5a"]],
	],
	"galecrest": [
		[Vector2(-3.9, -6.30), 4.0, ["bun_granny", "tan", "silver", "e0cfa8", {"wears": ["bag"]}, "c9503f"],
				["boy", "fair", "straw", "d8b878", {"wears": ["shawl"]}, "3f6fb0"]],
		[Vector2(3.9, 1.80), -5.0, ["beard_man", "brown", "black", "3a4a6e", {"wears": ["bag"]}, "8cc4e0"],
				["wave_lady", "peach", "ginger", "e8dcc0", {"wears": ["shawl"]}, "2f7f6f"]],
		[Vector2(-3.9, 2.60), 4.0, ["crop_boy", "honey", "chestnut", "8a8a94", {"under": "f0c05a", "wears": ["back"]}, "6a4a8a"],
				["bob_girl", "brown", "black", "", {"top": "f3e2b8", "trim": "f3e2b8", "wears": ["shawl"]}, "2f8f7a"]],
	],
	"starfall-summit": [
		[Vector2(3.9, -7.00), 5.0, ["waves_girl", "deep", "black", "", {"extra": "f3cf5e"}, "9a7fd8"],
				["boy", "peach", "ginger", "3e4260", {"wears": ["back"]}, "6fb0d8"]],
		[Vector2(3.9, 3.50), -4.0, ["curl_granny", "tan", "white", "8f6bb8", {"extra": "5a4a9a", "wears": ["hair_b", "scarf", "hat"]}, "f0c86a"],
				["cap_boy", "honey", "dark", "f0ead8", {"top": "c8b8f0", "wears": ["hair_b"]}, "2a2f5e"]],
		[Vector2(-4.0, 0.60), 4.0, ["short_lady", "deep", "black", "4a3f6e", {"wears": ["scarf", "hat"]}, "e89ab0"],
				["knit_grandpa", "peach", "straw", "7a3f5a", {"wears": ["bag", "hat"]}, "d8dcea"]],
	],
}

## The two of each pair, in PAIRS' order.
var pairs: Array[Array] = []
var _next: PackedFloat32Array = []
var _talker: PackedInt32Array = []
var _tamer: Node3D
var _story: StoryLife
var _dice := RandomNumberGenerator.new()


## The passers-by of `place` for StoryLife's world, or null when it has none.
static func make(place: String, story: StoryLife) -> TownFolk:
	if not PAIRS.has(place):
		return null
	var out := TownFolk.new()
	out.name = "TownFolk_" + place
	out._tamer = story.tamer
	out._story = story
	out._dice.seed = hash(place)
	for i: int in PAIRS[place].size():
		var pair: Array[StoryFigure] = []
		for k: int in 2:
			var id: String = "%s%s_%d%s" % [ID, place, i, "ab"[k]]
			var figure: StoryFigure = story.make_figure(id, {"area": place, "tint": "#" + str(PAIRS[place][i][2 + k][5])})
			out.add_child(figure)
			if figure.life != null:
				figure.life.greet = GREET
			pair.append(figure)
		out.pairs.append(pair)
		out._next.append(out._dice.randf_range(0.0, TURN.y))
		out._talker.append(i % 2)
	return out


## The look of passer-by `id`, as PeopleLooks.LOOKS has it ([] when there is no such one).
static func look(id: String) -> Array:
	var parts: PackedStringArray = id.trim_prefix(ID).split("_")
	if not id.begins_with(ID) or parts.size() != 2 or not PAIRS.has(parts[0]):
		return []
	var i: int = int(parts[1].left(-1))
	return (PAIRS[parts[0]][i][3 if parts[1].ends_with("b") else 2] as Array).slice(0, 5) if i < PAIRS[parts[0]].size() else []


## The passer-by with this id (null: not here).
func who(id: String) -> StoryFigure:
	for pair: Array in pairs:
		for figure: StoryFigure in pair:
			if figure.id == id:
				return figure
	return null


## The colour passer-by `id` wears ("#ffffff" when there is no such one).
static func tint(id: String) -> String:
	if look(id).is_empty():
		return "#ffffff"
	var parts: PackedStringArray = id.trim_prefix(ID).split("_")
	return "#" + str(PAIRS[parts[0]][int(parts[1].left(-1))][3 if parts[1].ends_with("b") else 2][5])


## Where the two of pair `i` stand (x, z from the place's middle).
static func spots(place: String, i: int) -> Array[Vector2]:
	var pair: Array = PAIRS[place][i]
	var half: Vector2 = Vector2(APART, 0.0).rotated(deg_to_rad(float(pair[1])))
	return [(pair[0] as Vector2) - half, (pair[0] as Vector2) + half]


func _ready() -> void:
	var place: String = str(name).trim_prefix("TownFolk_")
	for i: int in pairs.size():
		var at: Array[Vector2] = spots(place, i)
		for k: int in 2:
			var here: Vector3 = _ground(place, at[k])
			var figure: StoryFigure = pairs[i][k]
			figure.stand_at(Vector2(here.x, here.z))
			figure.face(_ground(place, at[1 - k]))
			# Turned a little out to the street, so their faces show.
			figure.rotation.y += deg_to_rad(28.0 if k == 1 else -28.0)
			figure.set_meta(&"turned", figure.rotation.y)


static func _ground(place: String, at: Vector2) -> Vector3:
	return Vector3(at.x, 0.0, at.y) if place == GamePlaces.HEARTHFIELD else PlaceMaps.world(place, at)


func _process(delta: float) -> void:
	# Whom the tamer talks with now moves with their own words.
	var speaking: Node3D = _story.screen.camera().talk_with if is_instance_valid(_story) else null
	for i: int in pairs.size():
		var one: StoryFigure = pairs[i][0]
		if one.life == null or not one.life.awake:
			continue
		if is_instance_valid(_tamer) and one.global_position.distance_to(_tamer.global_position) > HUSH:
			for figure: StoryFigure in pairs[i]:
				figure.rotation.y = lerp_angle(figure.rotation.y, figure.get_meta(&"turned"), minf(1.0, delta * 3.0))
		if is_instance_valid(_tamer) and one.global_position.distance_to(_tamer.global_position) < HUSH:
			if speaking == null or not pairs[i].has(speaking):
				_say(i, -1)
			_next[i] = 1.5
			continue
		_next[i] -= delta
		if _next[i] <= 0.0:
			_next[i] = _dice.randf_range(TURN.x, TURN.y)
			_talker[i] = 1 - _talker[i]
			_say(i, _talker[i])


## Only number `who` of pair `i` talks (-1: neither).
func _say(i: int, who: int) -> void:
	for k: int in 2:
		var figure: StoryFigure = pairs[i][k]
		var talking: bool = figure.player != null and figure.player.current_animation == StoryFigure.TALK
		if talking != (k == who):
			figure.talk(k == who)
