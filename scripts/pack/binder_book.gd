class_name BinderBook
extends RefCounted
## What the card binder shows, worked out from the titan data and the save: its slots, how many cards
## of each titan the player has and in which versions, the pages, and which cards are new. Cards are
## only for collecting (the save's titans: GameSave.OwnedTitan, one entry per card); fights never
## read them. No nodes here, so the tests can check it directly.
## "New" lives in one field of the save, NEW_FIELD: a list of titan ids. A pack adds its cards there
## in its own write (PackOpening); the binder takes them off once their page has been shown. A save
## without the field has nothing new, and looking at its binder writes nothing.

## The save field that holds the ids of cards got and not yet seen in the binder.
const NEW_FIELD: String = "cards_new"
## Slots on one page: two rows of five.
const COLUMNS: int = 5
const ROWS: int = 2
const PER_PAGE: int = COLUMNS * ROWS


## The binder's slots in Titan-dex order: every titan that can come from a pack, and any other titan
## the player has a card of (such as one from a trade or the Fusion Lab).
static func slots(titans: GameTitans, save: GameSave) -> Array[GameTitans.Titan]:
	var owned: Dictionary[String, int] = counts(save)
	var list: Array[GameTitans.Titan] = []
	for t: GameTitans.Titan in titans.all_with(owned):
		if t.in_packs or owned.has(t.id):
			list.append(t)
	return list


## Titan id -> how many cards of it the save holds (doubles counted).
static func counts(save: GameSave) -> Dictionary[String, int]:
	var out: Dictionary[String, int] = {}
	for card: GameSave.OwnedTitan in save.titans:
		out[card.id] = out.get(card.id, 0) + 1
	return out


## Version -> how many cards of titan `id` the save holds in it, plainest first (PackPrints.VERSIONS;
## a version this game does not know shows as Normal, as CardView draws it).
static func versions_of(save: GameSave, id: String) -> Dictionary[String, int]:
	var found: Dictionary[String, int] = {}
	for card: GameSave.OwnedTitan in save.titans:
		if card.id == id:
			var look: String = card.card_version if PackPrints.rank(card.card_version) >= 0 else "normal"
			found[look] = found.get(look, 0) + 1
	var ordered: Dictionary[String, int] = {}
	for look: String in PackPrints.VERSIONS:
		if found.has(look):
			ordered[look] = found[look]
	return ordered


## The most special version of titan `id` the player has ("normal" when none).
static func best_version(save: GameSave, id: String) -> String:
	var looks: Dictionary[String, int] = versions_of(save, id)
	return looks.keys()[-1] if not looks.is_empty() else "normal"


## How many of these slots the player has at least one card of.
static func collected(slot_list: Array[GameTitans.Titan], owned: Dictionary[String, int]) -> int:
	var n: int = 0
	for t: GameTitans.Titan in slot_list:
		if owned.get(t.id, 0) > 0:
			n += 1
	return n


## How many pages `slot_count` slots fill (at least one, so an empty binder still opens).
static func page_count(slot_count: int) -> int:
	return maxi(1, ceili(float(slot_count) / PER_PAGE))


## The slots on page `page` (from 0).
static func page_slots(slot_list: Array[GameTitans.Titan], page: int) -> Array[GameTitans.Titan]:
	return slot_list.slice(page * PER_PAGE, (page + 1) * PER_PAGE)


## The ids of cards not yet seen in the binder, as a set. Anything in the field that is not a text id
## is left out here and kept in the save as it is (a field that is not a list too).
static func new_ids(save: GameSave) -> Dictionary[String, bool]:
	var out: Dictionary[String, bool] = {}
	var raw: Variant = save.get_field(NEW_FIELD, [])
	if raw is Array:
		for id: Variant in raw:
			if id is String:
				out[id] = true
	return out


## Marks these cards as new (not written until save_game()). Each id is listed once.
static func add_new(save: GameSave, ids: PackedStringArray) -> void:
	var list: Array = _field_list(save)
	for id: String in ids:
		if not list.has(id):
			list.append(id)
	save.set_field(NEW_FIELD, list)


## Takes these ids off the new list (not written until save_game()). True when the list changed, so
## the caller knows whether there is anything to write; a save without the field stays without it.
static func mark_seen(save: GameSave, ids: PackedStringArray) -> bool:
	var raw: Variant = save.get_field(NEW_FIELD)
	if not raw is Array:
		return false  # Missing, or not a list (an edited file): left as it is.
	var list: Array = (raw as Array).duplicate()
	var kept: Array = []
	for id: Variant in list:
		if not (id is String and ids.has(id)):
			kept.append(id)
	if kept.size() == list.size():
		return false
	save.set_field(NEW_FIELD, kept)
	return true


## A copy of the field as a list: [] when it is missing or not a list (the file may have been edited).
static func _field_list(save: GameSave) -> Array:
	var raw: Variant = save.get_field(NEW_FIELD, [])
	if raw is Array:
		return (raw as Array).duplicate()
	if raw != null:
		push_warning("BinderBook: the save's %s is not a list; starting it again" % NEW_FIELD)
	return []
