extends GameTest
## The Multiplayer screen, by touch, mouse and controller: Host shows the game's number and the
## lobby; a friend joining shows up with their team; Say hi goes both ways; Leave returns to the
## start view and stops listening; joining with the number pad; a wrong number, an unknown number,
## another version and a host that leaves each show a plain message on the start view; Back (button
## or B) leaves the lobby for the menu. Everything stays on screen at 1366x1024 and 1920x1080.
## Only 127.0.0.1 is used.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var router: GameRouter
var port: int


func run() -> void:
	MpTestKit.use_made_up_team(self)
	router = GameRouter.of(root)
	port = MpTestKit.free_port()
	await router.go(GameRouter.MENU)
	await settle()
	await host_by_touch()
	await join_with_number_pad()
	await problems_show_a_message()
	await controller_only()
	await back_leaves_the_lobby()
	await highlight_comes_back()
	await layout_fits()


func screen() -> MultiplayerScreen:
	return current_scene as MultiplayerScreen


func open() -> MultiplayerScreen:
	await router.go("multiplayer")
	await settle()
	var s: MultiplayerScreen = screen()
	check(s != null, "the Multiplayer screen opens")
	s.session.bind_address = "127.0.0.1"
	s.session.port = port
	s.session.join_timeout = 1.5
	return s


func friend(friend_name: String) -> LobbySession:
	var f := LobbySession.new()
	f.name = friend_name
	f.bind_address = "127.0.0.1"
	f.port = port
	f.join_timeout = 1.5
	root.add_child(f)
	return f


func code() -> String:
	return JoinCode.encode("127.0.0.1")


func names_on(s: MultiplayerScreen) -> Array:
	var names: Array = []
	for row: Node in s.player_list.get_children():
		names.append((row.find_child("PlayerName", true, false) as Label).text)
	return names


func host_by_touch() -> void:
	var s: MultiplayerScreen = await open()
	check(s.start_view.visible and not s.lobby_view.visible, "the screen opens on the start view")
	check(not s.session.is_listening() and MpTestKit.port_is_free(port), "nothing listens before Host")
	s.name_field.text = "Zorblax"
	await tap(s.host_button)
	check(s.lobby_view.visible and not s.start_view.visible, "Host opens the lobby")
	check(s.code_label.text == "Game number: " + JoinCode.pretty(code()), "the lobby shows the game's number (got %s)" % s.code_label.text)
	check(not MpTestKit.port_is_free(port), "the game listens while hosting")
	var buddy: LobbySession = friend("Buddy")
	buddy.join(code(), "Quibble", [{"id": "bubbo", "nickname": "Blub"}])
	check(await MpTestKit.until(self, func() -> bool: return names_on(s).size() == 2), "a friend shows up in the lobby")
	check(names_on(s) == ["Zorblax (host) (you)", "Quibble"], "the lobby lists the host, then the friend (got %s)" % [names_on(s)])
	var team: Label = s.player_list.get_child(1).find_child("Team", true, false) as Label
	check(team.text == "Blub (Bubbo)", "the friend's team shows (got %s)" % team.text)
	var heard: Array = []
	buddy.said.connect(func(player_name: String, what: String) -> void: heard.append(player_name + ":" + what))
	await click(s.say_hi_button)
	check(await MpTestKit.until(self, func() -> bool: return heard == ["Zorblax:hi"]), "Say hi reaches the friend (got %s)" % [heard])
	check(s.said_log.text == "Zorblax says hi!", "the host sees its own hi (got %s)" % s.said_log.text)
	buddy.say("hi")
	check(await MpTestKit.until(self, func() -> bool: return s.said_log.text.ends_with("Quibble says hi!")), "the friend's hi shows (got %s)" % s.said_log.text)
	check(root.gui_get_focus_owner() == null, "taps and clicks leave no ring")
	var ended: Array = []
	buddy.ended.connect(func(reason: String) -> void: ended.append(reason))
	await tap(s.leave_button)
	check(s.start_view.visible and not s.message.visible, "Leave returns to the start view, with no message")
	check(not s.session.is_listening(), "the host stops hosting on Leave")
	check(await MpTestKit.until(self, func() -> bool: return ended == [LobbySession.HOST_LEFT]), "the friend is told the host left (got %s)" % [ended])
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	check(MpTestKit.port_is_free(port), "nothing listens after Leave")
	buddy.queue_free()


func type_code(s: MultiplayerScreen, digits: String) -> void:
	while not s.code_field.text.is_empty():
		await tap(s.keypad.find_child("KeyDelete", false, false) as Control)
	for d: String in digits:
		await tap(s.keypad.find_child("Key" + d, false, false) as Control)


func join_with_number_pad() -> void:
	var s: MultiplayerScreen = screen()
	var hosting: LobbySession = friend("Hosting")
	hosting.host("Snorf", [{"id": "sparkit", "nickname": ""}])
	s.name_field.text = "Quibble"
	await type_code(s, code() + "5")
	check(s.code_field.text == code(), "the number pad stops at 9 digits (got %s)" % s.code_field.text)
	s.code_field.text = "9-00 0x"
	s.code_field.text_changed.emit(s.code_field.text)
	check(s.code_field.text == "9000", "typing keeps only digits (got %s)" % s.code_field.text)
	await type_code(s, code())
	await click(s.join_button)
	check(s.message.text == MultiplayerScreen.LOOKING and s.host_button.disabled, "joining says it is looking, and waits")
	check(await MpTestKit.until(self, func() -> bool: return s.lobby_view.visible and names_on(s).size() == 2), "the number pad joins the game")
	check(s.code_label.text == "You joined Snorf's game", "the joiner sees whose game it is (got %s)" % s.code_label.text)
	check(names_on(s) == ["Snorf (host)", "Quibble (you)"], "the joiner sees both players (got %s)" % [names_on(s)])
	hosting.leave()
	check(await MpTestKit.until(self, func() -> bool: return s.start_view.visible), "when the host leaves, the joiner is back on the start view")
	check(s.message.visible and s.message.text == LobbySession.HOST_LEFT, "and is told the host left (got %s)" % s.message.text)
	check(not s.host_button.disabled, "and can host or join again")
	hosting.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


func problems_show_a_message() -> void:
	var s: MultiplayerScreen = screen()
	await type_code(s, "12")
	await tap(s.join_button)
	check(s.start_view.visible and s.message.text == LobbySession.BAD_CODE, "a wrong number says so (got %s)" % s.message.text)
	await type_code(s, JoinCode.encode("127.0.0.2"))
	await tap(s.join_button)
	check(await MpTestKit.until(self, func() -> bool: return s.message.text == LobbySession.NOT_FOUND, 4.0), "a number with no game behind it says so (got %s)" % s.message.text)
	check(s.start_view.visible and not s.host_button.disabled, "and the start view works again")
	var hosting: LobbySession = friend("Hosting")
	hosting.host("Snorf", [])
	s.session.version = LobbySession.VERSION - 1
	await type_code(s, code())
	await tap(s.join_button)
	check(await MpTestKit.until(self, func() -> bool: return s.message.text == LobbySession.OLDER), "an older game is told to update (got %s)" % s.message.text)
	check(s.start_view.visible and hosting.players.size() == 1, "and stays out of the lobby")
	s.session.version = LobbySession.VERSION
	hosting.leave()
	hosting.queue_free()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


func controller_only() -> void:
	var s: MultiplayerScreen = screen()
	await router.back()
	await settle()
	s = await open()
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(2)
	check(root.gui_get_focus_owner() == s.host_button, "a controller press highlights Host first (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	check(s.lobby_view.visible, "A on Host opens the lobby")
	await wait_frames(2)
	check(root.gui_get_focus_owner() == s.say_hi_button, "the lobby highlights Say hi (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	check(s.said_log.text.ends_with("says hi!"), "A on Say hi says hi (got %s)" % s.said_log.text)
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == s.leave_button, "right moves to Leave (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_A)
	check(s.start_view.visible and not s.session.is_listening(), "A on Leave returns to the start view")
	await wait_frames(2)
	check(root.gui_get_focus_owner() == s.host_button, "back on the start view, Host has the highlight (got %s)" % root.gui_get_focus_owner())
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	var on_pad: Control = root.gui_get_focus_owner()
	check(on_pad != null and s.find_child("JoinCard", true, false).is_ancestor_of(on_pad), "right moves to the join side (got %s)" % on_pad)
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


func back_leaves_the_lobby() -> void:
	var s: MultiplayerScreen = screen()
	await tap(s.host_button)
	check(s.session.is_listening(), "hosting before Back")
	var desk: WeakRef = weakref(s.desk)
	check(desk.get_ref() != null, "the lobby has its trade desk")
	await tap(s.find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control)
	await settle()
	check(desk.get_ref() == null, "Back leaves no trade desk (and the player's titans) in memory")
	check(router.current == GameRouter.MENU, "Back in the lobby goes to the menu (got %s)" % router.current)
	s = await open()
	await tap(s.host_button)
	check(s.lobby_view.visible, "hosting again at once from a new screen works")
	await router.back()
	await settle()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	check(MpTestKit.port_is_free(port), "leaving the screen stops listening")
	s = await open()
	await tap(s.host_button)
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == GameRouter.MENU, "B in the lobby goes to the menu (got %s)" % router.current)
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	check(MpTestKit.port_is_free(port), "and stops listening")


## The start view (with a two-line message) and a full lobby fit on screen at both sizes.
func layout_fits() -> void:
	var s: MultiplayerScreen = await open()
	var friends: Array[LobbySession] = []
	for size: Vector2i in SIZES:
		root.size = size
		s._show_message(LobbySession.NOT_FOUND)
		await wait_frames(3)
		check_on_screen(s.start_view, "start view at %s" % size)
	s._show_message("")
	await tap(s.host_button)
	for i: int in 3:
		var f: LobbySession = friend("Friend%d" % i)
		f.join(code(), "Friend%d" % i, [{"id": "sparkit"}, {"id": "bubbo"}, {"id": "zaplet"}, {"id": "vinelet"}, {"id": "driplet"}, {"id": "cinderpup"}])
		friends.append(f)
	check(await MpTestKit.until(self, func() -> bool: return names_on(s).size() == 4), "four players for the layout check")
	for f: LobbySession in friends:
		f.say("hi")
	await wait_frames(10)
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		check_on_screen(s.lobby_view, "lobby at %s" % size)
	root.size = BASE_SIZE
	for f: LobbySession in friends:
		f.leave()
		f.queue_free()
	s.session.leave()
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout


## Every visible control under `view` lies inside the window and below the Back button and title.
func check_on_screen(view: Control, what: String) -> void:
	var visible_rect := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	for node: Node in view.find_children("*", "Control", true, false):
		var c: Control = node as Control
		if not c.is_visible_in_tree() or c.size == Vector2.ZERO:
			continue
		var r: Rect2 = c.get_global_rect()
		check(visible_rect.encloses(r), "%s: %s is on screen (%s)" % [what, c.name, r])
		check(r.position.y >= 160.0, "%s: %s is below the title (%s)" % [what, c.name, r])


## A player who taps Host and then picks up the controller gets the highlight on Say hi; while
## joining (the pad is disabled), a controller player keeps a highlight on Back.
func highlight_comes_back() -> void:
	var s: MultiplayerScreen = await open()
	await tap(s.host_button)
	check(root.gui_get_focus_owner() == null, "after a tap, no highlight in the lobby")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await wait_frames(2)
	check(root.gui_get_focus_owner() == s.say_hi_button, "picking up the controller in the lobby highlights Say hi (got %s)" % root.gui_get_focus_owner())
	await tap(s.leave_button)
	await create_timer(LobbySession.BYE_GRACE + 0.2).timeout
	s.code_field.text = JoinCode.encode("127.0.0.2")
	s.join_button.grab_focus()
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(s.host_button.disabled, "joining disables the pad")
	check(root.gui_get_focus_owner() == s.find_child(ScreenKit.BACK_BUTTON_NAME, true, false), "while joining, Back has the highlight (got %s)" % root.gui_get_focus_owner())
	await MpTestKit.until(self, func() -> bool: return not s.host_button.disabled, 4.0)
