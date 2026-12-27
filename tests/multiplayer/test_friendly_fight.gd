extends GameTest
## Friendly fights and trades over real lobby connections (LobbySession on 127.0.0.1, in one process):
## a host and two joiners, each with its own made-up save. A fight between the host and a joiner, and
## one between two joiners (the host passes messages on and runs the turns), plays to a winner that
## both sides agree on, and no save file changes (compared byte for byte). A player who leaves, or
## gives up, loses. A trade between two joiners goes through the host. What a joiner may not send
## (the referee's messages, deal messages to itself, junk) is dropped.

const SAVES: Array[String] = [
	'{"version": 1, "titans": [], "badges": ["first"], "fighters": [{"uid": "h1", "id": "cinderpup", "nickname": "Toasty", "level": 9, "xp": 0, "hurt": 0, "dark": true}, {"uid": "h2", "id": "bubbo", "nickname": "", "level": 4, "xp": 0, "hurt": 0}]}',
	'{"version": 1, "titans": [], "fighters": [{"uid": "j1", "id": "vinelet", "nickname": "Leafy", "level": 8, "xp": 0, "hurt": 5}, {"uid": "j2", "id": "zaplet", "nickname": "", "level": 3, "xp": 0, "hurt": 0}]}',
	'{"version": 1, "titans": [], "fighters": [{"uid": "k1", "id": "sparkit", "nickname": "Zappo", "level": 6, "xp": 0, "hurt": 0}, {"uid": "k2", "id": "pebblump", "nickname": "", "level": 5, "xp": 0, "hurt": 0}]}',
]
const NAMES: Array[String] = ["Zorblax", "Quibble", "Snorf"]

var port: int
var dir: String
var saves: Array[GameSave] = []
var sessions: Array[LobbySession] = []
var desks: Array[DealDesk] = []
var told: Array = [[], [], []]


func run() -> void:
	port = MpTestKit.free_port()
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	dir = "user://tests/%s/friendly" % checkout
	await setup()
	await fight_to_a_winner(0, 1)
	await fight_to_a_winner(1, 2)
	await giving_up_loses(1, 0)
	await backing_out_while_picking(0, 1)
	await leaving_loses()
	await trade_between_joiners()
	await joiners_cannot_pretend()
	engine_rules()
	for desk: DealDesk in desks:
		desk.detach()  # As the screen does: the host's referee lets go of its desk.
	for s: LobbySession in sessions:
		s.leave()
		s.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	clear()
	for save: GameSave in saves:
		save.free()


## A GameSave of the test's own (freed at the end; never the autoload's file).
func new_save() -> GameSave:
	var save := GameSave.new()
	saves.append(save)
	return save


func path_of(i: int) -> String:
	return "%s/save-%d.json" % [dir, i]


func clear() -> void:
	for i: int in SAVES.size():
		for suffix: String in ["", ".bak", ".tmp"]:
			if FileAccess.file_exists(path_of(i) + suffix):
				DirAccess.remove_absolute(path_of(i) + suffix)


func session(i: int) -> LobbySession:
	var s := LobbySession.new()
	s.name = "Session%d" % i
	s.bind_address = "127.0.0.1"
	s.port = port
	s.join_timeout = 2.0
	root.add_child(s)
	return s


## Joins device `i` to the lobby with its own save and desk, wired as the Multiplayer screen does.
func device(i: int) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	clear_one(i)
	var out: FileAccess = FileAccess.open(path_of(i), FileAccess.WRITE)
	out.store_string(SAVES[i])
	out.close()
	var save: GameSave = new_save()
	save.use_file(path_of(i))
	var s: LobbySession = session(i)
	var desk: DealDesk = DealDesk.make(Party.open(save, GameTitans.of(root)), GameTitans.of(root))
	desk.told.connect(func(text: String) -> void: (told[i] as Array).append(text))
	if i == 0:
		s.host(NAMES[i], [])
	else:
		s.join(JoinCode.encode("127.0.0.1"), NAMES[i], [])
		check(await MpTestKit.until(self, func() -> bool: return s.is_in_lobby(), 3.0), "%s joins" % NAMES[i])
	desk.attach(s)
	sessions.append(s)
	desks.append(desk)


func clear_one(i: int) -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(path_of(i) + suffix):
			DirAccess.remove_absolute(path_of(i) + suffix)


func setup() -> void:
	for i: int in 3:
		await device(i)
	check(await MpTestKit.until(self, func() -> bool: return sessions.all(func(s: LobbySession) -> bool: return s.players.size() == 3)), "all three see three players")


func files() -> Array:
	return range(3).map(func(i: int) -> String: return FileAccess.get_file_as_string(path_of(i)))


func fight_to_a_winner(a: int, b: int) -> void:
	var before: Array = files()
	var hurt_before: int = desks[a].party.fighters[0].hurt
	var ida: int = sessions[a].my_id
	var idb: int = sessions[b].my_id
	check(desks[a].ask(idb, DealDesk.FIGHT) == "", "%s asks %s to fight" % [NAMES[a], NAMES[b]])
	check(await MpTestKit.until(self, func() -> bool: return desks[b].stage == DealDesk.Stage.ASKED), "%s is asked" % NAMES[b])
	desks[b].answer(true)
	check(await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.FIGHT_PICK), "%s may pick a lead" % NAMES[a])
	desks[a].pick_lead(desks[a].party.fighters[0].uid)
	desks[b].pick_lead(desks[b].party.fighters[0].uid)
	var both_fighting: Callable = func() -> bool: return desks[a].stage == DealDesk.Stage.FIGHTING and desks[b].stage == DealDesk.Stage.FIGHTING
	check(await MpTestKit.until(self, both_fighting), "the fight starts on both")
	check(desks[a].fighters[desks[a].my_side].title() == desks[a].party.fighters[0].title(), "each fights with the lead they picked")
	# (Tamer 0's lead is a dark titan. It goes over the line as a plain one, which every version of the game knows.)
	check(desks[a].fighters[desks[a].my_side].species.dark == (a == 0) and not desks[b].fighters[1 - desks[b].my_side].species.dark, "a dark lead is dark on its tamer's own screen")
	check(desks[a].fighters[desks[a].my_side].hurt == 0 and desks[b].fighters[desks[b].my_side].hurt == 0, "both start rested")
	var rounds: int = 0
	while rounds < 60 and desks[a].stage == DealDesk.Stage.FIGHTING:
		rounds += 1
		desks[a].pick_move(0)
		desks[b].pick_move(0)
		await MpTestKit.until(self, func() -> bool: return not desks[a].move_sent and not desks[b].move_sent, 2.0)
		await create_timer(0.06).timeout  # A player's pace, under the lobby's message limit.
		if desks[a].stage == DealDesk.Stage.FIGHTING:
			check(desks[a].fighters[0].hurt == desks[b].fighters[0].hurt and desks[a].fighters[1].hurt == desks[b].fighters[1].hurt, "both see the same health after round %d" % rounds)
	var over: Callable = func() -> bool: return desks[a].stage == DealDesk.Stage.OVER and desks[b].stage == DealDesk.Stage.OVER
	check(await MpTestKit.until(self, over), "the fight between %s and %s ends on both (after %d rounds)" % [NAMES[a], NAMES[b], rounds])
	var winners: Array = [desks[a].result, desks[b].result]
	check((winners[0] == DealDesk.YOU_WIN and winners[1] == DealDesk.THEY_WIN % NAMES[a]) or (winners[1] == DealDesk.YOU_WIN and winners[0] == DealDesk.THEY_WIN % NAMES[b]), "one winner, both agree (got %s)" % [winners])
	check(desks[a].fight_lines.size() > 1 and desks[a].fight_lines == desks[b].fight_lines, "both read the same lines")
	check(files() == before, "a friendly fight changes no save")
	check(desks[a].party.fighters[0].hurt == hurt_before, "the fighter in the party is not hurt by a friendly fight")
	desks[a].close()
	desks[b].close()
	check(sessions[0].my_id == 1 and (ida == 1 or idb != 1), "ids are as expected")


func start_fight(a: int, b: int) -> void:
	desks[a].ask(sessions[b].my_id, DealDesk.FIGHT)
	await MpTestKit.until(self, func() -> bool: return desks[b].stage == DealDesk.Stage.ASKED)
	desks[b].answer(true)
	await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.FIGHT_PICK)
	desks[a].pick_lead(desks[a].party.fighters[0].uid)
	desks[b].pick_lead(desks[b].party.fighters[0].uid)
	await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.FIGHTING and desks[b].stage == DealDesk.Stage.FIGHTING)


func giving_up_loses(a: int, b: int) -> void:
	await start_fight(a, b)
	desks[a].cancel()
	var over: Callable = func() -> bool: return desks[a].stage == DealDesk.Stage.OVER and desks[b].stage == DealDesk.Stage.OVER
	check(await MpTestKit.until(self, over), "giving up ends the fight on both")
	check(desks[b].result == DealDesk.YOU_WIN and desks[a].result == DealDesk.THEY_WIN % NAMES[b], "the one who gave up loses (got %s / %s)" % [desks[a].result, desks[b].result])
	desks[a].close()
	desks[b].close()


## One picked a lead, the other backs out while still picking: the referee forgets the fight, and
## the same two can fight again at once.
func backing_out_while_picking(a: int, b: int) -> void:
	desks[a].ask(sessions[b].my_id, DealDesk.FIGHT)
	await MpTestKit.until(self, func() -> bool: return desks[b].stage == DealDesk.Stage.ASKED)
	desks[b].answer(true)
	await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.FIGHT_PICK)
	desks[a].pick_lead(desks[a].party.fighters[0].uid)
	check(await MpTestKit.until(self, func() -> bool: return not desks[0].referee.fights.is_empty()), "the first lead is with the referee")
	desks[b].cancel()
	var both_out: Callable = func() -> bool: return desks[a].stage == DealDesk.Stage.NONE and desks[b].stage == DealDesk.Stage.NONE
	check(await MpTestKit.until(self, both_out), "backing out while picking ends it on both")
	check(await MpTestKit.until(self, func() -> bool: return desks[0].referee.fights.is_empty()), "the referee forgets a fight still picking leads")
	await create_timer(1.0).timeout  # Under the lobby's message limit.
	await start_fight(a, b)
	check(desks[a].stage == DealDesk.Stage.FIGHTING and desks[b].stage == DealDesk.Stage.FIGHTING, "the same two can fight again")
	desks[a].cancel()
	await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.OVER and desks[b].stage == DealDesk.Stage.OVER)
	desks[a].close()
	desks[b].close()
	await create_timer(1.0).timeout
	# Someone names a player in a fight they never asked for: it cannot keep that player out of
	# a real fight.
	var referee: FightReferee = desks[0].referee
	var lead: Dictionary = TradeBook.wire_fighter(desks[2].party.fighters[0])
	referee.receive(sessions[2].my_id, {"k": "lead", "id": "f-0000beef", "vs": sessions[b].my_id, "f": lead})
	check(referee.fights.has("f-0000beef"), "the unasked fight sits in the referee")
	await start_fight(a, b)
	check(desks[a].stage == DealDesk.Stage.FIGHTING and desks[b].stage == DealDesk.Stage.FIGHTING, "a real fight still starts")
	check(not referee.fights.has("f-0000beef"), "and the unasked one is gone")
	desks[a].cancel()
	await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.OVER and desks[b].stage == DealDesk.Stage.OVER)
	desks[a].close()
	desks[b].close()
	await create_timer(1.0).timeout


func leaving_loses() -> void:
	var before: Array = files()
	await start_fight(2, 1)
	sessions[2].leave()
	check(await MpTestKit.until(self, func() -> bool: return desks[1].stage == DealDesk.Stage.OVER, 4.0), "the one left behind is told at once")
	check(desks[1].result == DealDesk.FIGHT_LEFT % NAMES[2] or desks[1].result == DealDesk.YOU_WIN, "the one who stayed wins (got %s)" % desks[1].result)
	check(sessions[0].players.size() == 2 and desks[0].referee.fights.is_empty(), "the lobby goes on without the leaver, the fight is gone")
	check(files() == before, "leaving a fight changes no save")
	desks[1].close()
	# Snorf comes back for the next checks.
	sessions[2].queue_free()
	sessions.remove_at(2)
	desks[2].detach()
	desks.remove_at(2)
	await device(2)
	await MpTestKit.until(self, func() -> bool: return sessions.all(func(s: LobbySession) -> bool: return s.players.size() == 3))


func trade_between_joiners() -> void:
	var a: int = 1
	var b: int = 2
	check(desks[a].ask(sessions[b].my_id, DealDesk.TRADE) == "", "Quibble asks Snorf to trade")
	check(await MpTestKit.until(self, func() -> bool: return desks[b].stage == DealDesk.Stage.ASKED), "the host passes the question on")
	desks[b].answer(true)
	await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.PICKING)
	desks[a].offer("j2")
	desks[b].offer("k2")
	check(await MpTestKit.until(self, func() -> bool: return desks[a].can_confirm() and desks[b].can_confirm()), "both see the other's fighter")
	check(desks[a].their_offer["id"] == "pebblump" and desks[b].their_offer["id"] == "zaplet", "each sees what they get")
	desks[a].confirm()
	desks[b].confirm()
	check(await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.NONE and desks[b].stage == DealDesk.Stage.NONE), "the trade ends on both")
	for pair: Array in [[a, "pebblump", "zaplet"], [b, "zaplet", "pebblump"]]:
		var save: GameSave = new_save()
		save.use_file(path_of(pair[0]))
		var ids: Array = Party.open(save, GameTitans.of(root)).fighters.map(func(f: Fighter) -> String: return f.id)
		check(ids.has(pair[1]) and not ids.has(pair[2]) and ids.size() == 2, "%s's save reloads with the swap (got %s)" % [NAMES[pair[0]], ids])


## A joiner (raw, beside the real ones) tries what only the host may do.
func joiners_cannot_pretend() -> void:
	var host: LobbySession = sessions[0]
	var quibble: int = sessions[1].my_id
	var heard: Array = []
	sessions[1].got.connect(func(from: int, m: Dictionary) -> void: heard.append([from, m]))
	# Snorf sends Quibble a referee message, a message to itself, junk and an unknown kind.
	var snorf: LobbySession = sessions[2]
	for bad: Dictionary in [
		{"t": "to", "to": quibble, "m": {"k": "round", "id": "f-00000001", "winner": quibble, "events": []}},
		{"t": "to", "to": quibble, "m": {"k": "fstart", "id": "f-00000001"}},
		{"t": "to", "to": snorf.my_id, "m": {"k": "ask", "what": "trade", "id": "0123456789abcdef-00000000"}},
		{"t": "to", "to": quibble, "m": "junk"},
		{"t": "to", "to": quibble, "m": {"k": "explode"}},
		{"t": "to", "to": 999, "m": {"k": "ask"}},
		{"t": "to", "to": "1", "m": {"k": "ask"}},
		{"t": "to", "to": quibble, "m": {"k": "lead", "id": "f-00000001", "vs": quibble, "f": {}}},
	]:
		snorf._send(1, bad)
	snorf.send_to(snorf.my_id, {"k": "ask"})
	snorf.send_to(quibble, {"k": "not-a-kind"})
	await create_timer(0.5).timeout
	check(heard.is_empty(), "none of it reaches Quibble (got %s)" % [heard])
	check(host.players.size() == 3 and desks[1].stage == DealDesk.Stage.NONE, "nothing breaks")
	# A big deal message from a joiner is dropped with its sender (the lobby's size limit).
	snorf.send_to(quibble, {"k": "offer", "id": "0123456789abcdef-00000000", "f": "x".repeat(LobbySession.MAX_PACKET)})
	await create_timer(0.5).timeout
	check(heard.is_empty(), "an oversized message never arrives")


func engine_rules() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var strong: Dictionary = {"id": "cinderpup", "nickname": "", "level": 30, "xp": 0}
	var weak: Dictionary = {"id": "vinelet", "nickname": "", "level": 1, "xp": 0}
	var fight: FriendlyFight = FriendlyFight.make(titans, strong, weak, 7)
	var attack_a: int = attack_index(titans, fight.fighters[0])
	var attack_b: int = attack_index(titans, fight.fighters[1])
	var events: Array[Dictionary] = fight.play_round(attack_a, attack_b)
	check(events[0]["who"] == 0, "the stronger attacker goes first")
	check(fight.is_over() and fight.winner == 0 and events[-1]["kind"] == "down", "a much stronger titan wins at once, and the worn-out one does not hit back")
	check(fight.play_round(attack_a, attack_b).is_empty(), "nothing happens after the end")
	check(FriendlyFight.make(titans, {"id": "nope", "nickname": "", "level": 1, "xp": 0}, weak) == null, "an unknown titan makes no fight")


func attack_index(titans: GameTitans, f: Fighter) -> int:
	var moves: Array[GameTitans.Move] = FriendlyFight.moves_of(titans, f)
	for i: int in moves.size():
		if moves[i].kind != "guard" and moves[i].kind != "heal":
			return i
	return 0
