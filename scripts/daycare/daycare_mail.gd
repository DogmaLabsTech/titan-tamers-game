class_name DaycareMail
extends RefCounted
## Posy's last six postcards and the Album's step count when each guest came. All in the daycare's own field.
## Keep the words and the picture's id as they were, even when the titan grows or gets a new name.

const KEEP: int = 6
const PLAY: Dictionary[String, String] = {
	"fire": "%s kept Posy's toes warm.",
	"water": "%s blew bubbles for Posy.",
	"nature": "%s made a crown of leaves.",
	"storm": "%s raced the wind.",
	"cosmic": "%s made the ceiling twinkle.",
}
const SKY: Dictionary[String, String] = {
	Weather.RAIN: "Rain in Shellport",
	Weather.SNOW: "Snow in Shellport",
	Weather.CLEAR: "Clear in Shellport",
}


static func _mail(save: GameSave) -> Dictionary:
	var book: Variant = save.get_field(Daycare.FIELD)
	var mail: Variant = book.get("postcards") if book is Dictionary else null
	return mail if mail is Dictionary else {}


static func on(party: Party) -> bool:
	var value: Variant = _mail(party.save).get("on")
	return value if value is bool else true


static func recent(party: Party) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var cards: Variant = _mail(party.save).get("recent")
	if cards is Array:
		for card: Variant in cards:
			if not card is Dictionary or not card.get("id") is String or party.titans.get_titan(card.id) == null:
				continue
			var lines: Variant = card.get("lines")
			if lines is Array and lines.size() in [3, 4] and lines.all(_short_line):
				out.append(card)
			if out.size() == KEEP:
				break
	return out


static func _short_line(line: Variant) -> bool:
	return line is String and line.length() <= 60 and not line.contains("\n")


## Only steps since this titan came. An older save knows its training but not how far the tamer went.
static func write(party: Party, one: Daycare.Guest, weather: String) -> Dictionary:
	if not on(party):
		return {}
	var f: Fighter = one.fighter
	var lines: Array[String] = [PLAY.get(f.species.type, "%s played with Posy.") % f.title()]
	var steps: Variant = _mail(party.save).get("steps")
	var start: Variant = steps.get(f.uid) if steps is Dictionary else null
	var now: int = party.album.counts["steps"]
	if (start is int or start is float) and start >= 0 and start < now and start == int(start):
		var count: int = now - int(start)
		lines.append("You took 1 step." if count == 1 else "You took %d steps." % count)
	lines.append("%d XP in training!" % one.learned if one.learned > 0 else "All rested and ready to go!")
	var friends: PackedStringArray = []
	for other: Daycare.Guest in party.daycare.guests:
		if other != one:
			friends.append(other.fighter.title())
	if friends.is_empty():
		lines.append("A big hug from Posy!")
	else:
		lines.append(" and ".join(friends) + (" was here too!" if friends.size() == 1 else " were here too!"))
	return {"id": f.species.look_id(), "sky": weather, "lines": lines}


## Add to the very same write as bringing a titan or taking it home. If another copy wrote first, add to its mail.
static func keep(party: Party, uid: String, arriving: bool, card: Dictionary = {}) -> Error:
	if not on(party):
		return party.persist()
	return _save(party, func(mail: Dictionary) -> void:
		var steps: Dictionary = mail.steps if mail.get("steps") is Dictionary else {}
		if arriving:
			steps[uid] = party.album.counts["steps"]
		else:
			steps.erase(uid)
			var cards: Array = mail.recent if mail.get("recent") is Array else []
			cards.push_front(card)
			mail["recent"] = cards.slice(0, KEEP)
		mail["steps"] = steps)


static func change(party: Party) -> Error:
	var wanted: bool = not on(party)
	return _save(party, func(mail: Dictionary) -> void:
		mail["on"] = wanted
		if not wanted:
			mail.erase("steps"))


static func _save(party: Party, update: Callable) -> Error:
	var before: Dictionary = {}
	var result: Error = party.persist_with(func(save: GameSave) -> void:
		var book: Dictionary = save.get_field(Daycare.FIELD)
		before["book"] = book.duplicate()
		var mail: Dictionary = _mail(save).duplicate(true)
		update.call(mail)
		book["postcards"] = mail)
	if result != OK:
		party.save.set_field(Daycare.FIELD, before.book)
	return result
