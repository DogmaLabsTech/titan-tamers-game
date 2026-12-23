extends SceneTree
## Screenshots of the trade and fight views (not a test). Run on a hidden screen:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --rendering-driver opengl3 --audio-driver Dummy --resolution 1920x1080 --fixed-fps 30 \
##     --script tests/multiplayer/capture_deal.gd -- --out <file.png> --view <view>
## Views: lobby (the host's lobby with Trade and Fight on the friend's row), asked (a friend asks),
## trade (both picked, the friend confirmed), pick (picking a lead), fight (a round in), over (the
## result). Made-up players and saves, on 127.0.0.1 only.

const VIEWS: PackedStringArray = ["lobby", "asked", "trade", "pick", "fight", "over"]
const MY_SAVE: String = '{"version": 1, "titans": [], "fighters": [{"uid": "m1", "id": "cinderpup", "nickname": "Toasty", "level": 9, "xp": 0, "hurt": 0}, {"uid": "m2", "id": "bubbo", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "m3", "id": "zaplet", "nickname": "Zippy", "level": 6, "xp": 0, "hurt": 0}, {"uid": "m4", "id": "mossling", "nickname": "", "level": 5, "xp": 0, "hurt": 0}]}'
const FRIEND_SAVE: String = '{"version": 1, "titans": [], "fighters": [{"uid": "f1", "id": "vinelet", "nickname": "Leafy", "level": 8, "xp": 0, "hurt": 0}, {"uid": "f2", "id": "sparkit", "nickname": "Zappo", "level": 5, "xp": 0, "hurt": 0}]}'
const TEAM: Array = [{"id": "vinelet", "nickname": "Leafy"}, {"id": "sparkit", "nickname": "Zappo"}]


func _initialize() -> void:
	_run.call_deferred()


func _arg(key: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(key)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else ""


func _write(path: String, text: String) -> void:
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(path + suffix):
			DirAccess.remove_absolute(path + suffix)
	var out: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	out.store_string(text)
	out.close()


func _until(condition: Callable) -> void:
	await MpTestKit.until(self, condition, 5.0)


func _run() -> void:
	var out: String = _arg("--out")
	var view: String = _arg("--view")
	if out.is_empty() or not view in VIEWS:
		push_error("capture_deal: give -- --out <file.png> --view %s" % "|".join(VIEWS))
		quit(1)
		return
	var dir: String = "user://captures/deal"
	_write(dir + "/me.json", MY_SAVE)
	_write(dir + "/friend.json", FRIEND_SAVE)
	GameSave.of(root).use_file(dir + "/me.json")
	MpTestKit.use_made_up_team(self)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("multiplayer")
	var s: MultiplayerScreen = current_scene as MultiplayerScreen
	var port: int = MpTestKit.free_port()
	s.session.bind_address = "127.0.0.1"
	s.session.port = port
	s.name_field.text = "Zorblax"
	s.host_button.pressed.emit()
	var friend := LobbySession.new()
	friend.bind_address = "127.0.0.1"
	friend.port = port
	root.add_child(friend)
	friend.join(JoinCode.encode("127.0.0.1"), "Quibble", TEAM)
	await _until(func() -> bool: return friend.is_in_lobby() and s.player_list.get_child_count() == 2)
	var friend_save := GameSave.new()
	friend_save.use_file(dir + "/friend.json")
	var other: DealDesk = DealDesk.make(Party.open(friend_save, GameTitans.of(root)), GameTitans.of(root))
	other.attach(friend)
	match view:
		"asked":
			other.ask(1, DealDesk.TRADE)
			await _until(func() -> bool: return s.ask_view.visible)
		"trade":
			other.ask(1, DealDesk.TRADE)
			await _until(func() -> bool: return s.ask_view.visible)
			s.desk.answer(true)
			await _until(func() -> bool: return other.stage == DealDesk.Stage.PICKING)
			s.desk.offer("m3")
			other.offer("f2")
			await _until(func() -> bool: return not other.their_offer.is_empty() and not s.desk.their_offer.is_empty())
			other.confirm()
			await _until(func() -> bool: return s.desk.they_confirmed)
		"pick", "fight", "over":
			other.ask(1, DealDesk.FIGHT)
			await _until(func() -> bool: return s.ask_view.visible)
			s.desk.answer(true)
			await _until(func() -> bool: return s.lead_scroll.visible and other.stage == DealDesk.Stage.FIGHT_PICK)
			if view != "pick":
				s.desk.pick_lead("m1")
				other.pick_lead("f1")
				await _until(func() -> bool: return s.move_list.visible and other.stage == DealDesk.Stage.FIGHTING)
				s.desk.pick_move(0)
				other.pick_move(1)
				await _until(func() -> bool: return not s.desk.move_sent)
			if view == "over":
				other.cancel()
				await _until(func() -> bool: return s.fight_done_button.visible)
			elif view == "pick":
				s.desk.pick_lead("m1")
	for i: int in 30:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	friend.leave()
	s.session.leave()
	friend_save.free()
	if err != OK:
		push_error("capture_deal: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)
