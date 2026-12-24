extends GameTest
## Trades with the messages of both players crossing in many orders (seeded, so a failure comes back), the two pressing
## what the screen lets them press at any moment. After each: nobody is left waiting for ever, both can leave, and once
## they have met again every titan is in exactly one save. Also with the link cut at every step, with a game closed and
## opened again there, and with the messages of one player overtaking each other. And two who ask each other at the same
## moment, and values of the wrong kind. The two saves are made-up files of the test's own.

## Trades played, of each kind.
const CROSSING: int = 150
const CUT: int = 250
const SHUFFLED: int = 100
## The titans' nicknames, all different, so each can be counted. (Two of B's are alike but for the name.)
const A_TITANS: Array[String] = ["Ada", "Abe", "Ali"]
const B_TITANS: Array[String] = ["Bea", "Bob", "Bix"]

var dir: String
var rng := RandomNumberGenerator.new()
var saves: Array[GameSave] = []
var desks: Dictionary[int, DealDesk] = {}
## Messages on their way, from each player: JSON texts, first sent first.
var lines: Dictionary[int, Array] = {}
var told: Dictionary[int, PackedStringArray] = {}
var finished: int = 0


func run() -> void:
	dir = "user://tests/%s/trade-orders" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(dir)
	the_same_titan_again_while_a_confirm_is_on_its_way()
	another_titan_and_back_while_a_confirm_is_on_its_way()
	a_partner_who_wrote_too_early_gets_its_titan_back()
	the_asker_can_stop_while_it_waits()
	two_who_ask_each_other_get_their_deal()
	an_asker_who_stopped_leaves_nobody_picking_alone()
	values_of_the_wrong_kind()
	cut_at_every_step()
	for i: int in CROSSING:
		play(i, "crossing")
		await process_frame
	check(finished > CROSSING / 5, "many of the trades went through (%d of %d)" % [finished, CROSSING])
	for i: int in CUT:
		play(i, "cut")
		await process_frame
	for i: int in SHUFFLED:
		play(i, "shuffled")
		await process_frame
	free_saves()
	for peer: int in [1, 2]:
		for suffix: String in ["", ".bak"]:
			if FileAccess.file_exists(path_of(peer) + suffix):
				DirAccess.remove_absolute(path_of(peer) + suffix)


# --- the two players (A is peer 1, B peer 2) ---

func path_of(peer: int) -> String:
	return "%s/save-%d.json" % [dir, peer]


func start() -> void:
	free_saves()
	for peer: int in [1, 2]:
		var fighters: Array = []
		for title: String in (A_TITANS if peer == 1 else B_TITANS):
			fighters.append({"uid": title, "id": "bubbo", "nickname": title, "level": 5})
		var out: FileAccess = FileAccess.open(path_of(peer), FileAccess.WRITE)
		out.store_string(JSON.stringify({"version": 1, "titans": [], "fighters": fighters}))
		out.close()
		open_desk(peer)


func free_saves() -> void:
	for save: GameSave in saves:
		save.free()
	saves.clear()


## A player's game (again): it reads its save, with nothing on its way.
func open_desk(peer: int) -> void:
	var save := GameSave.new()
	saves.append(save)
	save.use_file(path_of(peer))
	var desk: DealDesk = DealDesk.make(Party.open(save, GameTitans.of(root)), GameTitans.of(root))
	desk.my_id = peer
	desk.send_to = func(_to: int, m: Dictionary) -> void: (lines[peer] as Array).append(JSON.stringify(m))
	desk.name_of = func(p: int) -> String: return "Quibble" if p == 2 else "Zorblax"
	desk.told.connect(func(text: String) -> void: told[peer].append(text))
	desks[peer] = desk
	lines[peer] = []
	told[peer] = PackedStringArray()


## The next message of `from` arrives (or, `at` given, one that overtakes the others).
func deliver(from: int, at: int = 0) -> void:
	var text: String = lines[from].pop_at(at)
	desks[3 - from].receive(from, JSON.parse_string(text))


func deliver_all() -> void:
	var guard: int = 0
	while (not lines[1].is_empty() or not lines[2].is_empty()) and guard < 1000:
		guard += 1
		deliver(1 if lines[2].is_empty() or (not lines[1].is_empty() and rng.randi() % 2 == 0) else 2)
	check(guard < 1000, "the two games stop talking")


func stages() -> String:
	return "%s, %s" % [DealDesk.Stage.keys()[desks[1].stage], DealDesk.Stage.keys()[desks[2].stage]]


func both_out() -> bool:
	return desks[1].stage == DealDesk.Stage.NONE and desks[2].stage == DealDesk.Stage.NONE


## A trade asked for and agreed to, each with a titan picked.
func start_picked() -> void:
	start()
	desks[1].ask(2, DealDesk.TRADE)
	deliver_all()
	desks[2].answer(true)
	deliver_all()
	desks[1].offer("Ada")
	desks[2].offer("Bea")
	deliver_all()


## Who has which titan, from the files: [A's, B's], a held one still its owner's.
func on_disk() -> Array:
	var out: Array = []
	for peer: int in [1, 2]:
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(peer)))
		var names: Array = data["fighters"].map(func(f: Dictionary) -> String: return f["nickname"])
		for hold: Dictionary in data.get("trade_pending", []):
			names.append(hold["give"]["nickname"])
		names.sort()
		out.append(names)
	return out


## Both can leave, and after they met again every titan is in exactly one save and none is on hold.
func all_is_well(what: String) -> void:
	for peer: int in [1, 2]:
		desks[peer].cancel()
	check(both_out(), "%s: both can stop at once (%s)" % [what, stages()])
	deliver_all()
	check(both_out(), "%s: both are out of the trade (%s)" % [what, stages()])
	for peer: int in [1, 2]:
		desks[peer].player_left(3 - peer)
		open_desk(peer)
	for peer: int in [1, 2]:
		desks[peer].meet([1, 2])
	deliver_all()
	var have: Array = on_disk()
	var all: Array = have[0] + have[1]
	all.sort()
	check(all == ["Abe", "Ada", "Ali", "Bea", "Bix", "Bob"], "%s: every titan is there exactly once (%s)" % [what, have])
	check(have[0].size() == 3, "%s: a trade is one for one (%s)" % [what, have])
	check(desks[1].book.pending.is_empty() and desks[2].book.pending.is_empty(), "%s: nothing is left on hold" % what)


# --- many orders ---

func play(number: int, kind: String) -> void:
	rng.seed = hash("%s %d" % [kind, number])
	seed(rng.seed)
	var what: String = "%s %d" % [kind, number]
	start()
	var steps: int = 20 + number % 60
	for i: int in steps:
		var from: int = 1 + rng.randi() % 2
		if rng.randi() % 5 < 2:
			press_something(from)
		elif not lines[from].is_empty():
			deliver(from, rng.randi() % lines[from].size() if kind == "shuffled" else 0)
	if kind == "cut":
		# What was on its way is lost; both hear the other left; one of them or both close the game.
		cut(what, rng.randi() % 4)
	else:
		deliver_all()
		if kind == "crossing":
			both_see_the_same(what)
	all_is_well(what)
	if on_disk()[0] != ["Abe", "Ada", "Ali"]:
		finished += 1


## The link is cut: what is on its way is lost and both hear that the other left. `closed`: whose game is closed and opened
## again (1: A's, 2: B's, 3: both).
func cut(what: String, closed: int) -> void:
	for peer: int in [1, 2]:
		lines[peer].clear()
		desks[peer].player_left(3 - peer)
	check(both_out(), "%s: the cut ends the trade for both (%s)" % [what, stages()])
	for peer: int in [1, 2]:
		if closed & peer:
			open_desk(peer)


## One plain trade, cut after each of its messages in turn, whoever closed the game.
func cut_at_every_step() -> void:
	var went_through: int = 0
	var last: int = 0
	for closed: int in 4:
		for after: int in 20:
			start()
			var left: Array[int] = [after]
			var some: Callable = func() -> void:
				while left[0] > 0 and not (lines[1].is_empty() and lines[2].is_empty()):
					left[0] -= 1
					deliver(1 if not lines[1].is_empty() else 2)
			desks[1].ask(2, DealDesk.TRADE)
			some.call()
			desks[2].answer(true)
			some.call()
			desks[1].offer("Ada")
			desks[2].offer("Bea")
			some.call()
			desks[1].confirm()
			desks[2].confirm()
			some.call()
			var what: String = "cut after %d messages, closed %d" % [after, closed]
			cut(what, closed)
			all_is_well(what)
			if on_disk()[0].has("Bea"):
				went_through += 1
			if left[0] > 0:
				last = after
				break
	check(last > 7 and went_through > 4, "the cuts reach the end of the trade (%d steps, %d went through)" % [last, went_through])


## Everything arrived and nobody presses anything: both must show the same, and nobody may wait for a message that never
## comes.
func both_see_the_same(what: String) -> void:
	var a: DealDesk = desks[1]
	var b: DealDesk = desks[2]
	check(a.stage != DealDesk.Stage.WAITING and b.stage != DealDesk.Stage.WAITING, "%s: nobody waits for ever (%s)" % [what, stages()])
	check(a.busy() == b.busy() and a.deal_id == b.deal_id, "%s: both are in the same deal or in none (%s)" % [what, stages()])
	if a.stage == DealDesk.Stage.PICKING:
		check(a.my_offer == b.their_offer and b.my_offer == a.their_offer, "%s: both see the same two titans" % what)
		check(a.i_confirmed == b.they_confirmed and b.i_confirmed == a.they_confirmed, "%s: both see who confirmed (A %s %s, B %s %s)" % [what, a.i_confirmed, a.they_confirmed, b.i_confirmed, b.they_confirmed])


## One thing the player could press on the screen now.
func press_something(peer: int) -> void:
	var desk: DealDesk = desks[peer]
	match desk.stage:
		DealDesk.Stage.NONE:
			desk.ask(3 - peer, DealDesk.TRADE)
		DealDesk.Stage.ASKED:
			desk.answer(rng.randi() % 8 > 0)
		DealDesk.Stage.PICKING:
			if desk.can_confirm() and rng.randi() % 3 > 0:
				desk.confirm()
			elif not desk.i_confirmed and rng.randi() % 10 > 0:
				desk.offer(desk.party.fighters[rng.randi() % desk.party.fighters.size()].uid)
			elif rng.randi() % 6 == 0:
				desk.cancel()
		_:
			if rng.randi() % 12 == 0:
				desk.cancel()


# --- the orders that went wrong ---

## B taps the titan it already picked while A's Confirm is on its way.
func the_same_titan_again_while_a_confirm_is_on_its_way() -> void:
	start_picked()
	desks[1].confirm()
	desks[2].offer("Bea")
	deliver_all()
	both_see_the_same("the same titan again")
	desks[2].confirm()
	deliver_all()
	check(both_out() and on_disk()[0].has("Bea"), "the same titan again: the trade goes through (%s, %s)" % [stages(), on_disk()])
	all_is_well("the same titan again")


func another_titan_and_back_while_a_confirm_is_on_its_way() -> void:
	start_picked()
	desks[1].confirm()
	desks[2].offer("Bob")
	desks[2].offer("Bea")
	deliver_all()
	both_see_the_same("another titan and back")
	desks[2].confirm()
	deliver_all()
	desks[1].confirm()
	deliver_all()
	check(both_out() and on_disk()[0].has("Bea"), "another titan and back: the trade goes through (%s, %s)" % [stages(), on_disk()])
	all_is_well("another titan and back")


## An older copy of the game can still say "prepared" to an asker whose own Confirm no longer counts.
func a_partner_who_wrote_too_early_gets_its_titan_back() -> void:
	start_picked()
	desks[1].confirm()
	desks[2].confirm()
	deliver(1)
	check(desks[2].stage == DealDesk.Stage.WAITING, "B has written")
	lines[2].push_front(JSON.stringify({"k": "offer", "id": desks[1].deal_id, "f": desks[2].my_offer}))
	deliver_all()
	check(both_out(), "written too early: nobody is left waiting (%s)" % stages())
	check(on_disk() == [["Abe", "Ada", "Ali"], ["Bea", "Bix", "Bob"]], "written too early: nothing changed (%s)" % [on_disk()])
	all_is_well("written too early")


func the_asker_can_stop_while_it_waits() -> void:
	start_picked()
	desks[1].confirm()
	desks[2].confirm()
	deliver(2)
	check(desks[1].stage == DealDesk.Stage.WAITING and desks[1].can_step_away(), "A waits, and may stop")
	desks[1].cancel()
	deliver_all()
	check(both_out() and on_disk() == [["Abe", "Ada", "Ali"], ["Bea", "Bix", "Bob"]], "A stopped while it waited: nothing changed (%s, %s)" % [stages(), on_disk()])
	all_is_well("A stopped while it waited")


func two_who_ask_each_other_get_their_deal() -> void:
	for kind: String in [DealDesk.TRADE, DealDesk.FIGHT]:
		for first: int in [1, 2]:
			start()
			desks[1].ask(2, kind)
			desks[2].ask(1, kind)
			deliver(first)
			deliver_all()
			check(desks[1].stage == (DealDesk.Stage.PICKING if kind == DealDesk.TRADE else DealDesk.Stage.FIGHT_PICK) and desks[2].stage == desks[1].stage, "two ask each other for a %s: it begins (%s)" % [kind, stages()])
			both_see_the_same("two ask each other")
			check(told[1].is_empty() and told[2].is_empty(), "and nobody is busy (%s, %s)" % [told[1], told[2]])
	# One wants a trade, the other a fight: one of the two questions is asked.
	start()
	desks[1].ask(2, DealDesk.TRADE)
	desks[2].ask(1, DealDesk.FIGHT)
	deliver_all()
	check(desks[1].stage == DealDesk.Stage.ASKING and desks[2].stage == DealDesk.Stage.ASKED and desks[2].what == DealDesk.TRADE, "a trade and a fight: B is asked for the trade (%s)" % stages())


func an_asker_who_stopped_leaves_nobody_picking_alone() -> void:
	start()
	desks[1].ask(2, DealDesk.TRADE)
	desks[2].ask(1, DealDesk.TRADE)
	desks[1].cancel()
	deliver_all()
	check(both_out(), "A asked and stopped while B asked: no question is left (%s)" % stages())


## A broken copy of the game: any value anywhere. (A script error fails the test's run.)
func values_of_the_wrong_kind() -> void:
	seed(7)
	var odd: Array = [null, true, 5, -1.5, 1e300, "x", "trade", "fight", [], [1], [[[]]], {}, {"a": 1}, {"id": 5, "nickname": [], "level": "1", "xp": {}}]
	start()
	for n: int in 6000:
		var m: Dictionary = {"k": DealDesk.KINDS[randi() % DealDesk.KINDS.size()]}
		for key: String in ["id", "what", "seal", "seal_back", "ids", "done", "proof", "yes", "busy", "f", "n", "mine", "yours", "winner", "events", "hurt", "a", "b", "fa", "fb", "i", "vs"]:
			if randi() % 2 == 0:
				m[key] = odd[randi() % odd.size()]
		if randi() % 2 == 0:
			m["id"] = "f-0000000%d" % (randi() % 3)
			if m["k"] == "ask":
				m["what"] = "fight"
		desks[2].receive(1, m)
		if desks[2].stage == DealDesk.Stage.ASKED and randi() % 3 == 0:
			desks[2].answer(true)
		if randi() % 200 == 0:
			desks[2].cancel()
	check(on_disk() == [["Abe", "Ada", "Ali"], ["Bea", "Bix", "Bob"]], "odd values change no save (%s)" % [on_disk()])
