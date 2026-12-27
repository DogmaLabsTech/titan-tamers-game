class_name DexWhere
extends RefCounted
## Where a titan can be found, from the game's own data and nowhere else: the wild areas it lives in (PlaceMaps, BattleRules,
## StoryLife) with its levels there, and the other ways to get it.

const NEAR: String = "near %s"
const LEVELS: String = "Level %d to %d"
const PACKS: String = "In card packs"
const LAB: String = "Made in the Fusion Lab from %s and %s"
const FIRST: String = "Your very first titan!"
const GROWS_FROM: String = "Grows from %s at level %d"
const NOWHERE: String = "Nobody has seen it in the wild. Keep looking!"


## A place it lives in.
class Spot:
	extends RefCounted
	var place: String
	## The road there is open.
	var open: bool = false
	## The lowest and the highest it is met at.
	var levels: Vector2i = Vector2i.ZERO

	func wild() -> String:
		return GamePlaces.wild_name(place)


## Every place whose wild area has it, in story order. The rare ones that come out after the ending: only then.
static func spots(node: Node, t: GameTitans.Titan) -> Array[Spot]:
	var save: GameSave = GameSave.of(node)
	var badges: Array[String] = words(save.get_field("badges"))
	var flags: Array[String] = words(save.get_field("flags"))
	var found: Array[Spot] = []
	for place: String in GamePlaces.ORDER:
		var levels := Vector2i(mini(WildLife.GRASS_LEVELS.x, WildLife.WANDER_LEVELS.x), maxi(WildLife.GRASS_LEVELS.y, WildLife.WANDER_LEVELS.y))
		var here: bool = DexClue.wild_places(t.id).has(place)
		if here and PlaceMaps.PLACES.has(place):
			levels = PlaceMaps.PLACES[place].get("levels", levels)
		elif not here and flags.has(StoryLife.GAME_COMPLETE) and StoryLife.AFTER_GAME_WILDS.has(place) \
				and (StoryLife.AFTER_GAME_WILDS[place]["pool"] as Array).has(t.id):
			here = true
			levels = StoryLife.AFTER_GAME_WILDS[place]["levels"]
		if here:
			var spot := Spot.new()
			spot.place = place
			spot.levels = levels
			spot.open = GamePlaces.is_open(place, badges, flags)
			found.append(spot)
	# Behind the star gates, once they are open.
	for place: String in GamePlaces.BEYOND:
		if not GamePlaces.is_open(place, badges, flags) or not DexClue.lives_beyond(t.id, place):
			continue
		var spot := Spot.new()
		spot.place = place
		var data: Dictionary = PlaceMaps.of(place)
		spot.levels = data["levels"] if (data["pool"] as Array).has(t.id) else Vector2i.ONE * int(data["guardian"]["level"])
		spot.open = true
		found.append(spot)
	return found


## Why the road to a closed place is closed ("" when it is open).
static func why_closed(node: Node, place: String) -> String:
	var save: GameSave = GameSave.of(node)
	return GamePlaces.why_closed(place, words(save.get_field("badges")), words(save.get_field("flags")))


## The other ways to get it, a few words each.
static func other_ways(node: Node, t: GameTitans.Titan, caught: Dictionary[String, bool]) -> PackedStringArray:
	var ways: PackedStringArray = []
	if t.id == str(BattleRules.STARTER[0]):
		ways.append(FIRST)
	for before: GameTitans.Titan in GameTitans.of(node).all():
		if before.evolves_to == t.id:
			ways.append(GROWS_FROM % [before.name if caught.has(before.id) else DexDetail.UNKNOWN, before.evolves_at_level])
	if not t.fused_from.is_empty():
		ways.append(LAB % _names(node, t.fused_from))
	if t.in_packs:
		ways.append(PACKS)
	return ways


static func _names(node: Node, ids: PackedStringArray) -> Array[String]:
	var found: Array[String] = []
	for id: String in ids:
		found.append(GameTitans.of(node).get_titan(id).name)
	return found


## A list of words from the save, whatever stands there.
static func words(raw: Variant) -> Array[String]:
	var found: Array[String] = []
	if raw is Array:
		for one: Variant in raw as Array:
			if one is String:
				found.append(one as String)
	return found
