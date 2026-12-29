extends GameTest
## Fused and dark titans beside a friend whose game is from before them, over real lobby connections (127.0.0.1, one process).
## Such a game drops what it cannot read without a word, so the titan is never sent: its player is told whose game is older and
## picks another one. An older game here is a LobbySession that does not say which titans it knows (tells_titans).

const SAVES: Array[String] = [
	'{"version": 1, "titans": [], "fighters": [{"uid": "a1", "id": "sizzlet", "nickname": "Fizz", "level": 9, "xp": 0, "hurt": 0}, {"uid": "a2", "id": "bubbo", "nickname": "", "level": 4, "xp": 0, "hurt": 0, "dark": true}]}',
	'{"version": 1, "titans": [], "fighters": [{"uid": "b1", "id": "vinelet", "nickname": "Leafy", "level": 8, "xp": 0, "hurt": 0}, {"uid": "b2", "id": "zaplet", "nickname": "", "level": 3, "xp": 0, "hurt": 0}]}',
	'{"version": 1, "titans": [], "fighters": [{"uid": "c1", "id": "hailjaw", "nickname": "", "level": 6, "xp": 0, "hurt": 0}, {"uid": "c2", "id": "sizzlet", "nickname": "", "level": 5, "xp": 0, "hurt": 0}]}',
]
const NAMES: Array[String] = ["Zorblax", "Quibble", "Snorf"]

var port: int
var dir: String
var saves: Array[GameSave] = []
var sessions: Array[LobbySession] = []
var desks: Array[DealDesk] = []


func run() -> void:
	port = MpTestKit.free_port()
	dir = "user://tests/%s/older" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(dir)
	await lobby([false, true, false])
	for id: String in ["chugbug", "sizzlet", "bubbo"]:
		check(sessions[0].knows_titan(sessions[1].my_id, id) == (id == "bubbo"), "an older game knows data/titans.json's titans, not the ones that came later (%s)" % id)
		check(sessions[0].knows_titan(sessions[2].my_id, id), "one that is as new knows %s" % id)
	await older_friend()
	await older_friend_and_only_fused()
	await a_change_after_their_confirm()
	await close()
	await lobby([true, false, false])
	await older_host()
	await close()
	await lobby([false, false, false])
	await both_know()
	await close()
	clean_lists()
	for i: int in SAVES.size():
		for suffix: String in ["", ".bak", ".tmp"]:
			if FileAccess.file_exists(path_of(i) + suffix):
				DirAccess.remove_absolute(path_of(i) + suffix)


func path_of(i: int) -> String:
	return "%s/save-%d.json" % [dir, i]


## A host and two joiners; `older` says whose game is from before the fused titans.
func lobby(older: Array[bool]) -> void:
	for i: int in 3:
		var out: FileAccess = FileAccess.open(path_of(i), FileAccess.WRITE)
		out.store_string(SAVES[i])
		out.close()
		var save := GameSave.new()
		save.use_file(path_of(i))
		saves.append(save)
		var s := LobbySession.new()
		s.bind_address = "127.0.0.1"
		s.port = port
		s.tells_titans = not older[i]
		root.add_child(s)
		var desk: DealDesk = DealDesk.make(Party.open(save, GameTitans.of(root)), GameTitans.of(root))
		if i == 0:
			check(s.host(NAMES[i], []) == "", "the host hosts")
		else:
			s.join(JoinCode.encode("127.0.0.1"), NAMES[i], [])
			check(await MpTestKit.until(self, func() -> bool: return s.is_in_lobby()), "%s joins" % NAMES[i])
		desk.attach(s)
		sessions.append(s)
		desks.append(desk)
	check(await MpTestKit.until(self, func() -> bool: return sessions.all(func(s: LobbySession) -> bool: return s.players.size() == 3)), "all three see three players")


func close() -> void:
	for desk: DealDesk in desks:
		desk.detach()
	for s: LobbySession in sessions:
		s.leave()
		s.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	for save: GameSave in saves:
		save.free()
	saves.clear()
	sessions.clear()
	desks.clear()


func meet(a: int, b: int, kind: String) -> void:
	desks[a].ask(sessions[b].my_id, kind)
	await MpTestKit.until(self, func() -> bool: return desks[b].stage == DealDesk.Stage.ASKED)
	desks[b].answer(true)
	var picking: DealDesk.Stage = DealDesk.Stage.FIGHT_PICK if kind == DealDesk.FIGHT else DealDesk.Stage.PICKING
	check(await MpTestKit.until(self, func() -> bool: return desks[a].stage == picking and desks[b].stage == picking), "%s and %s may pick" % [NAMES[a], NAMES[b]])


func stop(a: int, b: int) -> void:
	desks[a].cancel()
	await MpTestKit.until(self, func() -> bool: return not desks[a].busy() and not desks[b].busy())
	desks[a].close()
	desks[b].close()
	await create_timer(1.0).timeout  # Under the lobby's message limit.


func fight_starts(a: int, b: int) -> bool:
	return await MpTestKit.until(self, func() -> bool: return desks[a].stage == DealDesk.Stage.FIGHTING and desks[b].stage == DealDesk.Stage.FIGHTING)


func older_friend() -> void:
	await meet(0, 1, DealDesk.FIGHT)
	check(not desks[0].pick_lead("a1"), "a fused titan is not sent to an older game")
	check(desks[0].stage == DealDesk.Stage.FIGHT_PICK and desks[0].lead_uid == "", "its tamer goes on picking, nobody waits")
	check(desks[0].hint == "Quibble's game is too old for Sizzlet. Pick another titan!", "and reads why (got %s)" % desks[0].hint)
	check(desks[0].pick_lead("a2") and desks[0].hint == "", "a dark titan goes as a plain one, which every game knows")
	desks[1].pick_lead("b1")
	check(await fight_starts(0, 1), "and the fight starts")
	await stop(0, 1)
	await meet(0, 1, DealDesk.TRADE)
	check(not desks[0].offer("a1") and desks[0].hint.contains("too old for Sizzlet"), "an older game is offered no fused titan")
	check(not desks[0].offer("a2") and desks[0].hint.contains("too old for ") and desks[0].hint.ends_with(DealDesk.NO_OTHER), "and no dark one (got %s)" % desks[0].hint)
	check(desks[0].my_offer.is_empty() and desks[0].stage == DealDesk.Stage.PICKING, "nothing was offered")
	check(desks[1].offer("b1") and await MpTestKit.until(self, func() -> bool: return desks[0].their_offer.get("id") == "vinelet"), "the older game's own offer arrives")
	await stop(0, 1)


func older_friend_and_only_fused() -> void:
	await meet(2, 1, DealDesk.FIGHT)
	check(not desks[2].pick_lead("c1"), "between two joiners the same")
	check(desks[2].hint == "Quibble's game is too old for Hailjaw. Update that game first!", "with no other titan the way out is Stop (got %s)" % desks[2].hint)
	await stop(2, 1)
	check(desks[2].stage == DealDesk.Stage.NONE and desks[1].stage == DealDesk.Stage.NONE and desks[2].hint == "", "and Stop ends it on both")


## The friend has pressed Confirm, and the titan tapped to go instead is refused: the words about it stay only until something else counts.
func a_change_after_their_confirm() -> void:
	desks[0].party.fighters.append(Fighter.make(GameTitans.of(root), "vinelet", 3))
	var plain: String = desks[0].party.fighters.back().uid
	await meet(0, 1, DealDesk.TRADE)
	desks[0].offer(plain)
	desks[1].offer("b1")
	await MpTestKit.until(self, func() -> bool: return desks[1].can_confirm() and desks[0].can_confirm())
	check(not desks[0].offer("a1") and desks[0].hint.contains("too old for Sizzlet"), "a fused one instead is refused")
	check(desks[0].offer(plain) and desks[0].hint == "", "tapping the one that is offered takes the words away (%s)" % desks[0].hint)
	desks[0].offer("a1")
	desks[1].confirm()
	check(await MpTestKit.until(self, func() -> bool: return desks[0].they_confirmed) and desks[0].hint == "", "so does their Confirm (%s)" % desks[0].hint)
	check(not desks[0].offer("a1") and desks[0].hint != "" and desks[0].they_confirmed, "refused after their Confirm, the words are there again")
	await stop(0, 1)
	desks[0].party.fighters.pop_back()


## The host's game runs every fight, so an older host cannot take a fused titan even between two newer games.
func older_host() -> void:
	await meet(2, 1, DealDesk.FIGHT)
	check(not desks[2].pick_lead("c1") and desks[2].hint.begins_with("Zorblax's game is too old"), "the host's game is the older one (got %s)" % desks[2].hint)
	await stop(2, 1)
	await meet(2, 1, DealDesk.TRADE)
	check(not desks[2].offer("c1") and desks[2].hint.begins_with("Zorblax's game is too old"), "in a trade too: it does not pass on what the other game knows (got %s)" % desks[2].hint)
	await stop(2, 1)


func both_know() -> void:
	for pair: Array in [[0, 2], [2, 1]]:
		var a: int = pair[0]
		var b: int = pair[1]
		await meet(a, b, DealDesk.FIGHT)
		check(desks[a].pick_lead(desks[a].party.fighters[0].uid) and desks[b].pick_lead(desks[b].party.fighters[0].uid), "games that know them take fused titans")
		check(await fight_starts(a, b), "and the fight starts on both")
		check(desks[b].fighters[1 - desks[b].my_side].species.id == desks[a].party.fighters[0].id, "each sees the other's titan")
		await stop(a, b)
	await meet(0, 2, DealDesk.TRADE)
	check(desks[0].offer("a2") and await MpTestKit.until(self, func() -> bool: return desks[2].their_offer.get("id") == "bubbo*"), "a dark titan can be offered to a game that knows them")
	check(desks[2].offer("c2") and await MpTestKit.until(self, func() -> bool: return desks[0].their_offer.get("id") == "sizzlet"), "and a fused one")
	await stop(0, 2)


func clean_lists() -> void:
	check(LobbySession.clean_known(null) == null and LobbySession.clean_known("sizzlet") == null and LobbySession.clean_known({"a": 1}) == null, "a game that says nothing usable counts as an older one")
	check(LobbySession.clean_known(["sizzlet", "nope", 5, null, "sizzlet", "x".repeat(9999)]) == ["sizzlet"], "only titans of this game are kept, each once")
	check(LobbySession.known_titans().size() == GameTitans.of(root).count() + GameTitans.of(root).fusions().size(), "this game says all it knows")
