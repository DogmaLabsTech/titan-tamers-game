class_name TradeBook
extends RefCounted
## What a trade keeps in the save, beside the party, and every write a trade makes. Each write goes
## through Party.persist_with, so a trade's change to the fighters and to these fields lands in one
## write (and merges when another copy of the game wrote the file meanwhile).
##
## Save fields (all added, none changed; an old save has none of them and loads as before):
##   "trade_key"      this save's own random name: the start of every trade id it starts
##   "trade_secret"   never sent: only this save can make the proof that ends a hold of its trade
##   "trades_done"    ids of trades this save started and finished (the starter's proof, newest last, never trimmed)
##   "trade_pending"  trades on hold: [{"id", "with", "seal", "seal_back", "give", "get"}]. "give" is
##                    this save's fighter, held out of the party until the trade ends; "get" is the
##                    other side's fighter; the seals (from the starter's ask) check the starter's
##                    proof later: "seal" a proof that it finished, "seal_back" one that it did not.
## Why "on hold" (TradeDeal has the full story): the side that did not start a trade writes first and
## holds its fighter; the starter then writes the swap and notes the id in trades_done. If the
## connection drops between the two writes, the hold ends the next time both meet in a lobby: the
## starter's trades_done says whether to finish it or give the fighter back. Nothing is doubled or lost.

const KEY_FIELD: String = "trade_key"
const DONE_FIELD: String = "trades_done"
const PENDING_FIELD: String = "trade_pending"
const SECRET_FIELD: String = "trade_secret"
## A trade id: the starter's 16-letter key, a dash, 8 more letters.
const ID_PATTERN: String = "^[0-9a-f]{16}-[0-9a-f]{8}$"
const KEY_PATTERN: String = "^[0-9a-f]{16}$"
## The secret, a proof and a seal: 64 letters (sha-256 in hex).
const HASH_PATTERN: String = "^[0-9a-f]{64}$"
## The fields every fighter has on the wire. Only a trade between two games that know hearts adds friendship.
const WIRE_FIELDS: PackedStringArray = ["id", "nickname", "level", "xp"]

var party: Party
## This save's key ("" until the first trade asks for it).
var key: String = ""
## This save's secret (made with the key; never sent, never shown).
var secret: String = ""
var done: Array[String] = []
## False when the file's trades_done is not a list: it is kept as it was and this save starts no trade
## (a swap could not note its id, so a hold could later read the trade as unfinished).
var done_readable: bool = true
## Holds: {"id", "with", "seal", "seal_back", "give", "get"}.
var pending: Array[Dictionary] = []
## What this copy changed since its last write, to merge with another copy's file.
var _new_done: Array[String] = []
var _new_pending: Array[String] = []
var _ended_pending: Array[String] = []
var _key_is_new: bool = false

static var _id_regex: RegEx
static var _key_regex: RegEx
static var _hash_regex: RegEx


static func open(of_party: Party) -> TradeBook:
	var book := TradeBook.new()
	book.party = of_party
	book.read()
	return book


## Reads the trade fields from the loaded save (entries this version cannot use are left in the file).
func read() -> void:
	var save: GameSave = party.save
	var raw_key: Variant = save.get_field(KEY_FIELD, "")
	key = raw_key if raw_key is String and is_key(raw_key) else ""
	var raw_secret: Variant = save.get_field(SECRET_FIELD, "")
	secret = raw_secret if is_hash(raw_secret) else ""
	done.clear()
	pending.clear()
	var raw_done: Variant = save.get_field(DONE_FIELD)
	done_readable = raw_done == null or raw_done is Array
	if raw_done is Array:
		for id: Variant in raw_done:
			if id is String:
				done.append(id)
	var raw_pending: Variant = save.get_field(PENDING_FIELD, [])
	if raw_pending is Array:
		for entry: Variant in raw_pending:
			var hold: Dictionary = _readable_hold(entry)
			if not hold.is_empty():
				pending.append(hold)
	_new_done.clear()
	_new_pending.clear()
	_ended_pending.clear()
	_key_is_new = false


func _readable_hold(entry: Variant) -> Dictionary:
	if not entry is Dictionary:
		return {}
	var d: Dictionary = entry
	if not (d.get("id") is String and is_trade_id(d["id"]) and is_hash(d.get("seal")) and is_hash(d.get("seal_back")) and d.get("give") is Dictionary and d.get("get") is Dictionary):
		return {}
	if clean_fighter(d["get"], party.titans).is_empty() or Fighter.from_dict(party.titans, d["give"]) == null:
		return {}
	return {"id": d["id"], "with": LobbySession.clean_name(d.get("with")), "seal": d["seal"], "seal_back": d["seal_back"], "give": d["give"], "get": d["get"]}


## This save's key, made the first time with its secret (both written with the next trade write).
func my_key() -> String:
	if key.is_empty() or secret.is_empty():
		var crypto := Crypto.new()
		if key.is_empty():
			key = crypto.generate_random_bytes(8).hex_encode()
		secret = crypto.generate_random_bytes(32).hex_encode()
		_key_is_new = true
	return key


## True once this save has a key and a secret in the file (a trade can start without a first write).
func has_key() -> bool:
	return not key.is_empty() and not secret.is_empty() and not _key_is_new


## The proof that this save started trade `id` and that it `finished` or not ("" for an id it did not
## start). Only the starter can make it: it needs the secret. Each outcome has its own proof, and the
## starter only ever sends the true one, so a proof someone overheard can only say what is true.
func proof_of(id: String, finished: bool) -> String:
	if not started(id) or secret.is_empty():
		return ""
	return ("%s:%s:%s" % [secret, id, "done" if finished else "back"]).sha256_text()


## What the receiver keeps to check a proof later: the proof hashed again (it does not give the proof away).
static func seal_of(proof: String) -> String:
	return proof.sha256_text()


## A new id for a trade this save starts.
func new_trade_id() -> String:
	return "%s-%08x" % [my_key(), randi()]


## True when `id` is a trade this save started (its key starts the id).
func started(id: String) -> bool:
	return not key.is_empty() and id.begins_with(key + "-")


func has_hold(id: String) -> bool:
	return hold_of(id) != {}


func hold_of(id: String) -> Dictionary:
	for hold: Dictionary in pending:
		if hold["id"] == id:
			return hold
	return {}


## The receiver's first write: takes the fighter `give_uid` out of the party and holds it, beside the
## fighter it gets (`get`, as checked by clean_fighter). OK, or an error and nothing changed.
func hold(id: String, partner: String, seal: String, seal_back: String, give_uid: String, get: Dictionary) -> Error:
	if has_hold(id) or not is_hash(seal) or not is_hash(seal_back) or seal == seal_back or clean_fighter(get, party.titans).is_empty():
		return ERR_INVALID_PARAMETER
	var f: Fighter = party.take_fighter(give_uid)
	if f == null:
		return ERR_DOES_NOT_EXIST
	pending.append({"id": id, "with": LobbySession.clean_name(partner), "seal": seal, "seal_back": seal_back, "give": f.to_dict(), "get": get})
	_new_pending.append(id)
	return _write()


## The starter's one write: gives the fighter `give_uid`, takes `get`, and notes the trade as done.
func swap(id: String, give_uid: String, get: Dictionary) -> Error:
	if not done_readable:
		return ERR_INVALID_DATA
	if done.has(id) or clean_fighter(get, party.titans).is_empty():
		return ERR_INVALID_PARAMETER
	if party.take_fighter(give_uid) == null:
		return ERR_DOES_NOT_EXIST
	party.fighters.append(_arrived(get))
	done.append(id)
	_new_done.append(id)
	return _write()


## Ends a hold: `finished` gives this save the other's fighter, else its own fighter comes back.
func end_hold(id: String, finished: bool) -> Error:
	var held: Dictionary = hold_of(id)
	if held.is_empty():
		return ERR_DOES_NOT_EXIST
	if finished:
		party.fighters.append(_arrived(held["get"]))
	else:
		var mine: Fighter = Fighter.from_dict(party.titans, held["give"])
		party.fighters.append(mine)
	pending.erase(held)
	_ended_pending.append(id)
	return _write()


## A traded fighter as it joins: a uid of this save's own (two saves can both have a "starter"),
## rested, level, xp and nickname as they came.
func _arrived(get: Dictionary) -> Fighter:
	party.album.earn("trade")
	var f: Fighter = Fighter.from_dict(party.titans, get)
	f.uid = "%x%08x" % [int(Time.get_unix_time_from_system()), randi()]
	f.hurt = 0
	return f


func _write() -> Error:
	var result: Error = party.persist_with(put)
	if result != OK:
		# The file is as it was: read it again so memory says the same.
		push_warning("TradeBook: the trade could not be saved (%s); nothing changed" % error_string(result))
		party.save.load_game()
		party.read()
		read()
		return result
	read()
	return OK


## Sets the trade fields into `save`, merged with what the file holds (another copy's trades stay).
## Party.persist_with calls it before each write.
func put(save: GameSave) -> void:
	var file_key: Variant = save.get_field(KEY_FIELD)
	var file_secret: Variant = save.get_field(SECRET_FIELD)
	if file_key is String and is_key(file_key) and is_hash(file_secret) and not _key_is_new:
		# Another copy of the game made the key first: the file's key and secret win.
		key = file_key
		secret = file_secret
	if not key.is_empty() and not secret.is_empty():
		if file_key != key:
			save.set_field(KEY_FIELD, key)
		if file_secret != secret:
			save.set_field(SECRET_FIELD, secret)
	# Every finished id is kept, never trimmed: a hold anywhere may still ask about the oldest one, and
	# a missing id would read as "not finished" (each id is 25 characters).
	var raw_done: Variant = save.get_field(DONE_FIELD)
	if raw_done == null or raw_done is Array:
		var all_done: Array = []
		if raw_done is Array:
			all_done.append_array(raw_done)
		for id: String in done:
			if not all_done.has(id):
				all_done.append(id)
		if not all_done.is_empty() or raw_done != null:
			save.set_field(DONE_FIELD, all_done)
	# Not a list (written by something else): it stays as it was, and this save starts no trade
	# (done_readable), so no finished id is ever lost here.
	var holds: Array = []
	var raw_pending: Variant = save.get_field(PENDING_FIELD, [])
	if raw_pending is Array:
		for entry: Variant in raw_pending:
			var id: Variant = (entry as Dictionary).get("id") if entry is Dictionary else null
			if not id in _ended_pending:
				holds.append(entry)
	for hold: Dictionary in pending:
		if hold["id"] in _new_pending and not holds.any(func(e: Variant) -> bool: return e is Dictionary and (e as Dictionary).get("id") == hold["id"]):
			holds.append(hold.duplicate(true))
	if not holds.is_empty() or save.get_field(PENDING_FIELD) != null:
		save.set_field(PENDING_FIELD, holds)


## A fighter as it is sent: species id, nickname, level and xp.
## (A dark titan goes under its look_id: a game from before the dark ones turns that offer away, so nobody's dust is lost in a trade.)
static func wire_fighter(f: Fighter, with_hearts: bool = false) -> Dictionary:
	var out: Dictionary = {"id": f.species.look_id(), "nickname": f.nickname, "level": f.level, "xp": f.xp}
	if with_hearts and f.friendship > 0:
		out["friendship"] = f.friendship
	return out


## A fighter another device sent, checked: exactly the wire fields, a titan that exists in this game,
## a level within the rules, a short printable nickname. {} when anything is off (the message is dropped).
static func clean_fighter(raw: Variant, titans: GameTitans) -> Dictionary:
	if not raw is Dictionary or titans == null:
		return {}
	var d: Dictionary = raw
	if d.size() != WIRE_FIELDS.size() + int(d.has("friendship")):
		return {}
	for field: String in WIRE_FIELDS:
		if not d.has(field):
			return {}
	var id: Variant = d["id"]
	if not id is String or (id as String).length() > 40 or titans.get_titan(id) == null:
		return {}
	var nickname: Variant = d["nickname"]
	if not nickname is String or (nickname as String).length() > LobbySession.MAX_NICKNAME:
		return {}
	var level: int = whole(d["level"])
	var xp: int = whole(d["xp"])
	if level < 1 or level > BattleRules.MAX_LEVEL or xp < 0 or xp >= BattleRules.XP_PER_LEVEL:
		return {}
	var clean_nickname: String = LobbySession.clean_nickname(nickname)
	var out: Dictionary = {"id": id, "nickname": clean_nickname, "level": level, "xp": xp}
	if d.has("friendship"):
		var points: int = whole(d["friendship"])
		if points < 0 or points > Fighter.FULL_HEARTS * Fighter.PER_HEART:
			return {}
		out["friendship"] = points
	return out


## A whole number from JSON, or -1 for anything else (text, a fraction, too big).
static func whole(value: Variant) -> int:
	if value is int:
		return value
	if value is float and is_finite(value) and absf(value) < 1e6 and floorf(value) == value:
		return int(value)
	return -1


static func is_trade_id(id: Variant) -> bool:
	if _id_regex == null:
		_id_regex = RegEx.create_from_string(ID_PATTERN)
	return id is String and _id_regex.search(id) != null


static func is_hash(text: Variant) -> bool:
	if _hash_regex == null:
		_hash_regex = RegEx.create_from_string(HASH_PATTERN)
	return text is String and _hash_regex.search(text) != null


static func is_key(text: String) -> bool:
	if _key_regex == null:
		_key_regex = RegEx.create_from_string(KEY_PATTERN)
	return _key_regex.search(text) != null
