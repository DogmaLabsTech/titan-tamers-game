extends GameTest
## The trade and fight views of the Multiplayer screen, played against a friend (a LobbySession and
## DealDesk of their own, with their own made-up save) on 127.0.0.1: a trade by touch, a friendly
## fight by mouse, saying yes and giving up by keyboard, and a trade and a "no" by controller. Back
## steps out of a deal (not out of the screen). The views stay on screen at 1366x1024 and 1920x1080.
## The screen's own save is a made-up file too (GameSave.use_file), never the player's.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
const MY_SAVE: String = '{"version": 1, "titans": [], "badges": ["first"], "fighters": [{"uid": "m1", "id": "cinderpup", "nickname": "Toasty", "level": 9, "xp": 0, "hurt": 0}, {"uid": "m2", "id": "bubbo", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "m3", "id": "zaplet", "nickname": "Zippy", "level": 6, "xp": 0, "hurt": 0}]}'
const FRIEND_SAVE: String = '{"version": 1, "titans": [], "fighters": [{"uid": "f1", "id": "vinelet", "nickname": "Leafy", "level": 8, "xp": 0, "hurt": 0}, {"uid": "f2", "id": "sparkit", "nickname": "Zappo", "level": 5, "xp": 0, "hurt": 0}]}'

var router: GameRouter
var port: int
var dir: String
var s: MultiplayerScreen
var friend: LobbySession
var friend_desk: DealDesk
var friend_save: GameSave

const LONG_HINT: String = "Brontosaurus Ben's game is too old for Nightdust Grovecolossus. Pick another titan!"


func run() -> void:
	MpTestKit.use_made_up_team(self)
	router = GameRouter.of(root)
	port = MpTestKit.free_port()
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	dir = "user://tests/%s/deal-screen" % checkout
	write_file("me", MY_SAVE)
	write_file("friend", FRIEND_SAVE)
	GameSave.of(root).use_file(path_of("me"))
	await router.go(GameRouter.MENU)
	await settle()
	await open_and_meet()
	await trade_by_touch()
	await fight_by_mouse()
	await keyboard_yes_and_give_up()
	await controller_trade_and_no()
	await views_fit()
	friend.leave()
	friend.queue_free()
	s.session.leave()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	friend_save.free()
	clear()


func path_of(who: String) -> String:
	return "%s/%s.json" % [dir, who]


func write_file(who: String, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(dir)
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(path_of(who) + suffix):
			DirAccess.remove_absolute(path_of(who) + suffix)
	var out: FileAccess = FileAccess.open(path_of(who), FileAccess.WRITE)
	out.store_string(text)
	out.close()


func clear() -> void:
	for who: String in ["me", "friend"]:
		for suffix: String in ["", ".bak", ".tmp"]:
			if FileAccess.file_exists(path_of(who) + suffix):
				DirAccess.remove_absolute(path_of(who) + suffix)


func open_and_meet() -> void:
	await router.go("multiplayer")
	await settle()
	s = current_scene as MultiplayerScreen
	s.session.bind_address = "127.0.0.1"
	s.session.port = port
	await tap(s.host_button)
	friend = LobbySession.new()
	friend.name = "Friend"
	friend.bind_address = "127.0.0.1"
	friend.port = port
	root.add_child(friend)
	friend.join(JoinCode.encode("127.0.0.1"), "Quibble", [])
	check(await MpTestKit.until(self, func() -> bool: return friend.is_in_lobby() and s.player_list.get_child_count() == 2), "the friend joins")
	friend_save = GameSave.new()
	friend_save.use_file(path_of("friend"))
	friend_desk = DealDesk.make(Party.open(friend_save, GameTitans.of(root)), GameTitans.of(root))
	friend_desk.attach(friend)


func friend_row() -> Control:
	return s.player_list.get_child(1) as Control


func button_in(row: Control, button_name: String) -> Button:
	return row.find_child(button_name, true, false) as Button


func fighter_button(list: Control, uid: String) -> Button:
	return list.find_child("Fighter_" + uid, true, false) as Button


func until(condition: Callable, seconds: float = 3.0) -> bool:
	return await MpTestKit.until(self, condition, seconds)


func on_disk(who: String) -> Array:
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path_of(who)))
	return data["fighters"].map(func(f: Dictionary) -> String: return f["id"])


func trade_by_touch() -> void:
	await tap(button_in(friend_row(), "TradeButton"))
	check(s.ask_view.visible and s.ask_text.text == MultiplayerScreen.WAIT_TEXT % "Quibble" and not s.yes_button.visible, "asking shows: waiting for Quibble")
	check(await until(func() -> bool: return friend_desk.stage == DealDesk.Stage.ASKED), "the friend is asked")
	friend_desk.answer(true)
	check(await until(func() -> bool: return s.trade_view.visible), "a yes opens the trade view")
	check(s.give_list.get_child_count() == 3 and s.confirm_button.disabled, "all three fighters to pick from; Confirm waits")
	await tap(fighter_button(s.give_list, "m2"))
	check(await until(func() -> bool: return not friend_desk.their_offer.is_empty()), "the friend sees what they get")
	friend_desk.offer("f2")
	check(await until(func() -> bool: return s.get_text.text.contains("Zappo")), "the screen shows what it gets (got %s)" % s.get_text.text)
	check(not s.confirm_button.disabled, "Confirm can be pressed once both picked")
	friend_desk.confirm()
	await tap(s.confirm_button)
	check(await until(func() -> bool: return s.lobby_view.visible and s.deal_note.visible), "the trade ends back in the lobby")
	check(s.deal_note.text == DealDesk.DONE % "Zappo", "the lobby says what came (got %s)" % s.deal_note.text)
	var mine: Array = on_disk("me")
	check(mine.has("sparkit") and not mine.has("bubbo") and mine.size() == 3, "the screen's save has the swap (got %s)" % [mine])
	check(await until(func() -> bool: return on_disk("friend").has("bubbo")), "the friend's save too")


func fight_by_mouse() -> void:
	# The test is far faster than a player: a pause keeps the friend under the lobby's limit of
	# LobbySession.MAX_MESSAGES_PER_SECOND (more would drop them as a flood).
	await create_timer(1.0).timeout
	var before: Array = [FileAccess.get_file_as_string(path_of("me")), FileAccess.get_file_as_string(path_of("friend"))]
	await click(button_in(friend_row(), "FightButton"))
	await until(func() -> bool: return friend_desk.stage == DealDesk.Stage.ASKED)
	friend_desk.answer(true)
	check(await until(func() -> bool: return s.fight_view.visible and s.lead_scroll.visible), "a yes opens the fight view, picking a lead")
	await click(fighter_button(s.lead_list, "m1"))
	friend_desk.pick_lead("f1")
	check(await until(func() -> bool: return s.move_list.visible and s.move_list.get_child_count() > 0), "the fight starts with my moves")
	check((s.fight_cards.find_child("MineName", true, false) as Label).text.begins_with("Toasty"), "my card shows my lead")
	var rounds: int = 0
	while friend_desk.stage == DealDesk.Stage.FIGHTING and rounds < 60:
		rounds += 1
		await click(s.move_list.get_child(0) as Control)
		friend_desk.pick_move(0)
		await until(func() -> bool: return not friend_desk.move_sent and (not s.desk.move_sent or s.desk.stage == DealDesk.Stage.OVER))
		await create_timer(0.06).timeout  # A player's pace, under the lobby's message limit.
	check(await until(func() -> bool: return s.fight_done_button.visible), "the fight ends with Back to the lobby")
	check(s.fight_status.text == DealDesk.YOU_WIN or s.fight_status.text == DealDesk.THEY_WIN % "Quibble", "the result is shown (got %s)" % s.fight_status.text)
	await click(s.fight_done_button)
	check(s.lobby_view.visible, "Back to the lobby works")
	check([FileAccess.get_file_as_string(path_of("me")), FileAccess.get_file_as_string(path_of("friend"))] == before, "the fight changed no save")
	friend_desk.close()


func keyboard_yes_and_give_up() -> void:
	# The test is far faster than a player: a pause keeps the friend under the lobby's limit of
	# LobbySession.MAX_MESSAGES_PER_SECOND (more would drop them as a flood).
	await create_timer(1.0).timeout
	await press_key(KEY_DOWN)  # A keyboard player now: highlights show.
	friend_desk.ask(1, DealDesk.FIGHT)
	check(await until(func() -> bool: return s.ask_view.visible and s.yes_button.visible), "being asked shows Yes and No")
	await wait_frames(3)
	check(root.gui_get_focus_owner() == s.yes_button, "the keyboard highlight is on Yes (got %s)" % root.gui_get_focus_owner())
	await press_key(KEY_ENTER)
	check(await until(func() -> bool: return s.fight_view.visible and s.lead_scroll.visible), "Enter on Yes opens the fight")
	await wait_frames(3)
	var focused: Control = root.gui_get_focus_owner()
	check(focused != null and s.lead_list.is_ancestor_of(focused), "the first lead has the highlight (got %s)" % focused)
	await press_key(KEY_ENTER)
	await until(func() -> bool: return friend_desk.stage == DealDesk.Stage.FIGHT_PICK)
	friend_desk.pick_lead("f1")
	check(await until(func() -> bool: return s.move_list.visible), "Enter picks the lead")
	await press_key(KEY_ESCAPE)
	check(await until(func() -> bool: return s.fight_done_button.visible), "Escape gives up (and stays on the screen)")
	check(s.fight_status.text == DealDesk.THEY_WIN % "Quibble" and router.current == "multiplayer", "giving up lets the friend win (got %s)" % s.fight_status.text)
	await press_key(KEY_ESCAPE)
	check(s.lobby_view.visible and router.current == "multiplayer", "Escape after the fight goes back to the lobby")
	friend_desk.close()


func controller_trade_and_no() -> void:
	# The test is far faster than a player: a pause keeps the friend under the lobby's limit of
	# LobbySession.MAX_MESSAGES_PER_SECOND (more would drop them as a flood).
	await create_timer(1.0).timeout
	await press_button(JOY_BUTTON_DPAD_DOWN)
	friend_desk.ask(1, DealDesk.TRADE)
	check(await until(func() -> bool: return s.ask_view.visible), "asked to trade")
	await wait_frames(3)
	await press_button(JOY_BUTTON_A)
	check(await until(func() -> bool: return s.trade_view.visible), "A says yes")
	await wait_frames(3)
	await press_button(JOY_BUTTON_A)
	check(not s.desk.my_offer.is_empty(), "A on the first fighter offers it")
	await until(func() -> bool: return friend_desk.stage == DealDesk.Stage.PICKING)
	friend_desk.offer("f1")
	friend_desk.confirm()
	check(await until(func() -> bool: return not s.confirm_button.disabled), "Confirm can be pressed")
	for i: int in 6:
		if root.gui_get_focus_owner() == s.confirm_button:
			break
		await press_button(JOY_BUTTON_DPAD_DOWN)
	check(root.gui_get_focus_owner() == s.confirm_button, "down reaches Confirm (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	check(await until(func() -> bool: return s.lobby_view.visible and s.deal_note.text == DealDesk.DONE % "Leafy"), "the controller trade finishes (got %s)" % s.deal_note.text)
	# Saying no with B.
	friend_desk.ask(1, DealDesk.FIGHT)
	check(await until(func() -> bool: return s.ask_view.visible), "asked again")
	await press_button(JOY_BUTTON_B)
	check(await until(func() -> bool: return s.lobby_view.visible and router.current == "multiplayer"), "B says no, back in the lobby")
	check(await until(func() -> bool: return friend_desk.stage == DealDesk.Stage.NONE), "the friend hears the no")


func views_fit() -> void:
	# The test is far faster than a player: a pause keeps the friend under the lobby's limit of
	# LobbySession.MAX_MESSAGES_PER_SECOND (more would drop them as a flood).
	await create_timer(1.0).timeout
	await until(func() -> bool: return friend_desk.stage == DealDesk.Stage.NONE)
	friend_desk.ask(1, DealDesk.TRADE)
	await until(func() -> bool: return s.ask_view.visible)
	await check_views_fit(s.ask_view, "ask view")
	s.desk.answer(true)
	await until(func() -> bool: return s.trade_view.visible and friend_desk.stage == DealDesk.Stage.PICKING)
	friend_desk.offer(friend_desk.party.fighters[0].uid)
	await until(func() -> bool: return not s.desk.their_offer.is_empty())
	s.desk.offer(s.desk.party.fighters[0].uid)
	await wait_frames(3)
	await check_views_fit(s.trade_view, "trade view")
	# The longest thing it says: a friend's game too old for a titan, with long names.
	s.desk.hint = LONG_HINT
	s._show_deal()
	check(s.trade_status.text == LONG_HINT, "the trade view says whose game is too old")
	s.desk.they_confirmed = true
	s._show_deal()
	check(s.trade_status.text == LONG_HINT, "also when the friend has pressed Confirm already")
	s.desk.they_confirmed = false
	await check_views_fit(s.trade_view, "trade view, a game too old")
	s.desk.cancel()
	await until(func() -> bool: return s.lobby_view.visible and friend_desk.stage == DealDesk.Stage.NONE)
	friend_desk.ask(1, DealDesk.FIGHT)
	await until(func() -> bool: return s.ask_view.visible)
	s.desk.answer(true)
	await until(func() -> bool: return s.fight_view.visible)
	await check_views_fit(s.fight_view, "fight view, picking")
	s.desk.hint = LONG_HINT
	s._show_deal()
	check(s.fight_status.text == LONG_HINT, "the fight view says whose game is too old")
	await check_views_fit(s.fight_view, "fight view, a game too old")
	# The tallest the view gets while fighting: the lead with the most moves (the last such one: not
	# the earlier fights' lead, so the move buttons must change), and a full log.
	var most: Fighter = s.desk.party.team()[0]
	for f: Fighter in s.desk.party.team():
		if FriendlyFight.moves_of(GameTitans.of(root), f).size() >= FriendlyFight.moves_of(GameTitans.of(root), most).size():
			most = f
	s.desk.pick_lead(most.uid)
	await until(func() -> bool: return friend_desk.stage == DealDesk.Stage.FIGHT_PICK)
	friend_desk.pick_lead(friend_desk.party.fighters[0].uid)
	await until(func() -> bool: return s.move_list.visible)
	check(s.desk.stage == DealDesk.Stage.FIGHTING and s.move_list.get_child_count() >= 3, "fighting, with %d moves (stage %d)" % [s.move_list.get_child_count(), s.desk.stage])
	var shown: Array = s.move_list.get_children().map(func(b: Node) -> String: return (b as Button).text)
	var moves: Array = s.desk.my_moves().map(func(m: GameTitans.Move) -> String: return m.name)
	check(most.uid != "m1" and shown == moves, "a later fight shows its own lead's moves (got %s, want %s)" % [shown, moves])
	while s.desk.fight_lines.size() < 6:
		s.desk.fight_lines.append("A long line about who did what to whom, as long as they get.")
	s._show_deal()
	await check_views_fit(s.fight_view, "fight view, fighting")
	s.desk.cancel()
	await until(func() -> bool: return s.fight_done_button.visible)
	await check_views_fit(s.fight_view, "fight view, over")
	s.desk.close()
	friend_desk.close()


func check_views_fit(view: Control, what: String) -> void:
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		var visible_rect := Rect2(Vector2.ZERO, root.get_visible_rect().size)
		for node: Node in view.find_children("*", "Control", true, false):
			var c: Control = node as Control
			if not c.is_visible_in_tree() or c.size == Vector2.ZERO or c.get_parent() is GridContainer and c.get_parent().get_parent() is ScrollContainer:
				continue
			var r: Rect2 = c.get_global_rect()
			check(visible_rect.encloses(r), "%s at %s: %s is on screen (%s)" % [what, size, c.name, r])
			check(r.position.y >= 160.0, "%s at %s: %s is below the title (%s)" % [what, size, c.name, r])
	root.size = BASE_SIZE
