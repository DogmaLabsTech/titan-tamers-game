class_name FightReferee
extends RefCounted
## The host's side of friendly fights: it runs every fight in the lobby (also between two joiners) so
## both players see the same result. Players send it their lead ("lead", naming who they fight) and
## each round's move ("move"); it sends both "fstart" and then one "round" per round. Nothing is
## saved anywhere. A player who leaves or gives up loses; the other is told they won.

## At most this many fights at once (4 players make 2 pairs).
const MAX_FIGHTS: int = 2
const ID_PATTERN: String = "^f-[0-9a-f]{8}$"

## (peer: int, message: Dictionary) -> void. Peer 1 is the host itself.
var send_to: Callable
## () -> Array of the peer ids in the lobby.
var players: Callable
var titans: GameTitans
## Fixed seed for tests (-1: random).
var seed_value: int = -1
## Fight id -> {"peers": [a, b], "leads": {peer: wire}, "fight": FriendlyFight, "moves": {peer: index}}.
var fights: Dictionary[String, Dictionary] = {}

static var _id_regex: RegEx


static func is_fight_id(id: Variant) -> bool:
	if _id_regex == null:
		_id_regex = RegEx.create_from_string(ID_PATTERN)
	return id is String and _id_regex.search(id) != null


## A message from a player (already checked to be a Dictionary with a text "k").
func receive(from: int, m: Dictionary) -> void:
	var id: Variant = m.get("id")
	if not is_fight_id(id):
		return
	match m["k"]:
		"lead":
			_lead(from, id, m)
		"move":
			_move(from, id, m.get("i"))
		"giveup":
			var found: Dictionary = fights.get(id, {})
			if not found.is_empty() and from in found["peers"]:
				_end_for(id, from)


func _lead(from: int, id: String, m: Dictionary) -> void:
	var vs: Variant = m.get("vs")
	var wire: Dictionary = TradeBook.clean_fighter(m.get("f"), titans)
	if not (vs is float or vs is int) or wire.is_empty():
		return
	var other: int = int(vs)
	var present: Array = players.call()
	if other == from or not other in present or not from in present:
		return
	if FriendlyFight.moves_of(titans, Fighter.from_dict(titans, wire)).is_empty():
		return  # A lead with no moves could never fight.
	if not fights.has(id):
		# A player is in one deal at a time, and both said yes to this one. So a fight still picking
		# leads that holds `from` is left over, and one that holds `other` without their lead was
		# never theirs (someone named them unasked). Both end; the player still in them is told.
		var stale: String = _fight_of(from)
		if not stale.is_empty() and fights[stale]["fight"] == null:
			_end_for(stale, from)
		stale = _fight_of(other)
		if not stale.is_empty() and fights[stale]["fight"] == null and not (fights[stale]["leads"] as Dictionary).has(other):
			_end_for(stale, other)
		if fights.size() >= MAX_FIGHTS or _fight_of(from) != "" or _fight_of(other) != "":
			return
		fights[id] = {"peers": [from, other], "leads": {}, "fight": null, "moves": {}}
	var entry: Dictionary = fights[id]
	if entry["fight"] != null or not (from in entry["peers"] and other in entry["peers"]) or (entry["leads"] as Dictionary).has(from):
		return
	entry["leads"][from] = wire
	if (entry["leads"] as Dictionary).size() < 2:
		return
	var a: int = entry["peers"][0]
	var b: int = entry["peers"][1]
	var fight: FriendlyFight = FriendlyFight.make(titans, entry["leads"][a], entry["leads"][b], seed_value)
	if fight == null:
		fights.erase(id)
		return
	entry["fight"] = fight
	var start: Dictionary = {"k": "fstart", "id": id, "a": a, "b": b, "fa": entry["leads"][a], "fb": entry["leads"][b]}
	send_to.call(a, start)
	send_to.call(b, start)


func _move(from: int, id: String, index: Variant) -> void:
	var entry: Dictionary = fights.get(id, {})
	if entry.is_empty() or entry["fight"] == null or not from in entry["peers"]:
		return
	var fight: FriendlyFight = entry["fight"]
	var side: int = (entry["peers"] as Array).find(from)
	var pick: int = TradeBook.whole(index)
	if pick < 0 or pick >= fight.move_count(side) or (entry["moves"] as Dictionary).has(from):
		return
	entry["moves"][from] = pick
	if (entry["moves"] as Dictionary).size() < 2:
		return
	var a: int = entry["peers"][0]
	var b: int = entry["peers"][1]
	var events: Array[Dictionary] = fight.play_round(entry["moves"][a], entry["moves"][b])
	(entry["moves"] as Dictionary).clear()
	_send_round(id, entry, events)


func _send_round(id: String, entry: Dictionary, events: Array) -> void:
	var fight: FriendlyFight = entry["fight"]
	var winner: int = 0
	if fight != null and fight.is_over():
		winner = entry["peers"][fight.winner]
	var hurt: Array = [0, 0]
	if fight != null:
		hurt = [fight.fighters[0].hurt, fight.fighters[1].hurt]
	var round_message: Dictionary = {"k": "round", "id": id, "events": events, "hurt": hurt, "winner": winner}
	var present: Array = players.call()
	for peer: int in entry["peers"]:
		if peer in present:
			send_to.call(peer, round_message)
	if winner != 0:
		fights.erase(id)


## `loser` gave up or left: the other wins.
func _end_for(id: String, loser: int) -> void:
	var entry: Dictionary = fights[id]
	var side: int = (entry["peers"] as Array).find(loser)
	if entry["fight"] == null:
		# Still picking leads: there is no fight yet, only an ending.
		var other: int = entry["peers"][1 - side]
		if other in players.call():
			send_to.call(other, {"k": "round", "id": id, "events": [{"who": side, "kind": "left"}], "hurt": [0, 0], "winner": other})
		fights.erase(id)
		return
	(entry["fight"] as FriendlyFight).give_up(side)
	_send_round(id, entry, [{"who": side, "kind": "left"}])


## A player left the lobby: their fight ends, the other wins.
func player_left(peer: int) -> void:
	var id: String = _fight_of(peer)
	if not id.is_empty():
		_end_for(id, peer)


func _fight_of(peer: int) -> String:
	for id: String in fights:
		if peer in fights[id]["peers"]:
			return id
	return ""
