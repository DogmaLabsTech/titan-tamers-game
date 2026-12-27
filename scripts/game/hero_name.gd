class_name HeroName
extends RefCounted
## The hero's name: what the player typed at the start of Story Mode (HeroNameScreen), kept in the save as the field
## `hero_name`. An older save without a name opens as usual and is never asked; Settings can give it one. Lines of
## the story say it with HERO (data/story/README.md); the credits thank the player by it, and Multiplayer offers it as their name.

const FIELD: String = "hero_name"
## The name of a player who left it blank: what the island's people called everyone before names.
const FALLBACK: String = "Tamer"
const LONGEST: int = Party.NAME_LONGEST
## Stands for the name in a line of the story.
const HERO: String = "{hero}"


## A name fit to keep and to show: one line of printable letters, single spaces, at most LONGEST long.
## "" when nothing is left.
static func clean(raw: String) -> String:
	var kept: String = ""
	for letter: String in raw:
		if letter.unicode_at(0) < 32 or letter.unicode_at(0) == 127 or letter in ["{", "}"]:
			letter = " "
		if letter != " " or not kept.ends_with(" "):
			kept += letter
	return kept.strip_edges().left(LONGEST).strip_edges()


## Has this save a name yet?
static func is_set(save: GameSave) -> bool:
	return not _saved(save).is_empty()


## The hero's name now (FALLBACK when the save has none).
static func of(save: GameSave) -> String:
	var name: String = _saved(save)
	return name if not name.is_empty() else FALLBACK


static func _saved(save: GameSave) -> String:
	var raw: Variant = save.get_field(FIELD, "")
	return clean(raw) if raw is String else ""


## Keeps `raw` as the hero's name and writes the save (blank: FALLBACK, so nobody is asked twice).
static func keep(party: Party, raw: String) -> Error:
	var name: String = clean(raw)
	if name.is_empty():
		name = FALLBACK
	return party.persist_with(func(save: GameSave) -> void: save.set_field(FIELD, name))


## `text` with the hero's name put in.
static func fill(text: String, save: GameSave) -> String:
	return text.replace(HERO, of(save))
