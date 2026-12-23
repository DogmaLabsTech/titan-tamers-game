extends SceneTree
## Stills of the pause menu's map, on a made-up save (never the player's). Run on a hidden screen, from the repo root,
## once per size:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy \
##     --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 --fixed-fps 30 --script tests/game/capture_map.gd -- --out <folder>
## (and --resolution 1366x1024 with a 1366x1024 screen; the project's own renderer: --rendering-method mobile).
## Without --story the page stands alone on a plain backdrop (seconds instead of a minute; it cannot travel); with it the
## map is opened in Story Mode itself, and the last still is after Travel. --only a,b takes only those moments.
## Writes <folder>/<size>-map-<moment>.png: start (one place open), some (three open), all, picked, closed, near, nearest,
## washing (a new place's paint), keys (the controller's highlight), away (near one place, the others at the edge).
## --film: how it moves instead, half-size pictures: <size>-film-<other|near|wash>-<number>.png.

const SAVE: String = '{"version": 1, "titans": [], "coins": 120, "balls": 3, "badges": %s, "bag": {"potion": 2}, "fighters": [{"uid": "u0", "id": "blazehound", "nickname": "Zorb", "level": 6, "xp": 40, "hurt": 9}, {"uid": "u1", "id": "cinderpup", "nickname": "Quix", "level": 5, "xp": 10, "hurt": 0}, {"uid": "u2", "id": "bubbo", "nickname": "Plim", "level": 5, "xp": 0, "hurt": 0}, {"uid": "u3", "id": "zaplet", "nickname": "", "level": 4, "xp": 0, "hurt": 0}, {"uid": "u4", "id": "splashfin", "nickname": "Wobb", "level": 3, "xp": 0, "hurt": 0}]}'

## A menu that is only a frame: enough for the page to ask its party and where the tamer is.
class PlainMenu extends PauseMenu:
	func _ready() -> void:
		pass

	func _process(_delta: float) -> void:
		pass

	func _unhandled_input(_event: InputEvent) -> void:
		pass

	func is_open() -> bool:
		return false


var out: String
var tag: String
var file: String
var only: PackedStringArray
var in_story: bool = false
var plain: PlainMenu
var holder: Control


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	if out.is_empty():
		push_error("capture_map: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	only = _arg("--only", "").split(",", false)
	in_story = OS.get_cmdline_user_args().has("--story")
	tag = "%dx%d" % [root.size.x, root.size.y]
	file = "user://tests/%s/capture-map-%s.json" % [ProjectSettings.globalize_path("res://").md5_text().substr(0, 12), tag]
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	GameAudio.of(root).use_settings_file(file.get_base_dir().path_join("capture-map-settings.json"))
	if in_story:
		await _story()
	else:
		await _alone()
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


func _write_save(badges: Array) -> void:
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(SAVE % JSON.stringify(badges))
	f.close()
	GameSave.of(root).use_file(file)


func _wants(moment: String) -> bool:
	return only.is_empty() or only.has(moment)


func _story() -> void:
	_write_save(["first", "tide", "ember"])
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	await _wait(12)
	var story: StoryScreen = current_scene as StoryScreen
	var menu: PauseMenu = story.get_node("PauseMenu") as PauseMenu
	menu.open()
	menu._open_page("Map")
	await _wait(3)
	# The world stands still behind the menu: one picture of it is enough, and the software renderer is slow.
	menu.visible = false
	await _wait(2)
	await RenderingServer.frame_post_draw
	var world := TextureRect.new()
	world.texture = ImageTexture.create_from_image(root.get_texture().get_image())
	world.set_anchors_preset(Control.PRESET_FULL_RECT)
	var under := CanvasLayer.new()
	under.layer = menu.layer - 1
	under.add_child(world)
	root.add_child(under)
	root.disable_3d = true
	menu.visible = true
	Engine.time_scale = 5.0
	var page: PauseMap = menu.stack[-1] as PauseMap
	await _wait(8)
	await _shot("story-some")
	page._on_pin("shellport")
	page._on_pin("shellport")
	await _wait(12)
	await _shot("story-near")
	page.card.travel.pressed.emit()
	under.queue_free()
	root.disable_3d = false
	Engine.time_scale = 1.0
	await _wait(50)
	await _shot("story-travelled")


func _alone() -> void:
	var back := ColorRect.new()
	back.color = Color(0.17, 0.24, 0.30)
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(back)
	if OS.get_cmdline_user_args().has("--film"):
		await _films()
		return
	Engine.time_scale = 5.0  # What moves gets where it goes in a few frames: the software renderer is slow.
	for state: Array in [["start", []], ["some", ["first", "tide"]], ["all", ["first", "tide", "ember", "gale", "star"]]]:
		if not _wants(state[0]) and not (state[0] == "some" and only != PackedStringArray(["washing"])):
			continue
		PauseMap._seen.clear()
		var page: PauseMap = await _page(state[1])
		if _wants(state[0]):
			await _still(page, state[0])
		if state[0] == "some":
			await _moments(page)
		_drop()
	if _wants("washing"):
		PauseMap._seen.clear()
		await _page(["first"])
		_drop()
		var page: PauseMap = await _page(["first", "tide"])
		await _wait(5)
		await _still(page, "washing")
		_drop()


## How it moves, in small pictures: coming near a place, and the paint washing over a new one.
func _films() -> void:
	PauseMap._seen.clear()
	var page: PauseMap = await _page(["first"])
	await _wait(6)
	page._choose("shellport")
	await _film(page, "other", 6, 2)
	page.board.look_at_spot(GamePlaces.map_spot("hearthfield"), PauseMap.CLOSE)
	await _film(page, "near", 8, 3)
	_drop()
	page = await _page(["first", "tide"])
	await _film(page, "wash", 14, 8)
	_drop()


func _film(page: PauseMap, moment: String, count: int, apart: int) -> void:
	for i: int in count:
		await _wait(apart)
		_as_in_story(page)
		await RenderingServer.frame_post_draw
		var picture: Image = root.get_texture().get_image()
		picture.resize(picture.get_width() / 2, picture.get_height() / 2, Image.INTERPOLATE_LANCZOS)
		picture.save_png(out.path_join("%s-film-%s-%02d.png" % [tag, moment, i]))


func _moments(page: PauseMap) -> void:
	page._on_pin("shellport")
	if _wants("picked"):
		await _still(page, "picked")
	page._on_pin("shellport")
	if _wants("near"):
		await _still(page, "near")
	page._choose("cinder-hollow")
	page.board.look_at_spot(GamePlaces.map_spot("cinder-hollow"), MapView.NEAREST, true)
	if _wants("nearest"):
		await _still(page, "nearest")
	page._choose("hearthfield")
	page.board.look_at_spot(GamePlaces.map_spot("hearthfield"), 2.1, true)
	if _wants("away"):
		await _still(page, "away")
	page.board.whole(true)
	page._choose("galecrest")
	if _wants("closed"):
		await _still(page, "closed")
	if _wants("keys"):
		var press := InputEventJoypadButton.new()
		press.button_index = JOY_BUTTON_LEFT_STICK
		press.pressed = true
		Input.parse_input_event(press)
		await _wait(2)
		page.spot("shellport").grab_focus()
		await _still(page, "keys")


## The page alone has no Story Mode to travel in: its button shows as it would there.
func _as_in_story(page: PauseMap) -> void:
	var there: bool = page.chosen != page.here_area and page._open(page.chosen)
	page.card.travel.visible = there
	page.card.note.visible = page.card.note.visible and not there


func _still(page: PauseMap, moment: String) -> void:
	_as_in_story(page)
	page.board._jump()
	await _wait(5)
	await _shot(moment)


func _page(badges: Array) -> PauseMap:
	_write_save(badges)
	plain = PlainMenu.new()
	root.add_child(plain)
	plain.party = Party.open(GameSave.of(root), GameTitans.of(root))
	holder = MarginContainer.new()
	holder.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: String in ["left", "right"]:
		holder.add_theme_constant_override("margin_" + side, 64)
	holder.add_theme_constant_override("margin_top", 176)
	holder.add_theme_constant_override("margin_bottom", 64)
	plain.add_child(holder)
	var page: PauseMap = PauseMap.make(plain)
	holder.add_child(page)
	await _wait(3)
	return page


func _drop() -> void:
	root.remove_child(plain)
	plain.queue_free()


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _shot(moment: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s-map-%s.png" % [tag, moment]))
	print("SHOT ", moment)
