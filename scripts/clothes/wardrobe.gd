class_name Wardrobe
extends RefCounted
## The player's clothes: what is theirs and what the hero wears. No nodes here, so the tests can check it directly. Party holds one
## (`party.clothes`) and writes it with everything else; how clothes look on him is HeroClothes', what there is ClothesList's.
##
## In the save: "clothes": {"owned": ["trail-cap", ...], "worn": {"hat": "trail-cap--berry", "shirt": "shirt-sea"}}. A slot that is not there is his
## own. A save without the field, or with a broken one, has him in his own clothes. What this version does not know (a ware of a
## later game) is kept and written back, not worn. Buying pays, adds and puts on in one write.

const FIELD: String = "clothes"
const OUTFITS: int = 3
const NOT_SAVED: String = "This could not be saved, so nothing was paid."
const TOO_FEW: String = "You need %d more coins."
const HAVE_IT: String = "That is already yours."
const NO_SUCH: String = "The shop does not have that."

## The wares that are the player's (ids without a colour).
var owned: Array[String] = []
## slot -> id.
var worn: Dictionary[String, String] = {}
## Entries this version cannot use, written back unchanged.
var _owned_unknown: Array = []
var _worn_unknown: Dictionary = {}
var _extra: Dictionary = {}
## A field of the wrong kind, kept until there is something of this game's to put there (null: none).
var _raw: Variant = null
## As the file was last read or written, to merge another copy's changes.
var _base_worn: Dictionary[String, String] = {}
## While writing, keep the whole outfit together even if another copy changed the file.
var _keeping: Dictionary = {}
var _dressing: bool = false


static func read(save: GameSave) -> Wardrobe:
	var out := Wardrobe.new()
	var raw: Variant = save.get_field(FIELD)
	if raw is Dictionary:
		var data: Dictionary = raw
		out._extra = data.duplicate()
		out._extra.erase("owned")
		out._extra.erase("worn")
		var list: Variant = data.get("owned", [])
		for id: Variant in list if list is Array else []:
			if id is String and ClothesList.WARES.has(id):
				if not out.owned.has(id):
					out.owned.append(id)
			else:
				out._owned_unknown.append(id)
		var on: Variant = data.get("worn", {})
		if on is Dictionary:
			for slot: Variant in on:
				var id: Variant = on[slot]
				if out._can_wear(slot, id):
					out.worn[slot] = id
				else:
					out._worn_unknown[slot] = id
	elif raw != null:
		push_warning("Wardrobe: the save's clothes are not ones this game knows; they are kept as they are")
		out._raw = raw
	out.saved()
	return out


func has(id: String) -> bool:
	return owned.has(ClothesList.base(id))


func _can_wear(slot: Variant, id: Variant) -> bool:
	return slot is String and id is String and ClothesList.SLOTS.has(slot) and ClothesList.is_real(id) \
			and ClothesList.slot(id) == slot and has(id)


## Is `id` (in this very colour) what he wears? "" with a slot: his own there.
func wears(slot: String, id: String) -> bool:
	return worn.get(slot, "") == id


## Why `id` cannot be bought ("" when it can).
static func problem(party: Party, id: String) -> String:
	if not ClothesList.has(id):
		return NO_SUCH
	if party.clothes.has(id):
		return HAVE_IT
	if party.coins < ClothesList.price(id):
		return TOO_FEW % (ClothesList.price(id) - party.coins)
	return ""


## Buys `id` (a hat in the colour asked for, all its colours are the player's), puts it on and writes the save. "" when it
## worked, else why not (and nothing changed).
static func buy(party: Party, id: String) -> String:
	var why: String = problem(party, id)
	if not why.is_empty():
		return why
	var me: Wardrobe = party.clothes
	var before: Dictionary[String, String] = me.worn.duplicate()
	var cost: int = ClothesList.price(id)
	me.owned.append(ClothesList.base(id))
	me._put_on(ClothesList.slot(id), id)
	party.coins -= cost
	if party.persist() == OK:
		HeroClothes.outfit = me.worn
		return ""
	me.owned.erase(ClothesList.base(id))
	me.worn = before
	party.coins += cost
	party.put()  # Out of the save's memory too.
	return NOT_SAVED


## Puts on something that is the player's ("": his own in that slot) and writes the save. False: not theirs, or not saved.
static func wear(party: Party, slot: String, id: String) -> bool:
	var me: Wardrobe = party.clothes
	if not id.is_empty() and not me._can_wear(slot, id):
		return false
	if me.wears(slot, id):
		return true
	var before: Dictionary[String, String] = me.worn.duplicate()
	me._put_on(slot, id)
	if party.persist() == OK:
		HeroClothes.outfit = me.worn
		return true
	me.worn = before
	party.put()
	return false


func _put_on(slot: String, id: String) -> void:
	_worn_unknown.erase(slot)
	worn = worn.duplicate()  # (The hero goes by the one before, HeroClothes.outfit, until this one is written.)
	if id.is_empty():
		worn.erase(slot)
	else:
		worn[slot] = id


# ---- kept outfits ----

## "outfits" holds one copy of worn per place ("1", "2", "3"). Leave what a later game wrote alone.
func _outfits() -> Dictionary:
	var all: Variant = _extra.get("outfits")
	return all if all is Dictionary else {}


func kept(number: int) -> bool:
	return number >= 1 and number <= OUTFITS and _outfits().has(str(number))


## null for an empty place or an outfit he cannot wear. An empty dictionary is his own clothes.
func outfit(number: int) -> Variant:
	var raw: Variant = _outfits().get(str(number))
	if not kept(number) or not raw is Dictionary:
		return null
	var on: Dictionary[String, String] = {}
	for slot: Variant in raw:
		if not _can_wear(slot, raw[slot]):
			return null
		on[slot] = raw[slot]
	return on


## Only what he wears, never what he tried on.
static func keep_outfit(party: Party, number: int) -> bool:
	var me: Wardrobe = party.clothes
	if number < 1 or number > OUTFITS:
		return false
	for slot: String in me.worn:
		if not me._can_wear(slot, me.worn[slot]):
			return false
	me._keeping[str(number)] = me.worn.duplicate()
	var saved_ok: bool = party.persist() == OK
	me._keeping.clear()
	if not saved_ok:
		party.save.load_game()  # Even the first outfit, when there was no clothes field to put back.
	return saved_ok


static func wear_outfit(party: Party, number: int) -> bool:
	var me: Wardrobe = party.clothes
	var on: Variant = me.outfit(number)
	if on == null:
		return false
	if me.worn == on:
		return true
	var before: Dictionary[String, String] = me.worn
	me.worn = on
	me._dressing = true
	var saved_ok: bool = party.persist() == OK
	me._dressing = false
	if saved_ok:
		HeroClothes.outfit = me.worn
	else:
		me.worn = before
		party.put()
	return saved_ok


# ---- the save ----

## Sets the field (Party._put). A save that never had any clothes gains none.
func put(save: GameSave) -> void:
	if owned.is_empty() and worn.is_empty() and _owned_unknown.is_empty() and _worn_unknown.is_empty() and _extra.is_empty() and _keeping.is_empty():
		return  # Nothing of ours: whatever is there stays.
	var data: Dictionary = _extra.duplicate()
	if not _keeping.is_empty():
		data["outfits"] = _outfits().merged(_keeping, true)
	data["owned"] = (owned as Array) + _owned_unknown
	var on: Dictionary = _worn_unknown.duplicate()
	on.merge(worn, true)
	data["worn"] = on
	save.set_field(FIELD, data)


## The write worked (or the file was just read).
func saved() -> void:
	_base_worn = worn.duplicate()
	if not _keeping.is_empty():
		_extra["outfits"] = _outfits().merged(_keeping, true)


## Another copy of the game wrote the file first: what either bought is the player's; what he wears is this copy's where
## it changed here, else the file's.
func merge(theirs: Wardrobe) -> void:
	for id: String in theirs.owned:
		if not owned.has(id):
			owned.append(id)
	for slot: String in ClothesList.SLOTS:
		if not _dressing and worn.get(slot, "") == _base_worn.get(slot, ""):
			if theirs.worn.has(slot):
				worn[slot] = theirs.worn[slot]
			else:
				worn.erase(slot)
	_owned_unknown = theirs._owned_unknown
	_worn_unknown = theirs._worn_unknown
	_extra = theirs._extra
	_raw = theirs._raw
