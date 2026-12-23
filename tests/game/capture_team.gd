extends SceneTree
## Stills of the pause menu's Team page and its name page, on a made-up save (never the player's). Run on a
## hidden screen, from the repo root, once per size, on the renderer the iPad uses:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy --display-driver x11 \
##     --rendering-method mobile --rendering-driver vulkan --resolution 1366x1024 --fixed-fps 30 \
##     --script tests/game/capture_team.gd -- --out <folder> [--only team,worn,moving,...] [--film]
## Writes <folder>/<size>-<moment>.png. --film: how it moves, half-size pictures 1/15 s apart.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": ["first"], "bag": {"potion": 2, "big-potion": 1, "wake-up-berry": 1}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "u1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 10, "hurt": 999}, {"uid": "u2", "id": "bubbo", "nickname": "Plim", "level": 5, "xp": 70, "hurt": 24}, {"uid": "u3", "id": "zaplet", "nickname": "", "level": 4, "xp": 55, "hurt": 0}, {"uid": "u4", "id": "thornbeast", "nickname": "", "level": 14, "xp": 20, "hurt": 60}, {"uid": "u5", "id": "abyssa", "nickname": "WWMMWWMMWWMM", "level": 24, "xp": 80, "hurt": 0}, {"uid": "u6", "id": "drageen", "nickname": "Wobb", "level": 3, "xp": 0, "hurt": 0}, {"uid": "u7", "id": "grovecolossus", "nickname": "", "level": 31, "xp": 30, "hurt": 12}, {"uid": "u8", "id": "cinderpup", "nickname": "", "level": 2, "xp": 0, "hurt": 0}]}'

var out: String
var tag: String
var file: String
var only: PackedStringArray


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	if out.is_empty():
		push_error("capture_team: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	only = _arg("--only", "").split(",", false)
	tag = "%dx%d" % [root.size.x, root.size.y]
	file = "user://tests/%s/capture-team-%s.json" % [ProjectSettings.globalize_path("res://").md5_text().substr(0, 12), tag]
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(SAVE)
	f.close()
	GameSave.of(root).use_file(file)
	GameAudio.of(root).use_settings_file(file + ".settings")
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	root.disable_3d = true  # The world is only a backdrop here: not drawn while it settles.
	await router.go("story")
	await _wait(30)
	root.disable_3d = false
	await _wait(4)
	var menu: PauseMenu = (current_scene as StoryScreen).get_node("PauseMenu") as PauseMenu
	_controller()
	menu.open()
	await _wait(20)
	menu._open_page("Team")
	if OS.get_cmdline_user_args().has("--film"):
		await _film("open", 14)
		await _wait(40)
		await _films(menu.stack[-1] as PauseTeam)
	else:
		await _wait(100)
		await _stills(menu, menu.stack[-1] as PauseTeam)
	menu.close()
	for suffix: String in ["", ".bak", ".tmp", ".settings", ".settings.tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


func _stills(menu: PauseMenu, team: PauseTeam) -> void:
	await _shot("team")
	for look: Array in [["worn", 1], ["water", 2], ["storm", 3], ["nature", 4], ["cosmic", 6], ["home", 7]]:
		if _wants(look[0]):
			team.row(look[1]).grab_focus()
			await _wait(50)
			await _shot(look[0])
	team.row(0).grab_focus()
	await _wait(6)
	team.move_button.pressed.emit()
	await _wait(4)
	team.row(2).grab_focus()
	await _wait(30)
	await _shot("moving")
	team.row(1).pressed.emit()
	await _wait(50)
	await _shot("refused")
	team.row(3).grab_focus()
	await _wait(10)
	team.rename_button.pressed.emit()
	await _wait(50)
	await _shot("rename")
	var page: PauseRename = menu.stack[-1] as PauseRename
	for letter: String in ["S", "P", "A", "R", "K", "Y"]:
		page.key(letter).pressed.emit()
	page.key("Y").grab_focus()
	await _wait(30)
	await _shot("rename-typed")


func _films(team: PauseTeam) -> void:
	team.row(1).grab_focus()
	await _film("look", 10)
	team.row(2).grab_focus()
	await _wait(30)
	team.move_button.pressed.emit()
	await _film("lift", 5)
	team.row(0).grab_focus()
	await _wait(6)
	team.row(0).pressed.emit()
	await _film("swap", 14)


func _wants(moment: String) -> bool:
	return only.is_empty() or only.has(moment)


## Makes the menu show the controller's highlight.
func _controller() -> void:
	for down: bool in [true, false]:
		var press := InputEventJoypadButton.new()
		press.button_index = JOY_BUTTON_LEFT_STICK
		press.pressed = down
		Input.parse_input_event(press)


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _shot(moment: String) -> void:
	if not _wants(moment):
		return
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s-%s.png" % [tag, moment]))


func _film(moment: String, count: int) -> void:
	for i: int in count:
		await RenderingServer.frame_post_draw
		var image: Image = root.get_texture().get_image()
		image.resize(image.get_width() / 2, image.get_height() / 2, Image.INTERPOLATE_BILINEAR)
		image.save_png(out.path_join("%s-film-%s-%02d.png" % [tag, moment, i]))
		await process_frame
		await process_frame
