class_name DexClue
extends RefCounted
## What the book says about a titan not caught yet: where to look for it. It tells only what the player can find out
## anyway: the wild places they can already go to (PlaceMaps, BattleRules), and the titans of theirs that turn into it.
## Never its name or its type.

const IN_WILD: String = "Look in the tall grass of %s, near %s."
const BEYOND_GATE: String = "Look behind the star gate, in %s."
const FAR: String = "It lives far down the road, in a place you have not been to yet."
const GROWS: String = "Your %s turns into it at level %d!"
## (For one they had and do not have now.)
const GROWS_NOT_YOURS: String = "%s turns into it at level %d!"
const GROWS_FROM: String = "It grows from another titan you have not met yet."
const NOWHERE: String = "Nobody has seen it in the wild. Keep going on your adventure!"
## The painted home (DexLook.HOME) a place's wild area looks like: the place's, whatever titan is asked for.
const PICTURES: Dictionary[String, String] = {
	"hearthfield": "nature", "shellport": "water", "cinder-hollow": "fire", "galecrest": "storm", "starfall-summit": "cosmic",
	"lantern-hollow": "nature", "moonwater-cove": "water", "thunder-shelf": "storm", "ember-deep": "fire", "star-garden": "cosmic",
}

## In words.
var words: String = NOWHERE
## What the page shows with them (DexBlank.picture).
var picture: String = DexBlank.UNKNOWN


static func _make(text: String, seen: String) -> DexClue:
	var clue := DexClue.new()
	clue.words = text
	clue.picture = seen
	return clue


static func of(node: Node, t: GameTitans.Titan, caught: Dictionary[String, bool]) -> DexClue:
	for before: GameTitans.Titan in GameTitans.of(node).all():
		if before.evolves_to == t.id and caught.has(before.id):
			return _make((GROWS if DexBook.owned_ids(GameSave.of(node)).has(before.id) else GROWS_NOT_YOURS) % [before.name, before.evolves_at_level], DexBlank.PRINTS)
	var lives: Array[String] = wild_places(t.id)
	var save: GameSave = GameSave.of(node)
	var flags: Array[String] = _words(save.get_field("flags"))
	# (The rare ones that come out after the ending: told only then.)
	if flags.has(StoryLife.GAME_COMPLETE):
		for place: String in StoryLife.AFTER_GAME_WILDS:
			if (StoryLife.AFTER_GAME_WILDS[place]["pool"] as Array).has(t.id):
				lives.append(place)
	for place: String in lives:
		if GamePlaces.is_open(place, _words(save.get_field("badges")), flags):
			return _make(IN_WILD % [GamePlaces.PLACES[place]["wild"], GamePlaces.title(place)], PICTURES.get(place, DexBlank.UNKNOWN))
	for place: String in GamePlaces.BEYOND:
		if GamePlaces.is_open(place, _words(save.get_field("badges")), flags) and lives_beyond(t.id, place):
			return _make(BEYOND_GATE % GamePlaces.title(place), PICTURES.get(place, DexBlank.UNKNOWN))
	if not lives.is_empty():
		return _make(FAR, DexBlank.UNKNOWN)
	for before: GameTitans.Titan in GameTitans.of(node).all():
		if before.evolves_to == t.id:
			return _make(GROWS_FROM, DexBlank.UNKNOWN)
	return DexClue.new()


## True when this titan lives in `place`, behind a star gate: in its wild pool, or as its guardian.
static func lives_beyond(id: String, place: String) -> bool:
	var data: Dictionary = PlaceMaps.of(place)
	return (data.get("pool", []) as Array).has(id) or str((data.get("guardian", {}) as Dictionary).get("titan", "")) == id


## The places whose wild area has this titan, in story order.
static func wild_places(id: String) -> Array[String]:
	var found: Array[String] = []
	for place: String in GamePlaces.ORDER:
		var pool: Array = BattleRules.WILD_POOL
		if PlaceMaps.PLACES.has(place):
			pool = PlaceMaps.PLACES[place].get("pool", [])
		if pool.has(id):
			found.append(place)
	return found


## A list of words from the save, whatever stands there.
static func _words(raw: Variant) -> Array[String]:
	var found: Array[String] = []
	if raw is Array:
		for one: Variant in raw as Array:
			if one is String:
				found.append(one as String)
	return found
