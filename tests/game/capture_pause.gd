extends SceneTree
## Stills of Story Mode's pause menu, on a made-up save (never the player's). Run on a hidden screen,
## from the repo root, once per size:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy \
##     --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 --fixed-fps 30 --script tests/game/capture_pause.gd -- --out <folder>
## (and --resolution 1366x1024 with a 1366x1024 screen). Writes <folder>/<size>-<page>.png: main, bag (an item, the
## last one, none left, a badge won and one not), give-to, pouring, given and give-berry, a finger's bag, team, team-moving, rename,
## give-item, map, settings, controls. --bag: only the first page and the bag's. --film: how it moves instead, small
## pictures 1/15 s apart: <size>-film-<open|look|turn|give|close>-<number>.png.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": ["first"], "bag": {"potion": 2, "big-potion": 1, "wake-up-berry": 1, "lucky-charm": 1}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "u1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 10, "hurt": 999}, {"uid": "u2", "id": "bubbo", "nickname": "Plim", "level": 5, "xp": 0, "hurt": 0}, {"uid": "u3", "id": "zaplet", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u4", "id": "thornbeast", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u5", "id": "boulderback", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u6", "id": "splashfin", "nickname": "Wobb", "level": 3, "xp": 0, "hurt": 0}]}'

var out: String
var tag: String
var file: String


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	if out.is_empty():
		push_error("capture_pause: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	tag = "%dx%d" % [root.size.x, root.size.y]
	file = "user://tests/%s/capture-pause.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(SAVE)
	f.close()
	GameSave.of(root).use_file(file)
	GameAudio.of(root).use_settings_file(file.get_base_dir().path_join("capture-pause-settings.json"))
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _wait(240)  # The team's portraits are taken meanwhile, one after another.
	var menu: PauseMenu = (current_scene as StoryScreen).get_node("PauseMenu") as PauseMenu
	_controller()
	if OS.get_cmdline_user_args().has("--film"):
		await _wait(4)
		await _films(menu)
		_tidy()
		return
	await _shot("story")
	menu.open()
	await _wait(30)
	await _shot("main")
	await _bag(menu)
	if not OS.get_cmdline_user_args().has("--bag"):
		await _other_pages(menu)
	menu.close()
	_tidy()


func _tidy() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


func _films(menu: PauseMenu) -> void:
	menu.open()
	await _film("open", 8)
	await _wait(20)
	menu._open_page("Bag")
	await _film("turn", 8)
	await _wait(20)
	var bag: PauseBag = menu.stack[-1] as PauseBag
	await _film("look", 1)
	bag.item_row(GameItems.POTION).grab_focus()
	await _film("look", 7, 1)
	bag.item_row(GameItems.POTION).pressed.emit()
	await _wait(24)
	(menu.stack[-1] as PauseChoice).choice("u0").pressed.emit()
	await _film("give", 28)
	menu.close()
	await _film("close", 4)


## Numbered from `first`.
func _film(moment: String, count: int, first: int = 0) -> void:
	for i: int in range(first, first + count):
		await RenderingServer.frame_post_draw
		var image: Image = root.get_texture().get_image()
		image.resize(image.get_width() / 2, image.get_height() / 2, Image.INTERPOLATE_BILINEAR)
		image.save_png(out.path_join("%s-film-%s-%02d.png" % [tag, moment, i]))
		await process_frame
		await process_frame


func _bag(menu: PauseMenu) -> void:
	menu._open_page("Bag")
	await _wait(20)
	await _shot("bag")
	var bag: PauseBag = menu.stack[-1] as PauseBag
	bag.item_row(GameItems.POTION).grab_focus()
	await _wait(24)
	await _shot("bag-potion")
	(bag.badges.get_child(0) as Control).grab_focus()
	await _wait(24)
	await _shot("bag-badge")
	(bag.badges.get_child(1) as Control).grab_focus()
	await _wait(24)
	await _shot("bag-badge-not-won")
	bag.item_row(GameItems.POTION).grab_focus()
	bag.item_row(GameItems.POTION).pressed.emit()
	await _wait(90)
	await _shot("give-to")
	var choice: PauseChoice = menu.stack[-1] as PauseChoice
	choice.choice("u0").pressed.emit()
	await _wait(25)
	await _shot("pouring")
	await _wait(19)
	await _shot("given")
	await _wait(40)
	# The berry, for the worn-out one.
	menu.step_back()
	bag.item_row(GameItems.WAKE_UP_BERRY).grab_focus()
	bag.item_row(GameItems.WAKE_UP_BERRY).pressed.emit()
	await _wait(24)
	await _shot("give-berry")
	menu.step_back()
	await _wait(4)
	menu.party.take_item(GameItems.BIG_POTION)
	bag.refresh()
	bag.item_row(GameItems.BIG_POTION).grab_focus()
	await _wait(24)
	await _shot("bag-none-left")
	# A finger: no highlight, the picked card keeps its yellow edge.
	var touch := InputEventScreenTouch.new()
	touch.position = Vector2(4.0, 4.0)
	touch.pressed = true
	Input.parse_input_event(touch)
	touch = touch.duplicate() as InputEventScreenTouch
	touch.pressed = false
	Input.parse_input_event(touch)
	await _wait(2)
	bag.item_row(GameItems.BIG_POTION).release_focus()
	bag.select(GameItems.WAKE_UP_BERRY)
	await _wait(24)
	await _shot("bag-finger")
	_controller()
	menu.step_back()
	await _wait(4)


func _other_pages(menu: PauseMenu) -> void:
	menu._open_page("Team")
	await _wait(16)
	await _shot("team")
	var team: PauseTeam = menu.stack[-1] as PauseTeam
	team.move_button.pressed.emit()
	await _wait(6)
	await _shot("team-moving")
	team.cancel_step()
	team.show_fighter(3)
	team.rename_button.pressed.emit()
	await _wait(14)
	await _shot("rename")
	menu.step_back()
	team.show_fighter(0)
	team.item_button.pressed.emit()
	await _wait(14)
	await _shot("give-item")
	menu.step_back()
	menu.step_back()
	for page: String in ["Map", "Settings", "Binder"]:
		menu._open_page(page)
		await _wait(16)
		await _shot(page.to_lower())
		if page == "Settings":
			(menu.stack[-1] as PauseSettings).controls_button.pressed.emit()
			await _wait(14)
			await _shot("controls")
			menu.step_back()
		menu.step_back()


## Makes the menu show the controller's highlight.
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
