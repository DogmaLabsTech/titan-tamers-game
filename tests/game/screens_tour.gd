extends SceneTree
## Plays the coin, shop, healing and first-badge screens on a made-up save (never the player's),
## from the game camera, and writes stills and (with --frames) every frame for a video.
## Run on a hidden screen, from the repo root, once per size:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy \
##     --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 --fixed-fps 30 \
##     --script tests/game/screens_tour.gd -- --out <folder> [--frames <folder>] [--only coins,shop,heal,badge]
## (and --resolution 1366x1024 with a 1366x1024 screen). Writes <folder>/<size>-<moment>.png; with --frames,
## <frames>/<part>/frame<n>.jpg for each part (ffmpeg -framerate 30 -i frame%05d.jpg ...).
## Parts: coins (a wild win's end card and the purse), shop (open, buy, short of coins),
## heal (a hurt team healed; a broke player given balls), badge (the gym's question, the win, the badge).

var out: String
var frames: String
var tag: String
var file: String
var part: String = ""
var _frame: int = 0
var _frame_part: String = ""
var story: StoryScreen
var life: BattleLife
var rooms: RoomLife
var doors: BuildingDoors


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	out = _arg("--out", "")
	frames = _arg("--frames", "")
	var only: PackedStringArray = _arg("--only", "coins,shop,heal,badge").split(",")
	if out.is_empty():
		push_error("screens_tour: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	tag = "%dx%d" % [root.size.x, root.size.y]
	file = "user://tests/%s/screens-tour.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	RenderingServer.frame_post_draw.connect(_record)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	_write_save(290, 2)
	await router.go("story")
	await _wait(20)
	story = current_scene as StoryScreen
	life = story.get_node("BattleLife") as BattleLife
	rooms = story.get_node("RoomLife") as RoomLife
	doors = story.get_node("Doors") as BuildingDoors
	if only.has("coins"):
		await _coins()
	if only.has("shop"):
		await _shop()
	if only.has("heal"):
		await _heal()
	if only.has("badge"):
		await _badge()
	part = ""
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


## A wild win: the end card's coins, then the purse at the shop.
func _coins() -> void:
	part = "coins"
	var foe: Array[Fighter] = [Fighter.make(GameTitans.of(root), "vinelet", 3)]
	life.start_fight(foe, false, "A wild Vinelet!")
	await _wait(30)
	life.fight.battle._win()
	life.fight._after_action()
	await _wait(30)
	await _shot("coins-won")
	await _wait(20)
	life.fight._finish()
	await _wait(20)
	await _shot("coins-after-fight")
	await _go_in("shop")
	await _shot("coins-shop-room")


func _shop() -> void:
	part = "shop"
	await _go_in("shop")
	life.open_shop()
	await _wait(20)
	await _shot("shop-open")
	life.shop.buy(GameItems.TAMER_BALL)
	await _wait(20)
	await _shot("shop-bought-ball")
	life.shop.buy(GameItems.POTION)
	await _wait(20)
	life.shop.buy(GameItems.LUCKY_CHARM)
	await _wait(20)
	await _shot("shop-short")
	var down := InputEventJoypadButton.new()
	down.button_index = JOY_BUTTON_DPAD_DOWN
	down.pressed = true
	Input.parse_input_event(down)
	await _wait(2)
	var up := down.duplicate() as InputEventJoypadButton
	up.pressed = false
	Input.parse_input_event(up)
	await _wait(8)
	await _shot("shop-highlight")
	life.shop.close()
	await _wait(15)
	await _shot("shop-closed")


func _heal() -> void:
	part = "heal"
	for f: Fighter in life.party.fighters:
		f.take(f.max_hp() / 2)
	life.party.fighters[1].take(life.party.fighters[1].max_hp())
	await _go_in("medical")
	await _shot("heal-counter")
	life.accept()
	await _wait(8)
	await _shot("heal-filling")
	await _wait(40)
	await _shot("heal-done")
	life.close_panel()
	await _wait(10)
	life.party.coins = 0
	life.party.balls = 0
	life.accept()
	await _wait(30)
	await _shot("heal-gift")
	life.close_panel()
	life.party.coins = 40
	await _wait(10)
	life.accept()
	await _wait(40)
	await _shot("heal-already")
	life.close_panel()
	await _wait(10)


func _badge() -> void:
	part = "badge"
	await _go_in("gym")
	await _shot("badge-counter")
	life.accept()
	await _wait(20)
	await _shot("badge-ask")
	life.start_gym()
	await _wait(40)
	await _shot("badge-fight")
	life.fight.battle._finish("badge")
	life.fight._after_action()
	await _wait(45)
	await _shot("badge-won")
	await _wait(20)
	life.fight._finish()
	await _wait(12)
	await _shot("badge-card-grow")
	await _wait(40)
	await _shot("badge-card")
	if life.badge_card != null:
		life.badge_card.close()
	await _wait(30)
	await _shot("badge-after")
	life.accept()
	await _wait(20)
	await _shot("badge-again")
	life.close_panel()
	await _wait(10)


## Into a building, standing at its counter.
func _go_in(building: String) -> void:
	doors.start_inside(building, rooms.counter_spot(building), 0.0)
	await _wait(40)


func _write_save(coins: int, balls: int) -> void:
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string('{"version": 1, "titans": [], "coins": %d, "balls": %d, "fighters": [{"uid": "starter", "id": "cinderpup", "level": 6}, {"uid": "b", "id": "vinelet", "level": 5}]}\n' % [coins, balls])
	f.close()
	GameSave.of(root).use_file(file)


func _wait(count: int) -> void:
	for i: int in count:
		await process_frame


func _record() -> void:
	if frames.is_empty() or part.is_empty():
		return
	var dir: String = frames.path_join(part)
	if part != _frame_part:
		_frame_part = part
		_frame = 0
		DirAccess.make_dir_recursive_absolute(dir)
	_frame += 1
	root.get_texture().get_image().save_jpg(dir.path_join("frame%05d.jpg" % _frame), 0.85)


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s-%s.png" % [tag, name]))
