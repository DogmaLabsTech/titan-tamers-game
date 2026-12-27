extends SceneTree
## Stills of the bag, the shop's counter and paid packs, on a made-up save (never the player's).
## Run on a hidden screen, from the repo root, once per size:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --audio-driver Dummy \
##     --display-driver x11 --rendering-driver opengl3 --resolution 1920x1080 --fixed-fps 30 --script tests/battle/capture_bag_shop.gd -- --out <folder>
## (and --resolution 1366x1024 with a 1366x1024 screen). Writes <folder>/<size>-<moment>.png:
## shop, shop-highlight, bag, bag-who, bag-gym, pack-ready, pack-short.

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
		push_error("capture_bag_shop: give -- --out <folder>")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(out)
	tag = "%dx%d" % [root.size.x, root.size.y]
	file = "user://tests/%s/capture-bag-shop.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	_write_save(160)
	await router.go("story")
	await _wait(20)
	var story: StoryScreen = current_scene as StoryScreen
	var life: BattleLife = story.get_node("BattleLife") as BattleLife
	var rooms: RoomLife = story.get_node("RoomLife") as RoomLife
	(story.get_node("Doors") as BuildingDoors).start_inside("shop", rooms.counter_spot("shop"), 0.0)
	await _wait(30)
	life.open_shop()
	await _wait(10)
	await _shot("shop")
	var down := InputEventJoypadButton.new()
	down.button_index = JOY_BUTTON_DPAD_DOWN
	down.pressed = true
	Input.parse_input_event(down)
	await _wait(6)
	await _shot("shop-highlight")
	life.shop.close()
	for f: Fighter in life.party.fighters:
		f.hurt = 0
	life.party.add_item(GameItems.POTION, 2)
	life.party.add_item(GameItems.WAKE_UP_BERRY)
	life.party.add_item(GameItems.LUCKY_CHARM)
	life.party.fighters[0].take(12)
	life.party.fighters[1].take(life.party.fighters[1].max_hp())
	var foe: Array[Fighter] = [Fighter.make(GameTitans.of(root), "vinelet", 3)]
	life.start_fight(foe, false, "A wild Vinelet!")
	await _wait(40)
	life.fight.open_bag()
	await _wait(6)
	await _shot("bag")
	life.fight._pick_item(GameItems.WAKE_UP_BERRY)
	await _wait(6)
	await _shot("bag-who")
	life.fight._close_popup()
	life.fight.battle.run_away()
	life.fight._after_action()
	await _wait(10)
	life.fight._finish()
	await _wait(10)
	life.start_gym()
	await _wait(40)
	life.fight.open_bag()
	await _wait(6)
	await _shot("bag-gym")
	life.fight._close_popup()
	life.fight.battle.run_away()
	life.fight._after_action()
	life.fight._finish()
	await _wait(10)
	await router.go(GameRouter.MENU)
	_write_save(60)
	await router.go("pack")
	await _wait(30)
	await _shot("pack-ready")
	await router.go(GameRouter.MENU)
	_write_save(7)
	await router.go("pack")
	await _wait(30)
	await _shot("pack-short")
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)
	quit(0)


func _write_save(coins: int) -> void:
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string('{"version": 1, "titans": [], "coins": %d, "fighters": [{"uid": "starter", "id": "cinderpup", "level": 6}, {"uid": "b", "id": "vinelet", "level": 5}]}\n' % coins)
	f.close()
	GameSave.of(root).use_file(file)


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _shot(name: String) -> void:
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join("%s-%s.png" % [tag, name]))
