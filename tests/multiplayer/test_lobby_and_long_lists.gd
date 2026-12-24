extends GameTest
## The lobby with a player who has many titans, against friends on 127.0.0.1: everyone sees the story team (also after a
## trade changed it), and it fits with four players who gave every titan a long name; the controller's highlight stays when
## somebody joins or leaves; and every titan can be picked for a trade, by controller and by finger. Made-up saves only.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const KINDS: Array[String] = ["cinderpup", "bubbo", "zaplet", "vinelet", "sparkit"]
const MANY: int = 20

var s: MultiplayerScreen
var port: int
var dir: String
var friend: LobbySession
var friend_desk: DealDesk
var friend_save := GameSave.new()


func run() -> void:
	port = MpTestKit.free_port()
	dir = "user://tests/%s/long-lists" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	GameSave.of(root).use_file(write_file("me", MANY))
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	await GameRouter.of(root).go("multiplayer")
	await settle()
	s = current_scene as MultiplayerScreen
	s.session.bind_address = "127.0.0.1"
	s.session.port = port
	await tap(s.host_button)
	friend = await join("Quibble", [])
	await the_lobby_shows_the_story_team()
	await the_highlight_stays_when_somebody_comes_or_goes()
	await a_controller_reaches_every_titan()
	await a_finger_scrolls_the_titans()
	await a_trade_changes_the_team_everyone_sees()
	await long_names_fit()
	friend.queue_free()
	s.session.leave()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	friend_save.free()
	for who: String in ["me", "friend"]:
		for suffix: String in ["", ".bak"]:
			DirAccess.remove_absolute("%s/%s.json%s" % [dir, who, suffix])


## A save with `count` fighters, "Pal0" and on, and no cards.
func write_file(who: String, count: int) -> String:
	var fighters: Array = []
	for i: int in count:
		fighters.append({"uid": "%s%d" % [who, i], "id": KINDS[i % KINDS.size()], "nickname": "Pal%d" % i, "level": 5})
	DirAccess.make_dir_recursive_absolute(dir)
	var path: String = "%s/%s.json" % [dir, who]
	var out: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	out.store_string(JSON.stringify({"version": 1, "titans": [], "badges": ["first"], "fighters": fighters}))
	out.close()
	return path


func join(who: String, team: Array) -> LobbySession:
	var f := LobbySession.new()
	f.bind_address = "127.0.0.1"
	f.port = port
	root.add_child(f)
	f.join(JoinCode.encode("127.0.0.1"), who, team)
	check(await until(func() -> bool: return f.is_in_lobby()), "%s joins" % who)
	return f


func until(condition: Callable) -> bool:
	return await MpTestKit.until(self, condition, 5.0)


func team_shown(row: int) -> String:
	return (s.player_list.get_child(row).find_child("Team", true, false) as Label).text


func the_lobby_shows_the_story_team() -> void:
	check(team_shown(0).begins_with("Pal0 (Cinderpup), Pal1 (Bubbo)"), "a player with titans and no cards sees their story team (got %s)" % team_shown(0))
	check(await until(func() -> bool: return friend.players.has(1)), "the friend has the list")
	var sent: Array = friend.players[1]["team"]
	check(sent.size() == BattleRules.TEAM_SIZE and sent[5]["nickname"] == "Pal5", "and so does the friend (got %s)" % [sent])


func the_highlight_stays_when_somebody_comes_or_goes() -> void:
	await press_button(JOY_BUTTON_DPAD_DOWN)
	(s.player_list.get_child(1).find_child("FightButton", true, false) as Button).grab_focus()
	var third: LobbySession = await join("Third", [])
	check(await until(func() -> bool: return s.player_list.get_child_count() == 3), "a third player shows")
	await wait_frames(2)
	check(focus_name() == "FightButton" and s.player_list.get_child(1).is_ancestor_of(root.gui_get_focus_owner()), "the highlight stays on Quibble's Fight (got %s)" % focus_name())
	# On the one who leaves: it goes to Say hi.
	(s.player_list.get_child(2).find_child("TradeButton", true, false) as Button).grab_focus()
	third.leave()
	check(await until(func() -> bool: return s.player_list.get_child_count() == 2), "the third player is gone")
	await wait_frames(2)
	check(root.gui_get_focus_owner() == s.say_hi_button, "the highlight goes to Say hi when its player left (got %s)" % focus_name())
	third.queue_free()


func focus_name() -> String:
	return str(root.gui_get_focus_owner().name) if root.gui_get_focus_owner() != null else "nothing"


func open_trade() -> void:
	if friend_desk == null:
		friend_save.use_file(write_file("friend", 3))
		friend_desk = DealDesk.make(Party.open(friend_save, GameTitans.of(root)), GameTitans.of(root))
		friend_desk.attach(friend)
	friend_desk.ask(1, DealDesk.TRADE)
	await until(func() -> bool: return s.desk.stage == DealDesk.Stage.ASKED)
	s.desk.answer(true)
	check(await until(func() -> bool: return s.trade_view.visible and friend_desk.stage == DealDesk.Stage.PICKING), "the trade opens")
	await wait_frames(3)


func a_controller_reaches_every_titan() -> void:
	await open_trade()
	var scroll: ScrollContainer = s.give_list.get_parent() as ScrollContainer
	var last: Control = s.give_list.get_child(MANY - 1) as Control
	(s.give_list.get_child(1) as Control).grab_focus()
	for i: int in 8:
		if root.gui_get_focus_owner() == last:
			break
		await press_button(JOY_BUTTON_DPAD_DOWN)
		await wait_frames(1)
		var on: Control = root.gui_get_focus_owner()
		check(s.give_list.is_ancestor_of(on) and scroll.get_global_rect().grow(1.0).encloses(on.get_global_rect()), "step %d: the highlight is on a titan that can be seen (%s at %s)" % [i, on.name, on.get_global_rect()])
	check(root.gui_get_focus_owner() == last, "down reaches the last titan (got %s)" % focus_name())
	await press_button(JOY_BUTTON_A)
	check(s.desk.my_uid == "me%d" % (MANY - 1), "A offers it (got %s)" % s.desk.my_uid)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(not s.give_list.is_ancestor_of(root.gui_get_focus_owner()), "one more goes on to the buttons below (got %s)" % focus_name())


func a_finger_scrolls_the_titans() -> void:
	var scroll: ScrollContainer = s.give_list.get_parent() as ScrollContainer
	scroll.scroll_vertical = 0
	await wait_frames(2)
	var picked: String = s.desk.my_uid
	await drag_up(s.give_list.get_child(4) as Control, 200.0)
	check(scroll.scroll_vertical > 100, "a finger that starts on a titan scrolls the list (got %d)" % scroll.scroll_vertical)
	check(s.desk.my_uid == picked, "and picks nothing on the way (got %s)" % s.desk.my_uid)
	await MpTestKit.at_rest(self, scroll)  # (The list glides on a little.)
	for one: Control in s.give_list.get_children():
		if scroll.get_global_rect().encloses(one.get_global_rect()):
			await tap(one)
			check(s.desk.my_uid == one.get_meta("uid"), "a tap still picks one (got %s)" % s.desk.my_uid)
			break


func drag_up(on: Control, far: float) -> void:
	var from: Vector2 = centre_of(on)
	var down := InputEventScreenTouch.new()
	down.position = from
	down.pressed = true
	await send(down)
	for k: int in 10:
		var move := InputEventScreenDrag.new()
		move.relative = Vector2(0.0, -far / 10.0)
		move.position = from + move.relative * float(k + 1)
		await send(move)
	var up := InputEventScreenTouch.new()
	up.position = from - Vector2(0.0, far)
	await send(up)
	await wait_frames(2)


func a_trade_changes_the_team_everyone_sees() -> void:
	s.desk.offer("me0")
	await until(func() -> bool: return not friend_desk.their_offer.is_empty() and friend_desk.their_offer["nickname"] == "Pal0")
	friend_desk.offer("friend2")
	await until(func() -> bool: return s.desk.can_confirm())
	s.desk.confirm()
	await until(func() -> bool: return friend_desk.they_confirmed)
	friend_desk.confirm()
	check(await until(func() -> bool: return s.lobby_view.visible and s.desk.stage == DealDesk.Stage.NONE), "the trade is done")
	check(not team_shown(0).contains("Pal0 ("), "my row no longer has the titan I gave (got %s)" % team_shown(0))
	check(await until(func() -> bool: return friend.players[1]["team"][0]["nickname"] == "Pal1"), "and the friend sees that too (got %s)" % [friend.players[1]["team"]])
	friend.change_team(friend_desk.party.team().map(func(f: Fighter) -> Dictionary: return {"id": f.id, "nickname": f.nickname}))
	check(await until(func() -> bool: return team_shown(1).contains("Pal0 (Cinderpup)")), "a friend's new team shows on their row (got %s)" % team_shown(1))


func long_names_fit() -> void:
	var team: Array = []
	for i: int in BattleRules.TEAM_SIZE:
		team.append({"id": "grovecolossus", "nickname": "WWWWWWWWWWWW"})
	friend.change_team(team)
	s.session.change_team(team)
	var more: Array[LobbySession] = [await join("Third player", team), await join("Fourth player", team)]
	check(await until(func() -> bool: return s.player_list.get_child_count() == 4), "four players")
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		var seen := Rect2(Vector2.ZERO, root.get_visible_rect().size)
		for node: Node in s.lobby_view.find_children("*", "Control", true, false):
			var c: Control = node as Control
			if c.is_visible_in_tree() and c.size != Vector2.ZERO:
				check(seen.encloses(c.get_global_rect()) and c.global_position.y >= 160.0, "%s fits at %s (%s)" % [c.name, size, c.get_global_rect()])
	root.size = BASE_SIZE
	for one: LobbySession in more:
		one.leave()
		one.queue_free()
