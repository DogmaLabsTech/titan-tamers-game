extends GameTest
## Trading story fighters (DealDesk + TradeBook): two players, each with their own made-up save file,
## joined by a link that carries every message as JSON (like the network) and can drop it at any
## point. A trade swaps exactly one fighter each (level, xp, nickname kept) and both saves read back
## so. A drop at every step leaves no fighter lost or doubled: before both wrote, nothing changes
## (a held fighter comes back when both meet again); after the starter wrote, the other finishes
## when both meet again. Messages twice, bad messages, one-fighter players, an old save.

## Ids in the made-up saves. Player A is peer 1 (the host), B peer 2.
const A_SAVE: String = '{"version": 1, "titans": [{"id": "bubbo", "nickname": "Blub", "card_version": "gold"}], "badges": ["first"], "mystery": {"keep": 1}, "fighters": [{"uid": "starter", "id": "cinderpup", "nickname": "Toasty", "level": 7, "xp": 30, "hurt": 3}, {"uid": "a2", "id": "sparkit", "nickname": "", "level": 5, "xp": 0, "hurt": 0, "shiny": "keep"}]}'
const B_SAVE: String = '{"version": 1, "titans": [], "fighters": [{"uid": "starter", "id": "bubbo", "nickname": "Splash", "level": 12, "xp": 99, "hurt": 0}, {"uid": "b2", "id": "vinelet", "nickname": "Leafy", "level": 3, "xp": 10, "hurt": 0}]}'
const ONE_SAVE: String = '{"version": 1, "titans": [], "fighters": [{"uid": "starter", "id": "zaplet", "nickname": "", "level": 4, "xp": 0, "hurt": 0}]}'

var dir: String
var saves: Array[GameSave] = []
## Messages on their way: [to peer, from peer, JSON text].
var queue: Array = []
var desks: Dictionary[int, DealDesk] = {}
var told: Dictionary[int, PackedStringArray] = {}


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	dir = "user://tests/%s/trade" % checkout
	await a_trade_swaps_one_each()
	await old_saves_load_and_keep_everything()
	await drop_before_confirm()
	await drop_after_one_confirm()
	await drop_after_the_receiver_wrote()
	await drop_after_the_starter_wrote()
	await late_prepared_after_asking_cannot_double()
	await every_message_twice()
	await a_failed_starter_write_gives_the_fighter_back()
	await one_fighter_cannot_trade()
	await bad_messages_are_dropped()
	await a_nickname_with_spaces_still_trades()
	await a_stranger_cannot_end_a_live_trade()
	await the_receiver_can_step_away_while_waiting()
	a_starter_made_in_memory_survives_a_merge()
	await finished_trades_are_never_trimmed()
	await an_unreadable_trade_record_is_kept()
	await saying_no_and_stopping()
	a_held_fighter_stays_away_when_another_copy_wrote()
	clear()
	for save: GameSave in saves:
		save.free()


# --- the two players ---

## A GameSave of the test's own (freed at the end; never the autoload's file).
func new_save() -> GameSave:
	var save := GameSave.new()
	saves.append(save)
	return save


func path_of(peer: int) -> String:
	return "%s/save-%d.json" % [dir, peer]


func clear() -> void:
	for peer: int in [1, 2]:
		for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
			if FileAccess.file_exists(path_of(peer) + suffix):
				DirAccess.remove_absolute(path_of(peer) + suffix)


func write(peer: int, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	for suffix: String in ["", ".bak"]:
		if FileAccess.file_exists(path_of(peer) + suffix):
			DirAccess.remove_absolute(path_of(peer) + suffix)
	var out: FileAccess = FileAccess.open(path_of(peer), FileAccess.WRITE)
	out.store_string(text)
	out.close()


## A player's desk on their own save (a GameSave of its own, never the autoload's file).
func open_desk(peer: int) -> DealDesk:
	var save: GameSave = new_save()
	save.use_file(path_of(peer))
	var desk: DealDesk = DealDesk.make(Party.open(save, GameTitans.of(root)), GameTitans.of(root))
	desk.my_id = peer
	desk.send_to = func(to: int, m: Dictionary) -> void: queue.append([to, peer, JSON.stringify(m)])
	desk.name_of = func(p: int) -> String: return "Quibble" if p == 2 else "Zorblax"
	told[peer] = PackedStringArray()
	desk.told.connect(func(text: String) -> void: told[peer].append(text))
	desks[peer] = desk
	return desk


## Fresh saves and desks for both players.
func start(a_text: String = A_SAVE, b_text: String = B_SAVE) -> void:
	queue.clear()
	desks.clear()
	write(1, a_text)
	write(2, b_text)
	open_desk(1)
	open_desk(2)


## Delivers queued messages, in order, until none are left. `drop` (message -> bool) cuts the link
## at the first message it returns true for: that message and every later one are lost, and both
## players hear the other left. `twice` delivers each message two times.
func pump(drop: Callable = Callable(), twice: bool = false) -> void:
	var guard: int = 0
	while not queue.is_empty() and guard < 200:
		guard += 1
		var item: Array = queue.pop_front()
		var m: Dictionary = JSON.parse_string(item[2])
		if drop.is_valid() and drop.call(m, item[1]):
			queue.clear()
			cut()
			return
		for i: int in (2 if twice else 1):
			desks[item[0]].receive(item[1], m.duplicate(true))
	await process_frame


func cut() -> void:
	desks[1].player_left(2)
	desks[2].player_left(1)


## The players meet again in a new lobby: both games read their saves afresh.
func meet_again() -> void:
	queue.clear()
	open_desk(1)
	open_desk(2)
	desks[1].meet([1, 2])
	desks[2].meet([1, 2])
	await pump()


## The steps up to both pressing Confirm (A offers its "a2", B its "b2"). `stop_after` ends early.
func trade_until(stop_after: String = "") -> void:
	check(desks[1].ask(2, DealDesk.TRADE) == "", "A can ask B to trade")
	await pump()
	check(desks[2].stage == DealDesk.Stage.ASKED, "B is asked")
	desks[2].answer(true)
	await pump()
	desks[1].offer("a2")
	desks[2].offer(uid_of(desks[2], "vinelet"))
	await pump()
	if stop_after == "offers":
		return
	desks[1].confirm()
	await pump()
	if stop_after == "one confirm":
		return
	desks[2].confirm()


func uid_of(desk: DealDesk, species: String) -> String:
	for f: Fighter in desk.party.fighters:
		if f.id == species:
			return f.uid
	return ""


# --- what the saves hold, read from the files ---

## Each fighter in a save file as "species/nickname/level/xp", sorted (held ones too, marked).
func fighters_on_disk(peer: int) -> Array:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(peer)))
	var out: Array = []
	for f: Variant in data.get("fighters", []):
		out.append("%s/%s/%d/%d" % [f["id"], f["nickname"], int(f["level"]), int(f["xp"])])
	for hold: Variant in data.get("trade_pending", []):
		var g: Dictionary = hold["give"]
		out.append("held:%s/%s/%d/%d" % [g["id"], g["nickname"], int(g["level"]), int(g["xp"])])
	out.sort()
	return out


## Every fighter in both saves, held ones counted as their owner's, without the "held:" mark.
func everyone() -> Array:
	var all: Array = []
	for peer: int in [1, 2]:
		for entry: String in fighters_on_disk(peer):
			all.append(entry.trim_prefix("held:"))
	all.sort()
	return all


const A_BEFORE: Array = ["cinderpup/Toasty/7/30", "sparkit//5/0"]
const B_BEFORE: Array = ["bubbo/Splash/12/99", "vinelet/Leafy/3/10"]
const A_AFTER: Array = ["cinderpup/Toasty/7/30", "vinelet/Leafy/3/10"]
const B_AFTER: Array = ["bubbo/Splash/12/99", "sparkit//5/0"]


func expect_unchanged(what: String) -> void:
	check(fighters_on_disk(1) == A_BEFORE, "%s: A's save keeps its fighters (got %s)" % [what, fighters_on_disk(1)])
	check(fighters_on_disk(2) == B_BEFORE, "%s: B's save keeps its fighters (got %s)" % [what, fighters_on_disk(2)])


func expect_finished(what: String) -> void:
	check(fighters_on_disk(1) == A_AFTER, "%s: A has B's fighter (got %s)" % [what, fighters_on_disk(1)])
	check(fighters_on_disk(2) == B_AFTER, "%s: B has A's fighter (got %s)" % [what, fighters_on_disk(2)])


## No fighter lost or doubled, whatever happened: the four fighters are still four.
func expect_none_lost_or_doubled(what: String) -> void:
	var all: Array = everyone()
	var start_set: Array = A_BEFORE + B_BEFORE
	start_set.sort()
	check(all == start_set, "%s: the same four fighters, none lost or doubled (got %s)" % [what, all])


# --- the checks ---

func a_trade_swaps_one_each() -> void:
	start()
	await trade_until()
	await pump()
	expect_finished("a trade")
	check(desks[1].stage == DealDesk.Stage.NONE and desks[2].stage == DealDesk.Stage.NONE, "both are back in the lobby")
	check(told[1][-1] == DealDesk.DONE % "Leafy" and told[2][-1] == DealDesk.DONE % "sparkit".capitalize(), "both are told what they got (got %s / %s)" % [told[1], told[2]])
	# Both saves read back from disk with exactly that, the new fighter rested and with an own uid.
	for peer: int in [1, 2]:
		var save: GameSave = new_save()
		save.use_file(path_of(peer))
		var party: Party = Party.open(save, GameTitans.of(root))
		var uids: Array = party.fighters.map(func(f: Fighter) -> String: return f.uid)
		check(uids.size() == 2 and uids[0] != uids[1], "player %d's fighters have different uids (got %s)" % [peer, uids])
		check(party.fighters[1].hurt == 0, "the traded fighter arrives rested")
		var book: TradeBook = TradeBook.open(party)
		check(book.pending.is_empty(), "player %d has nothing on hold" % peer)
		check(book.done.size() == (1 if peer == 1 else 0), "only the starter notes the trade as done")
	check(desks[1].party.fighters[0].hurt == 3, "the fighter A kept is as it was")


func old_saves_load_and_keep_everything() -> void:
	start()
	await trade_until()
	await pump()
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(1)))
	check(data["badges"] == ["first"], "the badge 'first' is kept (got %s)" % [data.get("badges")])
	check(data["mystery"] is Dictionary and int(data["mystery"].get("keep", 0)) == 1, "a field this game does not know is kept")
	check(data["titans"].size() == 1 and data["titans"][0]["card_version"] == "gold", "the card collection is untouched")
	var b_data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(2)))
	var given: Array = b_data["fighters"].filter(func(f: Dictionary) -> bool: return f["id"] == "sparkit")
	check(not given.is_empty() and not given[0].has("shiny"), "only the wire fields travel (got %s)" % [given])
	# A save with none of the new fields opens a desk without writing anything.
	write(1, A_SAVE)
	open_desk(1)
	check(FileAccess.get_file_as_string(path_of(1)) == A_SAVE, "opening trades on an old save writes nothing")
	check(desks[1].book.pending.is_empty() and desks[1].book.done.is_empty() and desks[1].book.key.is_empty(), "an old save has no trades")


func drop_before_confirm() -> void:
	start()
	await trade_until("offers")
	cut()
	await pump()
	expect_unchanged("a drop before Confirm")
	check(told[1][-1] == DealDesk.LEFT % "Quibble", "A is told plainly (got %s)" % [told[1]])


func drop_after_one_confirm() -> void:
	start()
	await trade_until("one confirm")
	cut()
	await pump()
	expect_unchanged("a drop after one Confirm")
	# B confirms (B has both confirms, so it holds its fighter), but A never hears B's confirm.
	start()
	await trade_until("one confirm")
	desks[2].confirm()
	await pump(func(m: Dictionary, _from: int) -> bool: return m["k"] == "confirm")
	check(fighters_on_disk(1) == A_BEFORE, "B's confirm lost: A wrote nothing")
	expect_none_lost_or_doubled("B's confirm lost")
	await meet_again()
	expect_unchanged("B's confirm lost, then meeting again")


func drop_after_the_receiver_wrote() -> void:
	start()
	await trade_until()
	# B held its fighter and said "prepared"; the link drops before A hears it.
	await pump(func(m: Dictionary, _from: int) -> bool: return m["k"] == "prepared")
	check(fighters_on_disk(1) == A_BEFORE, "A wrote nothing")
	check(fighters_on_disk(2) == ["bubbo/Splash/12/99", "held:vinelet/Leafy/3/10"], "B's fighter waits on hold (got %s)" % [fighters_on_disk(2)])
	expect_none_lost_or_doubled("a drop after B's write")
	check(told[2][-1] == DealDesk.LEFT_ON_HOLD % ["Zorblax", "Leafy"], "B is told its fighter waits (got %s)" % [told[2]])
	# B's own game restarts before they meet: the hold is still there, and still not doubled.
	open_desk(2)
	check(desks[2].book.has_hold(desks[2].book.pending[0]["id"]) and desks[2].party.fighters.size() == 1, "the hold survives a restart")
	await meet_again()
	expect_unchanged("meeting again after a drop before A wrote")
	check(told[2][-1] == DealDesk.HOLD_RETURNED % ["Zorblax", "Leafy"], "B is told Leafy is back (got %s)" % [told[2]])


func drop_after_the_starter_wrote() -> void:
	start()
	await trade_until()
	# A swapped and said "commit"; the link drops before B hears it.
	await pump(func(m: Dictionary, _from: int) -> bool: return m["k"] == "commit")
	check(fighters_on_disk(1) == A_AFTER, "A finished")
	check(fighters_on_disk(2) == ["bubbo/Splash/12/99", "held:vinelet/Leafy/3/10"], "B's fighter is on hold, not doubled with A's copy")
	await meet_again()
	expect_finished("meeting again after A wrote")
	check(told[2][-1] == DealDesk.HOLD_FINISHED % ["Zorblax", "sparkit".capitalize()], "B is told the trade finished (got %s)" % [told[2]])
	# Meeting a third time changes nothing more.
	await meet_again()
	expect_finished("meeting a third time")


## B comes back (a new connection) while A still waits on the old one, and B's "prepared" from the
## old connection reaches A only after B asked about its hold: A must not finish then (B already
## took its fighter back).
func late_prepared_after_asking_cannot_double() -> void:
	start()
	await trade_until()
	var late: Array = []
	while not queue.is_empty():
		var item: Array = queue.pop_front()
		if JSON.parse_string(item[2])["k"] == "prepared":
			late.append(item)
		else:
			desks[item[0]].receive(item[1], JSON.parse_string(item[2]))
	check(desks[1].stage == DealDesk.Stage.WAITING, "A still waits on the old connection")
	# B's game restarts and joins again (a new desk); A's desk is the same one, still waiting.
	desks[2].player_left(1)
	open_desk(2)
	desks[2].meet([1, 2])
	await pump()
	check(desks[1].stage == DealDesk.Stage.NONE, "A's old trade ended when B asked about it")
	queue.append_array(late)
	await pump()
	expect_unchanged("a late prepared after B asked")
	expect_none_lost_or_doubled("a late prepared after B asked")


func every_message_twice() -> void:
	start()
	check(desks[1].ask(2, DealDesk.TRADE) == "", "A asks")
	await pump(Callable(), true)
	desks[2].answer(true)
	await pump(Callable(), true)
	desks[1].offer("a2")
	desks[2].offer(uid_of(desks[2], "vinelet"))
	await pump(Callable(), true)
	desks[1].confirm()
	desks[2].confirm()
	await pump(Callable(), true)
	expect_finished("every message twice")
	expect_none_lost_or_doubled("every message twice")
	check(desks[1].party.fighters.size() == 2 and desks[2].party.fighters.size() == 2, "nobody got a second copy")


func a_failed_starter_write_gives_the_fighter_back() -> void:
	start()
	await trade_until()
	# A's file is from a newer game: A cannot write, so it says cancel and B's hold ends.
	var newer: String = FileAccess.get_file_as_string(path_of(1)).replace('"version": 1', '"version": 99')
	write(1, newer)
	desks[1].party.save.load_game()
	await pump()
	expect_none_lost_or_doubled("A could not save")
	check(fighters_on_disk(2) == B_BEFORE, "B's fighter came back (got %s)" % [fighters_on_disk(2)])
	check(told[1][-1] == DealDesk.NOT_SAVED, "A is told nothing changed (got %s)" % [told[1]])


func one_fighter_cannot_trade() -> void:
	start(A_SAVE, ONE_SAVE)
	check(desks[2].ask(1, DealDesk.TRADE) == DealDesk.ONE_FIGHTER, "one fighter: asking says why not")
	check(desks[2].party.take_fighter("starter") == null, "the last fighter cannot be taken away")
	desks[1].ask(2, DealDesk.TRADE)
	await pump()
	desks[2].answer(true)
	await pump()
	check(told[2][-1] == DealDesk.ONE_FIGHTER and told[1][-1] == DealDesk.SAID_NO % "Quibble", "one fighter: saying yes becomes no (got %s)" % [told[1]])
	check(desks[2].book.hold("aaaaaaaaaaaaaaaa-00000000", "x", "ab".repeat(32), "cd".repeat(32), "starter", {"id": "bubbo", "nickname": "", "level": 1, "xp": 0}) != OK, "a hold of the last fighter is refused")
	check(fighters_on_disk(2) == ["zaplet//4/0"] or not FileAccess.get_file_as_string(path_of(2)).contains("trade_pending"), "the one-fighter save is unchanged")


func bad_messages_are_dropped() -> void:
	start()
	await trade_until("offers")
	var good: Dictionary = desks[1].their_offer.duplicate()
	var bad_offers: Array = [
		"junk", 5, null, {}, {"id": "not-a-titan", "nickname": "", "level": 3, "xp": 0},
		{"id": "vinelet", "nickname": "", "level": 99, "xp": 0}, {"id": "vinelet", "nickname": "", "level": 0, "xp": 0},
		{"id": "vinelet", "nickname": "", "level": 3.5, "xp": 0}, {"id": "vinelet", "nickname": "", "level": "3", "xp": 0},
		{"id": "vinelet", "nickname": "", "level": 3, "xp": 100}, {"id": "vinelet", "nickname": "x".repeat(200), "level": 3, "xp": 0},
		{"id": "vinelet", "nickname": "", "level": 3, "xp": 0, "uid": "starter"}, {"id": "vinelet", "nickname": 7, "level": 3, "xp": 0},
		{"id": "vinelet", "nickname": "", "level": 1e300, "xp": 0},
	]
	for bad: Variant in bad_offers:
		desks[1].receive(2, {"k": "offer", "id": desks[1].deal_id, "f": bad})
		check(desks[1].their_offer == good, "a bad offer is dropped: %s" % [bad])
	# Messages for another trade, from another player, of no kind, or with a wrong id.
	desks[1].receive(3, {"k": "offer", "id": desks[1].deal_id, "f": {"id": "bubbo", "nickname": "", "level": 3, "xp": 0}})
	desks[1].receive(2, {"k": "offer", "id": "ffffffffffffffff-00000000", "f": {"id": "bubbo", "nickname": "", "level": 3, "xp": 0}})
	check(desks[1].their_offer == good, "offers from someone else or for another trade are dropped")
	desks[1].receive(2, {"k": "confirm", "id": desks[1].deal_id, "mine": {"id": "bubbo", "nickname": "", "level": 50, "xp": 0}, "yours": desks[1].my_offer})
	check(not desks[1].they_confirmed, "a confirm for other fighters than shown does not count")
	for junk: Dictionary in [{"k": "commit", "id": 5}, {"k": "hold", "id": "zz", "done": true}, {"k": "hold?", "id": []},
			{"k": "round", "id": "f-00000000", "winner": 1}, {"k": "ask", "what": "trade", "id": "nope"}, {"k": "prepared"}]:
		desks[2].receive(1, junk)
	check(desks[2].stage == DealDesk.Stage.PICKING, "junk messages change nothing")
	# A "hold" answer nobody asked for cannot end a hold.
	desks[1].confirm()
	desks[2].confirm()
	await pump(func(m: Dictionary, _from: int) -> bool: return m["k"] == "prepared")
	var held_id: String = desks[2].book.pending[0]["id"]
	desks[2].receive(3, {"k": "hold", "id": held_id, "done": true})
	check(desks[2].book.has_hold(held_id), "an answer from someone who was not asked is ignored")
	# A third player in the lobby is asked too (it could be the starter under a new name), but it
	# cannot make the starter's proof, so its answer, either way, cannot end the hold.
	desks[2].meet([1, 2, 3])
	queue.clear()
	for fake: Dictionary in [{"k": "hold", "id": held_id, "done": true}, {"k": "hold", "id": held_id, "done": true, "proof": "ab".repeat(32)},
			{"k": "hold", "id": held_id, "done": false, "proof": desks[2].book.hold_of(held_id)["seal_back"]}]:
		desks[2].receive(3, fake)
	check(desks[2].book.has_hold(held_id), "an answer without the starter's proof cannot end a hold")
	check(not FileAccess.get_file_as_string(path_of(2)).contains(desks[1].book.secret), "the starter's secret never reaches the other save")
	check(desks[2].book.hold_of(held_id)["seal"] == TradeBook.seal_of(desks[1].book.proof_of(held_id, true)), "the hold keeps the starter's seal")
	desks[2].receive(1, {"k": "commit", "id": held_id})
	check(desks[2].book.has_hold(held_id), "a commit after the trade ended only counts through asking")
	# The third player asks the starter itself and overhears the true answer (A never swapped: "back").
	desks[1].receive(3, {"k": "hold?", "ids": [held_id]})
	var overheard: Dictionary = JSON.parse_string(queue.pop_back()[2])
	check(overheard.get("done") == false, "the starter tells the truth: not finished")
	desks[2].receive(3, {"k": "hold", "id": held_id, "done": true, "proof": overheard["proof"]})
	check(desks[2].book.has_hold(held_id), "an overheard proof cannot say the trade finished")
	desks[2].receive(3, {"k": "hold", "id": held_id, "done": false, "proof": overheard["proof"]})
	check(not desks[2].book.has_hold(held_id), "passed on, the true answer ends the hold the true way")
	expect_unchanged("bad messages")
	# Made-up ids on the starter's key: it answers at most MAX_HOLD_ANSWERS a second to one player.
	queue.clear()
	for round_number: int in 3:
		var made_up: Array = []
		for i: int in DealDesk.MAX_HOLD_ASKS:
			made_up.append("%s-%08x" % [desks[1].book.key, round_number * 100 + i])
		desks[1].receive(3, {"k": "hold?", "ids": made_up})
	check(queue.size() > 0 and queue.size() <= DealDesk.MAX_HOLD_ANSWERS, "made-up questions get a limited number of answers (got %d)" % queue.size())
	queue.clear()


## A nickname that changes when cleaned (spaces around it): both confirms still match, the trade ends.
func a_nickname_with_spaces_still_trades() -> void:
	start()
	for f: Fighter in desks[1].party.fighters:
		if f.uid == "a2":
			f.nickname = "  Rex "
	await trade_until()
	await pump()
	check(desks[1].stage == DealDesk.Stage.NONE and desks[2].stage == DealDesk.Stage.NONE, "a padded nickname trades (stages %s / %s)" % [desks[1].stage, desks[2].stage])
	check(fighters_on_disk(2).has("sparkit/Rex/5/0"), "B gets Rex, cleaned (got %s)" % [fighters_on_disk(2)])
	expect_none_lost_or_doubled_any("a padded nickname")


func expect_none_lost_or_doubled_any(what: String) -> void:
	check(everyone().size() == 4, "%s: still four fighters (got %s)" % [what, everyone()])


## Someone else asks the starter about its live trade: no answer, and the trade goes on.
func a_stranger_cannot_end_a_live_trade() -> void:
	start()
	await trade_until()
	var late: Array = []
	while not queue.is_empty():
		var item: Array = queue.pop_front()
		if JSON.parse_string(item[2])["k"] == "prepared":
			late.append(item)
		else:
			desks[item[0]].receive(item[1], JSON.parse_string(item[2]))
	check(desks[1].stage == DealDesk.Stage.WAITING, "A waits for B's prepared")
	desks[1].receive(3, {"k": "hold?", "ids": [desks[1].deal_id]})
	check(desks[1].stage == DealDesk.Stage.WAITING and queue.is_empty(), "a stranger's question about the live trade is not answered")
	# B's own lobby list changes meanwhile: it does not ask about its live hold.
	desks[2].meet([1, 2, 3])
	check(queue.is_empty(), "the live trade's hold is not asked about")
	queue.append_array(late)
	await pump()
	expect_finished("a stranger's question")


## The receiver waits for the starter's swap and steps away: its fighter stays on hold, a late
## commit changes nothing, and the next meeting finishes the trade.
func the_receiver_can_step_away_while_waiting() -> void:
	start()
	await trade_until()
	var late: Array = []
	while not queue.is_empty():
		var item: Array = queue.pop_front()
		if JSON.parse_string(item[2])["k"] == "commit":
			late.append(item)
		else:
			desks[item[0]].receive(item[1], JSON.parse_string(item[2]))
	check(desks[2].stage == DealDesk.Stage.WAITING and desks[2].can_step_away(), "B waits for A's swap and may step away")
	check(not desks[1].can_step_away(), "the starter cannot step away")
	desks[2].cancel()
	check(desks[2].stage == DealDesk.Stage.NONE and told[2][-1] == DealDesk.STOPPED_ON_HOLD % "Leafy", "B steps away, told its fighter waits (got %s)" % [told[2]])
	var held_id: String = desks[2].book.pending[0]["id"]
	for item: Array in late:
		desks[item[0]].receive(item[1], JSON.parse_string(item[2]))
	check(desks[2].book.has_hold(held_id), "a late commit after stepping away changes nothing")
	check(queue.any(func(item: Array) -> bool: return item[0] == 1 and JSON.parse_string(item[2])["k"] == "hold?"), "B asks A about its hold at once")
	# No new lobby: A's answer to that question finishes the trade.
	await pump()
	check(not desks[2].book.has_hold(held_id), "the hold ends without waiting for the next meeting")
	expect_finished("stepping away, asked at once")


## Every trade the starter finished stays in its record: a hold may ask about the oldest one later.
func finished_trades_are_never_trimmed() -> void:
	var old_ids: Array = []
	for i: int in 450:
		old_ids.append("00000000000000ff-%08x" % i)
	start(A_SAVE.replace('"badges"', '"trades_done": %s, "badges"' % JSON.stringify(old_ids)))
	await trade_until()
	await pump()
	expect_finished("a trade after 450 others")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(1)))
	var kept: Array = data["trades_done"]
	check(kept.size() == 451 and kept.has(old_ids[0]) and kept.has(desks[1].book.done[-1]), "all 451 finished ids are kept, the oldest too (got %d)" % kept.size())


## A trades_done that is not a list stays as it was; that save starts no trade and answers no hold question.
func an_unreadable_trade_record_is_kept() -> void:
	var key: String = "0123456789abcdef"
	start(A_SAVE.replace('"badges"', '"trade_key": "%s", "trade_secret": "%s", "trades_done": "junk", "badges"' % [key, "ab".repeat(32)]))
	check(not desks[1].book.done_readable, "the record is seen as unreadable")
	check(desks[1].ask(2, DealDesk.TRADE) == DealDesk.NO_TRADE_RECORD and desks[1].stage == DealDesk.Stage.NONE, "that save cannot start a trade")
	check(desks[1].book.swap(key + "-00000001", "a2", {"id": "bubbo", "nickname": "", "level": 2, "xp": 0}) == ERR_INVALID_DATA, "nor swap")
	desks[1].receive(2, {"k": "hold?", "ids": [key + "-00000001"]})
	check(queue.is_empty(), "nor answer a hold question (it cannot tell what finished)")
	desks[1].party.coins += 5
	check(desks[1].party.persist_with(desks[1].book.put) == OK, "the save still writes")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(1)))
	check(str(data.get("trades_done")) == "junk" and data.get("trades_done") is String, "the unreadable record is kept as it was (got %s)" % [data.get("trades_done")])
	check(fighters_on_disk(1) == A_BEFORE, "and the fighters are untouched")
	check(desks[2].ask(1, DealDesk.TRADE) == "", "the other player can still ask")
	desks[2].cancel()
	queue.clear()


## A save with no fighters yet (the starter is made in memory) keeps that starter through a merge.
func a_starter_made_in_memory_survives_a_merge() -> void:
	write(2, '{"version": 1, "titans": []}')
	var save: GameSave = new_save()
	save.use_file(path_of(2))
	var party: Party = Party.open(save, GameTitans.of(root))
	check(party.fighters.size() == 1 and party.fighters[0].uid == "starter", "the starter is made in memory")
	var other_save: GameSave = new_save()
	other_save.use_file(path_of(2))
	other_save.load_game()
	# Another screen (not the party) writes its own field first: the file still lists no fighters.
	other_save.set_field("seen_test", ["bubbo"])
	check(other_save.save_game() == OK, "another screen writes first")
	party.coins += 10
	check(party.persist() == OK, "this copy merges and writes")
	check(party.fighters.size() == 1 and fighters_on_disk(2).size() == 1, "the starter is still there (got %s)" % [fighters_on_disk(2)])


func saying_no_and_stopping() -> void:
	start()
	desks[1].ask(2, DealDesk.TRADE)
	await pump()
	desks[2].answer(false)
	await pump()
	check(desks[1].stage == DealDesk.Stage.NONE and told[1][-1] == DealDesk.SAID_NO % "Quibble", "a no is told plainly")
	# Asking someone who is busy.
	desks[1].ask(2, DealDesk.TRADE)
	await pump()
	var third: Array = []
	desks[2].send_to = func(to: int, m: Dictionary) -> void:
		if to == 3:
			third.append(m)
		else:
			queue.append([to, 2, JSON.stringify(m)])
	desks[2].receive(3, {"k": "ask", "what": "fight", "id": "f-0000abcd"})
	check(third.size() == 1 and third[0]["yes"] == false and third[0]["busy"] == true, "someone busy says so")
	desks[2].answer(true)
	await pump()
	desks[1].offer("a2")
	await pump()
	desks[2].cancel()
	await pump()
	check(desks[1].stage == DealDesk.Stage.NONE and told[1][-1] == DealDesk.STOPPED_BY_THEM % "Quibble", "a stop is told plainly")
	expect_unchanged("stopping before Confirm")
	# After both confirmed, B's Stop only steps away: the trade still finishes (at the next meeting).
	start()
	await trade_until()
	desks[2].cancel()
	await pump()
	await meet_again()
	expect_finished("B's cancel after both confirmed")
	# A stops before B's confirm reaches it, while B already holds: B gets its fighter back.
	start()
	await trade_until()
	desks[1].cancel()
	await pump()
	expect_unchanged("A stopped while B held")
	check(told[2][-1] == DealDesk.STOPPED_BY_THEM % "Zorblax", "B is told A stopped (got %s)" % [told[2]])


## Another copy of the game wrote the file after B's fighter went on hold: the hold stays, and the
## fighter does not come back through the merge.
func a_held_fighter_stays_away_when_another_copy_wrote() -> void:
	write(2, B_SAVE)
	var save: GameSave = new_save()
	save.use_file(path_of(2))
	var party: Party = Party.open(save, GameTitans.of(root))
	var book: TradeBook = TradeBook.open(party)
	# The other copy reads the file now, before the hold.
	var other_save: GameSave = new_save()
	other_save.use_file(path_of(2))
	var other: Party = Party.open(other_save, GameTitans.of(root))
	check(book.hold("0123456789abcdef-00000001", "Zorblax", "ab".repeat(32), "cd".repeat(32), "b2", {"id": "sparkit", "nickname": "", "level": 5, "xp": 0}) == OK, "the hold is written")
	other.coins += 10
	check(other.persist() == OK, "the other copy writes too (and merges)")
	check(fighters_on_disk(2) == ["bubbo/Splash/12/99", "held:vinelet/Leafy/3/10"], "the held fighter did not come back (got %s)" % [fighters_on_disk(2)])
	# And the other way: the other copy writes first, then the hold merges into it.
	write(2, B_SAVE)
	save.use_file(path_of(2))
	party = Party.open(save, GameTitans.of(root))
	book = TradeBook.open(party)
	other_save.use_file(path_of(2))
	other = Party.open(other_save, GameTitans.of(root))
	other.coins += 10
	other.persist()
	check(book.hold("0123456789abcdef-00000002", "Zorblax", "ab".repeat(32), "cd".repeat(32), "b2", {"id": "sparkit", "nickname": "", "level": 5, "xp": 0}) == OK, "the hold merges into the other copy's write")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(2)))
	check(int(data["coins"]) == 60, "the other copy's coins are kept (got %s)" % [data.get("coins")])
	check(fighters_on_disk(2) == ["bubbo/Splash/12/99", "held:vinelet/Leafy/3/10"], "the hold is in the merged file (got %s)" % [fighters_on_disk(2)])
