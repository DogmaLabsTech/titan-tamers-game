extends SceneTree
## Stills of the card binder on a made-up save (never the player's). Run on a hidden screen, from the
## repo root, once per size:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy \
##     --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 --fixed-fps 30 --script tests/pack/capture_binder.gd -- --out <folder>
## (and --resolution 1366x1024 with a 1366x1024 screen). Writes <folder>/<size>-<moment>.png:
## pause-page1, pause-page2, big, big-other-version (from Story Mode's pause menu) and shop (over
## Benny's shop).

var out: String
var tag: String
var file: String


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


## A save with most of page 1, doubles in several versions, two new cards and one on page 2.
func _save_text() -> String:
	var packs: PackedStringArray = []
	for t: GameTitans.Titan in GameTitans.of(root).all():
		if t.in_packs:
			packs.append(t.id)
	var looks: PackedStringArray = ["normal", "gold", "normal", "", "shiny", "normal", "sparkle", "", "rainbow", "normal", "", "fullart"]
	var cards: PackedStringArray = []
	for i: int in looks.size():
		if not looks[i].is_empty():
			cards.append('{"id": "%s", "nickname": "", "card_version": "%s"}' % [packs[i], looks[i]])
	cards.append('{"id": "%s", "nickname": ""}' % packs[0])
	cards.append('{"id": "%s", "nickname": ""}' % packs[0])
	cards.append('{"id": "%s", "nickname": "", "card_version": "sparkle"}' % packs[4])
	return '{"version": 1, "titans": [%s], "cards_new": ["%s", "%s"], "coins": 60, "badges": ["first"], "fighters": [{"uid": "u0", "id": "cinderpup", "nickname": "", "level": 5, "xp": 0, "hurt": 0}]}' % [", ".join(cards), packs[2], packs[6]]


func _run() -> void:
	out = _arg("--out", "")
	if out.is_empty():
		push_error("capture_binder: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	tag = "%dx%d" % [root.size.x, root.size.y]
	file = "user://tests/%s/capture-binder.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(_save_text())
	f.close()
	GameSave.of(root).use_file(file)
	GameAudio.of(root).use_settings_file(file.get_base_dir().path_join("capture-binder-settings.json"))
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _wait(30)
	var menu: PauseMenu = (current_scene as StoryScreen).get_node("PauseMenu") as PauseMenu
	_controller()
	menu.open()
	await _wait(4)
	menu._open_page("Binder")
	await _wait(10)
	await _shot("pause-page1")
	var binder: CardBinder = menu.stack[-1] as CardBinder
	binder.turn(1)
	await _wait(6)
	await _shot("pause-turning")
	await _wait(30)
	await _shot("pause-page2")
	binder.turn(-1)
	binder.open_big(binder.slot_at(4).name)
	await _wait(8)
	await _shot("big")
	binder.show_version("sparkle")
	await _wait(4)
	await _shot("big-other-version")
	menu.close()
	await router.go("pack")
	await _wait(30)
	(current_scene as PackScreen).open_binder()
	await _wait(10)
	await _shot("shop")
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


## Makes the screens show the controller's highlight.
func _controller() -> void:
	var press := InputEventJoypadButton.new()
	press.button_index = JOY_BUTTON_LEFT_SHOULDER
	press.pressed = true
	Input.parse_input_event(press)
	press = press.duplicate() as InputEventJoypadButton
	press.pressed = false
	Input.parse_input_event(press)


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _shot(moment: String) -> void:
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	image.save_png(out.path_join("%s-%s.png" % [tag, moment]))
