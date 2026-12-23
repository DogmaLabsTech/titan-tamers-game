extends SceneTree
## Screenshots of the Multiplayer screen (not a test). Run on a hidden screen:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --resolution 1920x1080 \
##     --fixed-fps 30 --script tests/multiplayer/capture_multiplayer.gd -- --out <file.png> --view <view>
## Views: start (a number typed in), host (the host's lobby with 3 players), join (a joiner's lobby
## with 3 players). Made-up players, on 127.0.0.1 only.

const VIEWS: PackedStringArray = ["start", "host", "join"]
const TEAM: Array = [{"id": "sparkit", "nickname": "Zappo"}, {"id": "bubbo"}, {"id": "vinelet"}]


func _initialize() -> void:
	_run.call_deferred()


func _arg(key: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(key)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else ""


func _run() -> void:
	var out: String = _arg("--out")
	var view: String = _arg("--view")
	if out.is_empty() or not view in VIEWS:
		push_error("capture_multiplayer: give -- --out <file.png> --view %s" % "|".join(VIEWS))
		quit(1)
		return
	MpTestKit.use_made_up_team(self)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("multiplayer")
	var s: MultiplayerScreen = current_scene as MultiplayerScreen
	var port: int = MpTestKit.free_port()
	s.session.bind_address = "127.0.0.1"
	s.session.port = port
	var others: Array[LobbySession] = []
	match view:
		"start":
			s.name_field.text = "Zorblax"
			s.code_field.text = "100275"
		"host":
			s.name_field.text = "Zorblax"
			s.host_button.pressed.emit()
			others.append(_friend(port, "Quibble", true))
			others.append(_friend(port, "Snorf", true))
		"join":
			others.append(_friend(port, "Zorblax", false))
			s.name_field.text = "Quibble"
			s.code_field.text = JoinCode.encode("127.0.0.1")
			s.join_button.pressed.emit()
			await MpTestKit.until(self, func() -> bool: return s.session.is_in_lobby(), 5.0)
			others.append(_friend(port, "Snorf", true))
	if view != "start":
		await MpTestKit.until(self, func() -> bool: return s.player_list.get_child_count() == 3, 5.0)
		others[0].say("hi")
		await create_timer(0.6).timeout
		s.session.say("hi")
	for i: int in 30:
		await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	var err: Error = image.save_png(out)
	for other: LobbySession in others:
		other.leave()
	s.session.leave()
	if err != OK:
		push_error("capture_multiplayer: could not save %s (%s)" % [out, error_string(err)])
		quit(1)
		return
	print("saved %s (%dx%d)" % [out, image.get_width(), image.get_height()])
	quit(0)


func _friend(port: int, friend_name: String, joins: bool) -> LobbySession:
	var f := LobbySession.new()
	f.bind_address = "127.0.0.1"
	f.port = port
	root.add_child(f)
	if joins:
		f.join(JoinCode.encode("127.0.0.1"), friend_name, TEAM)
	else:
		f.host(friend_name, TEAM)
	return f
