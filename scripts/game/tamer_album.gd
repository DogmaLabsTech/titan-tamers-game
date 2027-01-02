class_name TamerAlbum
extends RefCounted
## One party's stickers and counts. A sticker keeps the day it first came, or EARLIER for
## something an old save already had. Party writes them with the change that earned them.

const FIELD: String = "album"
const EARLIER: String = "Earlier"
const COUNTS: Array[String] = ["wins", "catches", "packs", "steps"]
const GATE_VISITS: Array[String] = ["hollow_found", "cove_found", "shelf_found", "deep_found", "garden_found"]

var counts: Dictionary[String, int] = {}
var stickers: Dictionary[String, String] = {}
var _base: Dictionary[String, int] = {}
var _new: Array[String] = []


func _init() -> void:
	for key: String in COUNTS:
		counts[key] = 0
		_base[key] = 0


static func read(party: Party) -> TamerAlbum:
	var book := TamerAlbum.new()
	var raw: Variant = party.save.get_field(FIELD)
	if raw is Dictionary:
		for key: String in COUNTS:
			var n: Variant = raw.get(key)
			if (n is int or n is float) and n > 0 and n < 1e12:
				book.counts[key] = int(n)
		var days: Variant = raw.get("stickers")
		if days is Dictionary:
			for key: String in days:
				var day: Variant = days[key]
				if day is String and (day == EARLIER or _is_day(day)):
					book.stickers[key] = day
	else:
		book._old_counts(party)
	book._check(party, true)
	book._base = book.counts.duplicate()
	return book


static func _is_day(day: String) -> bool:
	if not day.match("????-??-??") or not day.replace("-", "").is_valid_int():
		return false
	var month: int = day.substr(5, 2).to_int()
	var date: int = day.right(2).to_int()
	return month >= 1 and month <= 12 and date >= 1 and date <= 31


func walked() -> bool:
	return counts["steps"] > _base["steps"]


## Before the counts, a fighter could also be a gift, a fusion or a trade. The starter
## and cards never count as catches. Only whole packs of ordinary cards count here.
func _old_counts(party: Party) -> void:
	var cards: int = 0
	for card: GameSave.OwnedTitan in party.save.titans:
		var t: GameTitans.Titan = party.titans.get_titan(card.id)
		if t == null:
			continue
		if not t.fused_from.is_empty():
			# The lab's card stays in the binder even if its fighter was traded away.
			earn("fusion", true)
		elif t.in_packs:
			cards += 1
	counts["packs"] = floori(float(cards) / PackRules.PACK_SIZE)
	var done: Variant = party.save.get_field(TradeBook.DONE_FIELD)
	if done is Array and done.any(TradeBook.is_trade_id):
		earn("trade", true)
	if party.has_flag("first_catch"):
		counts["catches"] = 1
	if done == null and party.save.get_field(TradeBook.PENDING_FIELD) == null:
		var fighters: int = 0
		for f: Fighter in party.fighters:
			if f.id != "diamondknite" and f.species.fused_from.is_empty():
				fighters += 1
		counts["catches"] = maxi(counts["catches"], fighters - 1)
	for gym: String in GameGyms.ORDER:
		if party.badges.has(gym):
			counts["wins"] += 1


func earn(id: String, earlier: bool = false) -> void:
	if stickers.has(id):
		return
	stickers[id] = EARLIER if earlier else Time.get_date_string_from_system()
	if not earlier:
		_new.append(id)


func _check(party: Party, earlier: bool) -> void:
	for key: String in ["wins", "packs"]:
		for n: int in [1, 10, 50]:
			if counts[key] >= n:
				earn(key + str(n), earlier)
	for n: int in [1, 10]:
		if counts["catches"] >= n:
			earn("catch" + str(n), earlier)
	var kinds: int = 0
	for id: String in party.kinds_had:
		if party.titans.get_titan(id) != null:
			kinds += 1
	for n: int in [5, 15, 30]:
		if kinds >= n:
			earn("kinds" + str(n), earlier)
	for f: Fighter in party.fighters:
		if not f.grown_from.is_empty() or (f.uid == "starter" and f.id != BattleRules.STARTER[0]
				and DexBook.evolution_line(party.titans, BattleRules.STARTER[0]).has(f.species)):
			earn("grow", earlier)
		if f.extra.has(FusionRules.FROM_FIELD):
			earn("fusion", earlier)
	if not stickers.has("legend"):
		for card: GameSave.OwnedTitan in party.save.titans:
			var t: GameTitans.Titan = party.titans.get_titan(card.id)
			if t != null and t.rarity == "legendary":
				earn("legend", earlier)
				break
	var towns: int = 1  # Everyone starts in Hearthfield.
	for i: int in GameGyms.ORDER.size():
		var gym: String = GameGyms.ORDER[i]
		if party.badges.has(gym):
			earn(gym, earlier)
		if i > 0 and (party.badges.has(gym) or party.has_flag("ch%d_arrived" % (i + 1))):
			towns += 1
	if towns == GamePlaces.ORDER.size():
		earn("towns", earlier)
	if party.has_flag(StoryLife.GAME_COMPLETE):
		earn("ending", earlier)
	# The first four gates can be visited in any order, and the flags stay after coming home.
	if GamePlaces.BEYOND.has(party.place.get("area", "")) or GATE_VISITS.any(party.has_flag):
		earn("gate", earlier)


func put(party: Party) -> void:
	_check(party, false)
	var raw: Variant = party.save.get_field(FIELD)
	var data: Dictionary = raw.duplicate() if raw is Dictionary else {}
	var days: Dictionary = data["stickers"].duplicate() if data.get("stickers") is Dictionary else {}
	days.merge(stickers, true)
	data["stickers"] = days
	data.merge(counts, true)
	party.save.set_field(FIELD, data)


## Another copy wrote first. Take its days and add only what this copy did.
func merge(other: TamerAlbum) -> void:
	for key: String in COUNTS:
		counts[key] += other.counts[key] - _base[key]
	_base = other.counts.duplicate()
	stickers.merge(other.stickers, true)
	for id: String in other.stickers:
		_new.erase(id)


func saved(save: GameSave) -> void:
	_base = counts.duplicate()
	if not _new.is_empty():
		_new.clear()
		StickerNote.show_for(save)
