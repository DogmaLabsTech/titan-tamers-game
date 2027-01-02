class_name DexBook
extends RefCounted
## What the Titan-dex knows, worked out from the titan data and the save: which species the player
## caught, each titan's evolution line, and the highest value of each stat (so the bars compare
## fairly). No nodes here, so the tests can check it directly.

## Stat key -> the word a young player reads next to the bar, in the order the bars show.
const STAT_NAMES: Dictionary[String, String] = {
	"hp": "Health",
	"atk": "Attack",
	"def": "Defense",
	"spd": "Speed",
}

## Stat key -> its picture (HudArt's icons).
const STAT_ICONS: Dictionary[String, String] = {"hp": "heal", "atk": "strike", "def": "guard", "spd": "next"}

## The save's list of every species the player ever had (written by Party).
const HAD_FIELD: String = "kinds_had"


## The species ids in the player's book, as a set: every kind they have, and every kind they ever had. A titan that grew
## up or was traded away stays in. Party writes the list ("kinds_had") with each change; a save from before it has none.
## titans: only needed for a save that is not in the scene tree.
static func caught_ids(save: GameSave, titans: GameTitans = null) -> Dictionary[String, bool]:
	var ids: Dictionary[String, bool] = owned_ids(save)
	var had: Variant = save.get_field(HAD_FIELD)
	if had is Array:
		for id: Variant in had:
			if id is String:
				ids[id] = true
	else:
		ids.merge(_had_before(save, titans if titans != null else GameTitans.of(save)))
	return ids


## The species ids the player has now, as a set: the save's titans and its fighters (the battle
## section's "fighters": the starter and the ones caught in the wild).
static func owned_ids(save: GameSave) -> Dictionary[String, bool]:
	var ids: Dictionary[String, bool] = {}
	for owned: GameSave.OwnedTitan in save.titans:
		ids[owned.id] = true
	ids.merge(_fighter_ids(save))
	return ids


static func _fighter_ids(save: GameSave) -> Dictionary[String, bool]:
	var ids: Dictionary[String, bool] = {}
	var fighters: Variant = save.get_field("fighters", [])
	if fighters is Array:
		for entry: Variant in fighters:
			if entry is Dictionary and (entry as Dictionary).get("id") is String:
				ids[(entry as Dictionary)["id"]] = true
	for entry: Dictionary in Daycare.entries_in(save.get_field(Daycare.FIELD)):
		if entry.get("id") is String:
			ids[entry["id"]] = true
	return ids


## What a save without the list tells of titans the player had: the starter, and what a grown fighter must have been.
## Only one that no wild place has: a wild Blazehound was never their Cinderpup. (Cards come from packs and never grow.)
static func _had_before(save: GameSave, titans: GameTitans) -> Dictionary[String, bool]:
	var ids: Dictionary[String, bool] = {}
	var fighters: Dictionary[String, bool] = _fighter_ids(save)
	if fighters.is_empty():
		return ids
	ids[BattleRules.STARTER[0]] = true
	for id: String in fighters:
		var before: GameTitans.Titan = _evolves_into(titans, id)
		while before != null and not ids.has(before.id) and DexClue.wild_places(id).is_empty():
			id = before.id
			ids[id] = true
			before = _evolves_into(titans, id)
	return ids


## The titan's whole evolution line, first stage first (just the titan when it has none).
## A loop or a missing id in the data ends the line there instead of hanging.
static func evolution_line(titans: GameTitans, id: String) -> Array[GameTitans.Titan]:
	var line: Array[GameTitans.Titan] = []
	var start: GameTitans.Titan = titans.get_titan(id)
	if start == null:
		return line
	var seen: Dictionary[String, bool] = {start.id: true}
	var first: GameTitans.Titan = start
	var before: GameTitans.Titan = _evolves_into(titans, first.id)
	while before != null and not seen.has(before.id):
		seen[before.id] = true
		first = before
		before = _evolves_into(titans, first.id)
	seen = {}
	var step: GameTitans.Titan = first
	while step != null and not seen.has(step.id):
		seen[step.id] = true
		line.append(step)
		step = titans.get_titan(step.evolves_to) if not step.evolves_to.is_empty() else null
	return line


## The species that evolves into `id`, or null.
static func _evolves_into(titans: GameTitans, id: String) -> GameTitans.Titan:
	for t: GameTitans.Titan in titans.all():
		if t.evolves_to == id:
			return t
	return null


## The value of one stat ("hp", "atk", "def" or "spd") for a titan.
static func stat(t: GameTitans.Titan, key: String) -> int:
	match key:
		"hp":
			return t.hp
		"atk":
			return t.atk
		"def":
			return t.def
		"spd":
			return t.spd
	push_warning("DexBook: unknown stat " + key)
	return 0


## Stat key -> the highest value any titan has (at least 1, so a bar never divides by zero).
static func stat_maxes(titans: GameTitans) -> Dictionary[String, int]:
	var maxes: Dictionary[String, int] = {}
	for key: String in STAT_NAMES:
		maxes[key] = 1
		for t: GameTitans.Titan in titans.all():
			maxes[key] = maxi(maxes[key], stat(t, key))
	return maxes


## The biggest font size from `largest` down to `smallest` at which `text` fits in `width` pixels
## in the game's font (so a long name shrinks instead of being cut off).
static func fitting_font_size(text: String, width: float, largest: int, smallest: int) -> int:
	var font: Font = ThemeDB.get_project_theme().default_font if ThemeDB.get_project_theme() != null else ThemeDB.fallback_font
	var size: int = largest
	while size > smallest and font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x > width:
		size -= 1
	return size


## "fire" -> "Fire".
static func type_name(type: String) -> String:
	return type.capitalize()
