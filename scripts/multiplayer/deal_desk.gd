class_name DealDesk
extends RefCounted
## One player's side of a trade or a friendly fight with another player in the lobby. No screen and
## no network of its own: it sends with `send_to` and is given what arrives (receive), who left
## (player_left) and who is here (meet). The screen shows `stage` and the texts it sends.
##
## A trade (story fighters, Party "fighters"): one asks, the other says yes; each picks a fighter and
## sees the other's; both press Confirm (either can stop until both did). Then two writes:
##   1. the one who was asked (the receiver) holds its fighter (TradeBook.hold) and says "prepared";
##   2. the starter swaps (TradeBook.swap: gives, gets, notes the id as done) and says "commit";
##   3. the receiver ends the hold, finished (TradeBook.end_hold).
## A drop before 1 or between 1 and 2: the starter wrote nothing and never will (a trade only finishes
## while both are here), and the receiver's hold gives the fighter back when both next meet. A drop
## between 2 and 3: the receiver finishes when both next meet. "meet" asks the starter (by the key in
## the trade id) and it answers from its trades_done. A message twice changes nothing the second time.
## Messages cross: each offer has a number and a confirm names the one it saw, so it never counts for a later one (a copy
## of the game without the numbers leaves them out). Until step 2 the starter may still stop: nothing of it is written.
##
## A friendly fight: both pick a lead from their team; the host's FightReferee runs the rounds. No
## save is touched: the fighters are copies made from what was sent.

## Something the screen shows changed.
signal changed
## A line for the screen, in plain words (a deal ended, or a held trade finished).
signal told(text: String)

enum Stage { NONE, ASKING, ASKED, PICKING, WAITING, FIGHT_PICK, FIGHT_WAIT, FIGHTING, OVER }

const TRADE: String = "trade"
const FIGHT: String = "fight"
## Every message kind a deal sends (LobbySession relays only these).
const KINDS: PackedStringArray = [
	"ask", "answer", "offer", "confirm", "cancel", "prepared", "commit", "hold?", "hold",
	"lead", "move", "giveup", "fstart", "round",
]
## Kinds only the host's referee sends.
const REFEREE_KINDS: PackedStringArray = ["fstart", "round"]
const REFEREE_TAKES: PackedStringArray = ["lead", "move", "giveup"]
## A round says at most this many things (two moves and a worn-out titan, or one leaving).
const MAX_EVENTS: int = 4
## Held trades asked about in one "hold?" (the rest wait for the next meeting): the questions and the
## starter's answers stay under LobbySession.MAX_MESSAGES_PER_SECOND.
const MAX_HOLD_ASKS: int = 8
## Answers to "hold?" this side sends one player in a second: two full questions (under the lobby's 20).
const MAX_HOLD_ANSWERS: int = 2 * MAX_HOLD_ASKS
## A held trade asked about but not answered is asked again after this long (at the next meeting or answer).
const ASK_AGAIN_MSEC: int = 5000

const ONE_FIGHTER: String = "You need two titans on your story team to trade one."
const BUSY: String = "%s is busy. Try again soon."
const MIXED_UP: String = "The trade got mixed up. Nothing changed. Try again!"
const SAID_NO: String = "%s said no this time."
const STOPPED_BY_ME: String = "You stopped. Nothing changed."
const STOPPED_BY_THEM: String = "%s stopped. Nothing changed."
const LEFT: String = "%s left. Nothing changed."
const LEFT_ON_HOLD: String = "%s left. Your %s waits safely. The trade finishes the next time you both play together."
const STOPPED_ON_HOLD: String = "You stepped away. Your %s waits safely: the trade finishes as soon as you both are in a lobby again."
const DONE: String = "Trade done! %s is yours now."
const NOT_SAVED: String = "The trade couldn't be saved, so nothing changed."
const NO_TRADE_RECORD: String = "Your save's trade record can't be read, so you can't start a trade."
const SAVE_LATER: String = "Your %s waits safely. The trade finishes the next time you and %s play together."
const HOLD_FINISHED: String = "Your trade with %s is finished. %s is yours now!"
const HOLD_RETURNED: String = "Your trade with %s didn't finish. %s is back with you."
const FIGHT_LEFT: String = "%s left. You win!"
const YOU_WIN: String = "You win the friendly fight!"
const THEY_WIN: String = "%s wins the friendly fight!"
## A titan that a game in the lobby is too old to know (LobbySession.knows_titan): it would wait for it for ever.
const TOO_OLD: String = "%s's game is too old for %s."
const PICK_ANOTHER: String = " Pick another titan!"
const NO_OTHER: String = " Update that game first!"

## (peer: int, message: Dictionary) -> void
var send_to: Callable
## (peer: int) -> String, the player's name in the lobby.
var name_of: Callable
## (peer: int, look_id: String) -> bool, whether that player's game has this titan. Not set: every game has.
var knows: Callable
var party: Party
var book: TradeBook
var titans: GameTitans
var my_id: int = 0
## The host's referee (only on the host; fights on a joiner go to peer 1).
var referee: FightReferee

var stage: Stage = Stage.NONE
var what: String = ""
var deal_id: String = ""
var partner: int = 0
var i_started: bool = false
## The partner's name, kept: it is still needed after they left the lobby's list.
var partner_name: String = ""
## Trade, on the receiver: the starter's seals from the ask (kept with the hold to check its proof later).
var partner_seal: String = ""
var partner_seal_back: String = ""
## An older game turns away a fighter with even one more field. Ask first.
var _with_hearts: bool = false
## Trade: my offered fighter's uid and wire form, theirs, who confirmed.
var my_uid: String = ""
var my_offer: Dictionary = {}
var their_offer: Dictionary = {}
var i_confirmed: bool = false
var they_confirmed: bool = false
## Trade: how many offers I made, and the number of theirs that I see (0: they sent none).
var my_offers: int = 0
var their_offer_number: int = 0
## Fight: the lead I picked (a uid in my party).
var lead_uid: String = ""
## Fight: [side 0, side 1] copies, my side, the lines so far, whether my move for this round is in.
var fighters: Array[Fighter] = []
var my_side: int = -1
var fight_lines: PackedStringArray = []
var move_sent: bool = false
## Why the last titan I picked cannot go (TOO_OLD), until I pick another; else "".
var hint: String = ""
## The text to show when the deal is OVER (the fight's result).
var result: String = ""
## Holds already asked about, per peer: "<id>@<peer>".
var _asked: Dictionary[String, int] = {}
## Per player: when this side last answered their "hold?" questions (msec ticks).
var _answer_times: Dictionary[int, Array] = {}
## The session attach() joined this desk to, and the signal connections it made.
var _session: LobbySession
var _links: Array[Array] = []


static func make(of_party: Party, game_titans: GameTitans) -> DealDesk:
	var desk := DealDesk.new()
	desk.party = of_party
	desk.titans = game_titans
	desk.book = TradeBook.open(of_party)
	return desk


## Joins this desk to a lobby `session` that is in a lobby: sends with it, hears what it gets, who
## leaves and who is here; on the host it also runs the fights (FightReferee).
func attach(session: LobbySession) -> void:
	detach()
	_session = session
	my_id = session.my_id
	send_to = session.send_to
	knows = session.knows_titan
	name_of = func(peer: int) -> String:
		return str(session.players[peer]["name"]) if session.players.has(peer) else "Your friend"
	referee = null
	if session.is_listening():
		referee = FightReferee.new()
		referee.titans = titans
		referee.players = func() -> Array: return session.players.keys()
		referee.send_to = func(peer: int, m: Dictionary) -> void:
			if peer == 1:
				receive(1, m)
			else:
				session.send_to(peer, m)
	var on_left: Callable = func(peer: int) -> void:
		if referee != null:
			referee.player_left(peer)
		player_left(peer)
	var on_players: Callable = func() -> void: meet(session.players.keys())
	_links = [[session.got, receive], [session.player_left, on_left], [session.players_changed, on_players]]
	for link: Array in _links:
		(link[0] as Signal).connect(link[1])
	meet(session.players.keys())


## Lets go of the session (the lobby closed). A deal in progress ends as if the other left.
func detach() -> void:
	for link: Array in _links:
		if (link[0] as Signal).is_connected(link[1]):
			(link[0] as Signal).disconnect(link[1])
	_links.clear()
	_session = null
	if busy():
		player_left(partner)
	if stage == Stage.OVER:
		_reset()
	referee = null
	_asked.clear()


func busy() -> bool:
	return stage != Stage.NONE and stage != Stage.OVER


func can_trade() -> bool:
	return party.fighters.size() >= 2


## Asks `peer` for a trade or a fight. "" when asked, else the text to show.
func ask(peer: int, kind: String) -> String:
	if busy() or peer == my_id or not kind in [TRADE, FIGHT]:
		return ""
	if kind == TRADE and not can_trade():
		return ONE_FIGHTER
	if kind == TRADE and not book.done_readable:
		return NO_TRADE_RECORD
	_reset()
	if kind == TRADE:
		# The key must be in the file before any trade with it starts: a held trade asks by it later.
		var had_key: bool = book.has_key()
		deal_id = book.new_trade_id()
		if not had_key and book.party.persist_with(book.put) != OK:
			book.read()
			return NOT_SAVED
		book.read()
	else:
		deal_id = "f-%08x" % randi()
	what = kind
	partner = peer
	partner_name = _name(peer)
	i_started = true
	stage = Stage.ASKING
	var ask_message: Dictionary = {"k": "ask", "what": kind}
	if kind == TRADE:
		ask_message["hearts"] = true
		ask_message["seal"] = TradeBook.seal_of(book.proof_of(deal_id, true))
		ask_message["seal_back"] = TradeBook.seal_of(book.proof_of(deal_id, false))
	_send(ask_message)
	changed.emit()
	return ""


## Answers the question someone asked (stage ASKED).
func answer(yes: bool) -> void:
	if stage != Stage.ASKED:
		return
	if yes and what == TRADE and not can_trade():
		yes = false
		told.emit(ONE_FIGHTER)
	var reply: Dictionary = {"k": "answer", "yes": yes}
	if _with_hearts:
		reply["hearts"] = true
	_send(reply)
	if yes:
		stage = Stage.PICKING if what == TRADE else Stage.FIGHT_PICK
		changed.emit()
	else:
		_reset()
		changed.emit()


## Trade: offers my fighter `uid` (another one: changes the offer and clears both confirms). Not once I confirmed.
func offer(uid: String) -> bool:
	if stage != Stage.PICKING or i_confirmed:
		return false
	if uid == my_uid:
		_forget_hint()
		return true
	var mine: Fighter = _fighter(uid)
	if mine == null:
		return false
	# The offer as the partner will read it (clean_fighter): their confirm then matches it exactly.
	var wire: Dictionary = TradeBook.clean_fighter(TradeBook.wire_fighter(mine, _with_hearts), titans)
	if wire.is_empty() or _too_new(mine.species.look_id(), mine.species.name, [partner], party.fighters):
		return false
	my_uid = uid
	my_offer = wire
	they_confirmed = false
	my_offers += 1
	_send({"k": "offer", "f": my_offer, "n": my_offers})
	changed.emit()
	return true


func can_confirm() -> bool:
	return stage == Stage.PICKING and not my_offer.is_empty() and not their_offer.is_empty() and not i_confirmed


func confirm() -> void:
	if not can_confirm():
		return
	i_confirmed = true
	_send({"k": "confirm", "mine": my_offer, "yours": their_offer, "n": their_offer_number})
	changed.emit()
	_maybe_both_confirmed()


## True while both confirmed and the swap is on its way: the starter may still stop it (it writes the swap itself, and has
## not), the receiver may step away (its hold ends at the next meeting).
func can_step_away() -> bool:
	return stage == Stage.WAITING and (i_started or book.has_hold(deal_id))


## Stops the deal (the receiver of a trade both confirmed, whose fighter is already on hold, steps away and lets the
## next meeting finish it).
func cancel() -> void:
	if can_step_away() and not i_started:
		var held: Fighter = Fighter.from_dict(titans, book.hold_of(deal_id)["give"])
		var starter: int = partner
		_send({"k": "cancel"})
		_finish(STOPPED_ON_HOLD % (held.title() if held != null else "titan"))
		# Ask the starter at once (after the cancel, so it answers about a deal that has ended): the
		# held fighter need not wait for the next lobby change.
		meet([starter])
		return
	if not busy() or (stage == Stage.WAITING and not i_started):
		return
	var was: Stage = stage
	if what == FIGHT and (was == Stage.FIGHTING or was == Stage.FIGHT_WAIT or was == Stage.FIGHT_PICK):
		# Also while picking: the partner's lead may already sit in the referee, and it must go.
		# On the host the referee answers at once, so `stage` may already be OVER after this.
		_to_referee({"k": "giveup"})
		if was == Stage.FIGHTING:
			return  # The referee's round says who won.
	_send({"k": "cancel"})
	_finish(STOPPED_BY_ME)


## Fight: picks my lead from the team.
func pick_lead(uid: String) -> bool:
	if stage != Stage.FIGHT_PICK:
		return false
	var lead: Fighter = _fighter(uid)
	if lead == null or not party.team().has(lead) or FriendlyFight.moves_of(titans, lead).is_empty():
		return false
	var sent: Dictionary = TradeBook.wire_fighter(lead)
	# Without its dust: a game from before the dark titans would wait for ever for one it does not know.
	sent["id"] = lead.id
	var wire: Dictionary = TradeBook.clean_fighter(sent, titans)
	# (The host runs the fight, so its game must know the titan too.)
	if wire.is_empty() or _too_new(lead.id, titans.get_titan(lead.id).name, [1, partner], party.team()):
		return false
	# The stage first: on the host the referee may answer at once (fstart).
	lead_uid = uid
	stage = Stage.FIGHT_WAIT
	changed.emit()
	_to_referee({"k": "lead", "vs": partner, "f": wire})
	return true


## True when the game of one of `peers` is too old for this titan: `hint` then says whose, and whether another of `mine` can go.
func _too_new(look_id: String, titan_name: String, peers: Array, mine: Array[Fighter]) -> bool:
	hint = ""
	var can_read: Callable = func(peer: int, wanted: String) -> bool: return not knows.is_valid() or knows.call(peer, wanted)
	for peer: int in peers:
		if can_read.call(peer, look_id):
			continue
		var another: bool = mine.any(func(f: Fighter) -> bool:
			var sent: String = f.id if what == FIGHT else f.species.look_id()
			return peers.all(func(p: int) -> bool: return can_read.call(p, sent)))
		# (An older host does not pass on which titans the others know: then its game is the one to update.)
		var whose: int = peer if can_read.call(1, look_id) else 1
		hint = TOO_OLD % [_name(whose), titan_name] + (PICK_ANOTHER if another else NO_OTHER)
		changed.emit()
		return true
	return false


## Clears the words about a refused titan once something else is picked.
func _forget_hint() -> void:
	if not hint.is_empty():
		hint = ""
		changed.emit()


## Fight: the moves I can pick (my lead's).
func my_moves() -> Array[GameTitans.Move]:
	if my_side < 0:
		return []
	return FriendlyFight.moves_of(titans, fighters[my_side])


func pick_move(index: int) -> void:
	if stage != Stage.FIGHTING or move_sent or index < 0 or index >= my_moves().size():
		return
	move_sent = true
	_to_referee({"k": "move", "i": index})
	changed.emit()


## Clears an OVER deal (the screen goes back to the lobby).
func close() -> void:
	if stage == Stage.OVER:
		_reset()
		changed.emit()


## Who is in the lobby now: each held trade is asked about once per player, at most MAX_HOLD_ASKS in
## one message (the rest at the next meeting). Only the starter can answer (its proof).
func meet(peers: Array) -> void:
	for peer: Variant in peers:
		if int(peer) == my_id:
			continue
		var ids: Array[String] = []
		for hold: Dictionary in book.pending:
			var key: String = "%s@%d" % [hold["id"], int(peer)]
			# The live trade's own hold is not asked about: it ends through "commit" or "cancel".
			var live: bool = busy() and hold["id"] == deal_id
			var fresh: bool = _asked.has(key) and Time.get_ticks_msec() - _asked[key] < ASK_AGAIN_MSEC
			if ids.size() < MAX_HOLD_ASKS and not live and not fresh:
				ids.append(hold["id"])
		# Marked as asked only once sent (a peer still connecting gets asked at the next meeting).
		if not ids.is_empty() and send_to.call(int(peer), {"k": "hold?", "ids": ids}) != false:
			for id: String in ids:
				_asked["%s@%d" % [id, int(peer)]] = Time.get_ticks_msec()


## A player left the lobby.
func player_left(peer: int) -> void:
	for key: String in _asked.keys():
		if key.ends_with("@%d" % peer):
			_asked.erase(key)
	_answer_times.erase(peer)
	if not busy() or peer != partner:
		return
	var who: String = _name(partner)
	if what == FIGHT:
		if stage == Stage.FIGHTING:
			_over(FIGHT_LEFT % who)
			return
		_finish(LEFT % who)  # Before the first move there was no fight to win.
		return
	if not i_started and book.has_hold(deal_id):
		var held: Fighter = Fighter.from_dict(titans, book.hold_of(deal_id)["give"])
		_finish(LEFT_ON_HOLD % [who, held.title() if held != null else "titan"])
		return
	_finish(LEFT % who)


## A message from `from` (LobbySession checked it is a Dictionary with a "k" in KINDS).
func receive(from: int, m: Dictionary) -> void:
	var kind: String = m["k"]
	if kind in REFEREE_KINDS:
		if from == 1:
			_from_referee(m)
		return
	if kind in REFEREE_TAKES:
		if referee != null:
			referee.receive(from, m)
		return
	# (A value of another type cannot be compared with a text.)
	var id: Variant = m.get("id") if m.get("id") is String else ""
	match kind:
		"ask":
			_on_ask(from, id, m.get("what"), m.get("seal"), m.get("seal_back"), _is_true(m.get("hearts")))
		"hold?":
			_on_hold_question(from, m.get("ids"))
		"hold":
			_on_hold_answer(from, id, m.get("done"), m.get("proof"))
		"commit":
			_on_commit(from, id)
		"prepared" when not (busy() and from == partner and id == deal_id):
			_resend_commit(from, id)
		_:
			if not busy() or from != partner or id != deal_id:
				return
			_on_deal_message(kind, m)


func _on_ask(from: int, id: Variant, kind: Variant, seal: Variant, seal_back: Variant, hearts: bool) -> void:
	if not kind is String:
		return
	var good_id: bool = (kind == TRADE and TradeBook.is_trade_id(id) and TradeBook.is_hash(seal) and TradeBook.is_hash(seal_back) and seal != seal_back) \
			or (kind == FIGHT and FightReferee.is_fight_id(id))
	if not good_id or from == my_id:
		return
	if busy() and from == partner and id == deal_id:
		return  # The same question twice.
	# Both asked each other at the same moment: the lower id's question stands and the other one is taken back.
	var both_asked: bool = stage == Stage.ASKING and from == partner and from < my_id
	if busy() and not both_asked:
		send_to.call(from, {"k": "answer", "id": id, "yes": false, "busy": true})
		return
	var wanted_too: bool = both_asked and kind == what
	if both_asked:
		_send({"k": "cancel"})
	_reset()
	what = kind
	deal_id = id
	partner = from
	partner_name = _name(from)
	partner_seal = seal if kind == TRADE else ""
	partner_seal_back = seal_back if kind == TRADE else ""
	_with_hearts = kind == TRADE and hearts
	i_started = false
	stage = Stage.ASKED
	if wanted_too:
		answer(true)  # They asked for the same thing: that is a yes.
	else:
		changed.emit()


func _on_deal_message(kind: String, m: Dictionary) -> void:
	match kind:
		"answer":
			if stage != Stage.ASKING:
				return
			if _is_true(m.get("yes")):
				_with_hearts = what == TRADE and _is_true(m.get("hearts"))
				stage = Stage.PICKING if what == TRADE else Stage.FIGHT_PICK
				changed.emit()
			else:
				_finish((BUSY if _is_true(m.get("busy")) else SAID_NO) % _name(partner))
		"offer":
			var theirs: Dictionary = TradeBook.clean_fighter(m.get("f"), titans)
			var number: int = TradeBook.whole(m.get("n"))
			# (The starter also while it waits: an offer then says that their confirm no longer counts.)
			if not (stage == Stage.PICKING or (stage == Stage.WAITING and i_started)) or theirs.is_empty() \
					or (number > 0 and number <= their_offer_number):
				return
			stage = Stage.PICKING
			their_offer = theirs
			their_offer_number = maxi(0, number)
			i_confirmed = false
			they_confirmed = false
			hint = ""
			changed.emit()
		"confirm":
			if stage != Stage.PICKING and (stage != Stage.WAITING or i_started):
				return
			# Their confirm counts only for exactly the two fighters this side shows, and for my last offer.
			if m.has("n") and TradeBook.whole(m["n"]) != my_offers:
				return
			if TradeBook.clean_fighter(m.get("mine"), titans) == their_offer and TradeBook.clean_fighter(m.get("yours"), titans) == my_offer \
					and not their_offer.is_empty() and not my_offer.is_empty():
				if stage == Stage.WAITING:
					_send({"k": "prepared"})  # An older game let the first one go by.
					return
				they_confirmed = true
				hint = ""
				changed.emit()
				_maybe_both_confirmed()
		"cancel":
			if stage == Stage.WAITING and not i_started:
				# The starter stopped or could not save: my hold gives the fighter back.
				_give_back_hold(STOPPED_BY_THEM % _name(partner))
			elif stage != Stage.WAITING or i_started:
				_finish(STOPPED_BY_THEM % _name(partner))
		"prepared":
			if i_started and stage == Stage.WAITING:
				var saved: Error = book.swap(deal_id, my_uid, their_offer)
				if saved == OK:
					_send({"k": "commit"})
					_finish(DONE % _title_of(their_offer))
				else:
					_send({"k": "cancel"})
					_finish(NOT_SAVED)
			elif i_started and stage == Stage.PICKING:
				# They wrote on a confirm of mine that no longer counts (an older game): they get their fighter back.
				_send({"k": "cancel"})
				_finish(MIXED_UP)


## A "prepared" that came again after the trade finished: say "commit" again (the first may be lost).
func _resend_commit(from: int, id: Variant) -> void:
	if TradeBook.is_trade_id(id) and book.done.has(id):
		send_to.call(from, {"k": "commit", "id": id})


func _maybe_both_confirmed() -> void:
	if not (i_confirmed and they_confirmed) or stage != Stage.PICKING:
		return
	stage = Stage.WAITING
	changed.emit()
	if i_started:
		return  # The receiver writes first.
	var saved: Error = book.hold(deal_id, _name(partner), partner_seal, partner_seal_back, my_uid, their_offer)
	if saved != OK:
		_send({"k": "cancel"})
		_finish(NOT_SAVED)
		return
	_send({"k": "prepared"})


func _on_commit(from: int, id: Variant) -> void:
	if not TradeBook.is_trade_id(id) or not book.has_hold(id):
		return
	var live: bool = busy() and id == deal_id and from == partner and not i_started
	if not live:
		return  # A commit for an old hold only counts through "hold?" (it names the starter by key).
	var got: Dictionary = book.hold_of(id)["get"]
	if book.end_hold(id, true) == OK:
		_finish(DONE % _title_of(got))
	else:
		_finish(SAVE_LATER % [_title_of(book.hold_of(id).get("give", {})), _name(partner)])


func _give_back_hold(text: String) -> void:
	if book.end_hold(deal_id, false) != OK:
		text = SAVE_LATER % [_title_of(book.hold_of(deal_id).get("give", {})), _name(partner)]
	_finish(text)


## Someone holds trades and asks whether they finished. Only the starter (its key opens the id)
## answers, with its proof: nobody else can make it, so nobody else can end the hold.
func _on_hold_question(from: int, ids: Variant) -> void:
	if not ids is Array or (ids as Array).size() > MAX_HOLD_ASKS or not book.done_readable:
		return  # An unreadable trade record cannot say what finished: the hold waits.
	var answered: Dictionary[String, bool] = {}
	for id: Variant in ids:
		if not TradeBook.is_trade_id(id) or not book.started(id) or answered.has(id) or not _may_answer(from):
			continue
		answered[id] = true
		if busy() and id == deal_id:
			if from != partner and _name(from) != partner_name:
				continue  # Someone else asks about my live trade: not theirs to end.
			# The receiver came back while this side still waits on the old connection: that trade is
			# over now, and a late "prepared" from the old connection must not finish it.
			_finish(LEFT % _name(partner))
		var finished: bool = book.done.has(id)
		send_to.call(from, {"k": "hold", "id": id, "done": finished, "proof": book.proof_of(id, finished)})


## At most MAX_HOLD_ANSWERS answers a second to one player: made-up ids cannot make this side send so
## much that the lobby drops it.
func _may_answer(peer: int) -> bool:
	var now: int = Time.get_ticks_msec()
	var times: Array = _answer_times.get(peer, [])
	times = times.filter(func(t: int) -> bool: return now - t < 1000)
	if times.size() >= MAX_HOLD_ANSWERS:
		_answer_times[peer] = times
		return false
	times.append(now)
	_answer_times[peer] = times
	return true


func _on_hold_answer(from: int, id: Variant, finished: Variant, proof: Variant) -> void:
	if not TradeBook.is_trade_id(id) or not book.has_hold(id) or not finished is bool or not TradeBook.is_hash(proof):
		return
	if busy() and id == deal_id:
		return
	if not _asked.has("%s@%d" % [id, from]):
		return  # Only an answer to a question this side asked that player.
	var held: Dictionary = book.hold_of(id)
	if TradeBook.seal_of(proof) != held["seal" if finished else "seal_back"]:
		return  # Not the starter's proof of this outcome: someone else answered.
	var who: String = str(held["with"])
	if book.end_hold(id, finished) != OK:
		return
	if finished:
		told.emit(HOLD_FINISHED % [who, _title_of(held["get"])])
	else:
		told.emit(HOLD_RETURNED % [who, _title_of(held["give"])])
	changed.emit()
	if _session != null:
		meet(_session.players.keys())  # Holds past MAX_HOLD_ASKS are asked now (MAX_HOLD_ANSWERS has room).


func _from_referee(m: Dictionary) -> void:
	if what != FIGHT or not m.get("id") is String or m["id"] != deal_id or not busy():
		return
	match m["k"]:
		"fstart":
			_on_fight_start(m)
		"round":
			_on_round(m)


func _on_fight_start(m: Dictionary) -> void:
	if stage != Stage.FIGHT_WAIT:
		return
	var a: Variant = m.get("a")
	var b: Variant = m.get("b")
	if not (a is float or a is int) or not (b is float or b is int):
		return
	var sides: Array[int] = [int(a), int(b)]
	if not my_id in sides or not partner in sides or sides[0] == sides[1]:
		return
	var made: Array[Fighter] = []
	for wire: Variant in [m.get("fa"), m.get("fb")]:
		var clean: Dictionary = TradeBook.clean_fighter(wire, titans)
		var f: Fighter = Fighter.from_dict(titans, clean) if not clean.is_empty() else null
		if f == null:
			return
		f.hurt = 0
		made.append(f)
	fighters = made
	my_side = sides.find(my_id)
	# My own dark titan stays dark on my screen (it is sent as a plain one: pick_lead).
	var lead: Fighter = _fighter(lead_uid)
	if lead != null and lead.species.dark and lead.id == made[my_side].id:
		made[my_side].species = lead.species
	fight_lines = PackedStringArray(["%s and %s, go!" % [fighters[0].title(), fighters[1].title()]])
	move_sent = false
	stage = Stage.FIGHTING
	changed.emit()


func _on_round(m: Dictionary) -> void:
	var winner: Variant = m.get("winner")
	var events: Variant = m.get("events")
	if not (winner is float or winner is int) or not events is Array or (events as Array).size() > MAX_EVENTS:
		return
	# Before the fight began, a stop comes as "cancel" and a leaving player as player_left.
	if stage != Stage.FIGHTING:
		return
	var hurt: Variant = m.get("hurt")
	if hurt is Array and (hurt as Array).size() == 2:
		for side: int in 2:
			var value: int = TradeBook.whole((hurt as Array)[side])
			if value >= 0:
				fighters[side].hurt = mini(value, fighters[side].max_hp())
	for event: Variant in events:
		var line: String = _event_line(event)
		if not line.is_empty():
			fight_lines.append(line)
	move_sent = false
	if int(winner) == my_id:
		_over(YOU_WIN)
	elif int(winner) == partner:
		_over(THEY_WIN % _name(partner))
	else:
		changed.emit()


## A line for one event, made here from the event's numbers (no text from the network is shown).
func _event_line(event: Variant) -> String:
	if not event is Dictionary:
		return ""
	var e: Dictionary = event
	var side: int = TradeBook.whole(e.get("who"))
	if side < 0 or side > 1:
		return ""
	var f: Fighter = fighters[side]
	match e.get("kind"):
		"down":
			return "%s is worn out!" % f.title()
		"left":
			return "%s gave up." % _name(partner) if side != my_side else "You gave up."
		"guard", "heal", "attack":
			var moves: Array[GameTitans.Move] = FriendlyFight.moves_of(titans, f)
			var index: int = TradeBook.whole(e.get("move"))
			if index < 0 or index >= moves.size():
				return ""
			var line: String = "%s uses %s!" % [f.title(), moves[index].name]
			var amount: int = maxi(0, TradeBook.whole(e.get("amount")))
			if e.get("kind") == "heal":
				line += " +%d" % amount
			elif e.get("kind") == "attack":
				line += " -%d" % amount
				match e.get("word"):
					"super":
						line += " Super!"
					"weak":
						line += " Weak..."
			return line
	return ""


func _over(text: String) -> void:
	result = text
	stage = Stage.OVER
	told.emit(text)
	changed.emit()


func _finish(text: String) -> void:
	_reset()
	told.emit(text)
	changed.emit()


func _reset() -> void:
	stage = Stage.NONE
	what = ""
	deal_id = ""
	partner = 0
	partner_name = ""
	partner_seal = ""
	partner_seal_back = ""
	_with_hearts = false
	i_started = false
	my_uid = ""
	my_offer = {}
	their_offer = {}
	i_confirmed = false
	they_confirmed = false
	my_offers = 0
	their_offer_number = 0
	fighters = []
	lead_uid = ""
	my_side = -1
	fight_lines = PackedStringArray()
	move_sent = false
	hint = ""
	result = ""


static func _is_true(value: Variant) -> bool:
	return value is bool and value


func _send(m: Dictionary) -> void:
	m["id"] = deal_id
	send_to.call(partner, m)


func _to_referee(m: Dictionary) -> void:
	m["id"] = deal_id
	if my_id == 1 and referee != null:
		referee.receive(1, m)
	else:
		send_to.call(1, m)


func _fighter(uid: String) -> Fighter:
	for f: Fighter in party.fighters:
		if f.uid == uid:
			return f
	return null


func _name(peer: int) -> String:
	if peer == partner and not partner_name.is_empty():
		return partner_name
	return str(name_of.call(peer)) if name_of.is_valid() else "Your friend"


func _title_of(wire: Dictionary) -> String:
	var f: Fighter = Fighter.from_dict(titans, wire) if not wire.is_empty() else null
	return f.title() if f != null else "The titan"
