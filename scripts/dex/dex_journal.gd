class_name DexJournal
extends RefCounted
## The first fight with each kind, the first day one was caught, and the player's counts and best levels.
## One book per save. A pack, a trade or a titan growing up is never a catch.

const FIELD: String = "journal"
const WEATHER: Dictionary[String, String] = {Weather.CLEAR: "clear", Weather.RAIN: "rainy", Weather.SNOW: "snowy"}

var _notes: Dictionary = {}
var _base: Dictionary[String, int] = {}
var _started: bool = false


static func read(save: GameSave) -> DexJournal:
	var book := DexJournal.new()
	book.saved(save)
	# An old save can tell us a level, but not how a fighter came to us.
	var fighters: Variant = save.get_field("fighters")
	if fighters is Array:
		book._earlier(fighters)
	book._earlier(Daycare.entries_in(save.get_field(Daycare.FIELD)))
	# A fighter that grew or went away can be just a name now. A card alone tells us nothing.
	var had: Variant = save.get_field(DexBook.HAD_FIELD)
	if had is Array:
		var owned: Dictionary[String, bool] = DexBook.owned_ids(save)
		for id: Variant in had:
			if id is String and not owned.has(id) and not book._notes.has(id):
				book._notes[id] = {"earlier": true}
	return book


func _earlier(fighters: Array) -> void:
	for f: Variant in fighters:
		if not f is Dictionary or not f.get("id") is String:
			continue
		var id: String = f["id"]
		if not _notes.has(id) and f.get("uid") != "starter":
			_notes[id] = {"earlier": true}
		var level: int = _number(f.get("level"))
		if level <= BattleRules.MAX_LEVEL:
			_best(id, level)


static func _number(value: Variant) -> int:
	return int(value) if (value is int or value is float) and value > 0 and value < 1e12 else 0


func _note(id: String) -> Dictionary:
	var entry: Variant = _notes.get(id)
	return entry if entry is Dictionary else {}


func meet(id: String, screen: StoryScreen) -> void:
	var note: Dictionary = _note(id)
	if note.has("area") or note.has("first") or is_same(note.get("earlier"), true):
		return
	var area: String = (screen.get_node("PlaceTravel") as PlaceTravel).area
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	note["area"] = area
	note["wild"] = not day.indoors and GamePlaces.in_wild(area, screen.tamer().global_position)
	note["weather"] = day.weather.kind
	note["night"] = day.time < 0.25 or day.time >= 0.75
	_notes[id] = note
	_started = true


func caught(id: String) -> void:
	var note: Dictionary = _note(id)
	if not note.has("first") and not is_same(note.get("earlier"), true):
		note["first"] = Time.get_date_string_from_system()
	note["catches"] = _number(note.get("catches")) + 1
	_notes[id] = note
	_started = true


func _best(id: String, level: int) -> void:
	var note: Dictionary = _note(id)
	if level > _number(note.get("level")):
		note["level"] = level
		_notes[id] = note


func put(party: Party) -> void:
	# Keep a level even when the fighter that reached it grows up or goes away.
	var levels: Dictionary[String, int] = {}
	for f: Fighter in party.fighters:
		levels[f.id] = maxi(levels.get(f.id, 0), f.level)
		for id: String in f.grew_at:
			levels[id] = maxi(levels.get(id, 0), f.grew_at[id])
			_started = true
	for guest: Daycare.Guest in party.daycare.guests:
		var f: Fighter = guest.fighter
		levels[f.id] = maxi(levels.get(f.id, 0), f.level)
	if not _started:
		for id: String in _notes:
			if _number(_note(id).get("level")) > levels.get(id, 0):
				_started = true
				break
	if not _started:
		return
	# A daycare pick-up can still fall through. Keep its new levels only if the write works.
	var data: Dictionary = _notes.duplicate(true)
	for id: String in levels:
		var note: Variant = data.get_or_add(id, {})
		if note is Dictionary:
			note["level"] = maxi(_number(note.get("level")), levels[id])
	party.save.set_field(FIELD, data)


func saved(save: GameSave) -> void:
	var raw: Variant = save.get_field(FIELD)
	if not raw is Dictionary:
		return
	_started = true
	_notes = raw.duplicate(true)
	_base.clear()
	for id: String in _notes:
		_base[id] = _number(_note(id).get("catches"))


## The copy that wrote first keeps its meeting and day. Add only this copy's new catches.
func merge(other: DexJournal) -> void:
	_started = _started or other._started
	for id: String in other._notes:
		var mine: Dictionary = _note(id)
		var theirs: Dictionary = other._note(id)
		if mine.is_empty():
			_notes[id] = other._notes[id]
			continue
		var total: int = _number(mine.get("catches"))
		var extra: int = total - _base.get(id, 0)
		var best: int = _number(mine.get("level"))
		mine.merge(theirs, true)
		if total > 0:
			mine["catches"] = maxi(total, _number(theirs.get("catches")) + extra)
		_best(id, best)
	_base = other._base.duplicate()


## On the clue page too, without giving away the name.
func lines(id: String) -> PackedStringArray:
	var note: Dictionary = _note(id)
	var out: PackedStringArray = []
	var area: Variant = note.get("area")
	var weather: Variant = note.get("weather")
	var earlier: bool = is_same(note.get("earlier"), true)
	if earlier:
		out.append("You had one before the journal began.")
	elif area is String and (GamePlaces.PLACES.has(area) or GamePlaces.BEYOND.has(area)) \
			and weather is String and WEATHER.has(weather) and note.get("night") is bool:
		var place: String = GamePlaces.wild_name(area) if is_same(note.get("wild"), true) else GamePlaces.title(area)
		out.append("We first met at %s on a %s %s." % [place, WEATHER[weather], "night" if note["night"] else "day"])
	var facts: PackedStringArray = []
	var day: Variant = note.get("first")
	if not earlier and day is String and TamerAlbum._is_day(day):
		facts.append("First catch  " + PauseAlbum._day(day))
	var count: int = _number(note.get("catches"))
	if count > 0:
		facts.append(("Caught since then %d" if earlier else "Caught %d") % count)
	var level: int = _number(note.get("level"))
	if level > 0 and level <= BattleRules.MAX_LEVEL:
		facts.append("Best level %d" % level)
	if not facts.is_empty():
		out.append("  •  ".join(facts))
	return out
