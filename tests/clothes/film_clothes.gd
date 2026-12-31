extends SceneTree
## Films of the clothing shop with their sound, on a made-up save (never the player's), one part at a time:
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy \
##     --resolution 1920x1080 --fixed-fps 60 --write-movie town.avi --script tests/clothes/film_clothes.gd -- --part town
## Parts: town (along the path to the wagon and in), shop (hats, a shirt, trousers, a backpack: tried on, bought), wear (out in the
## town with all of it on), fight (at a fight's start), night (the wagon with its lights on). With --still <file.png> it only writes the
## part's picture (town, wear, night, fight). --on <id,id>: what he has on in "wear" and "fight". Movie Maker takes the game's own size.

const SAVE: String = "user://tests/film-clothes-%s.json"
## What he has on after the shop.
const BOUGHT: Array[String] = ["trail-cap--dusk", "shirt-honey", "trousers-slate", "pack-sky"]

var router: GameRouter
var titans: GameTitans
var party: Party
var still: String


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	router = GameRouter.of(root)
	titans = GameTitans.of(root)
	var part: String = _arg("--part", "town")
	still = _arg("--still", "")
	DirAccess.make_dir_recursive_absolute("user://tests")
	var path: String = SAVE % part
	for tail: String in ["", ".bak", ".tmp"]:  # (or the game brings the last film's save back)
		DirAccess.remove_absolute(ProjectSettings.globalize_path(path + tail))
	var save: GameSave = GameSave.of(root)
	save.use_file(path)
	party = Party.open(save, titans)
	party.fighters.clear()
	for id: String in ["cinderpup", "driplet", "mossling"]:
		party.fighters.append(Fighter.make(titans, id, 14))
	party.badges.append("first")
	party.coins = 2000
	if part in ["wear", "fight"]:
		for id: String in _arg("--on", ",".join(BOUGHT)).split(","):
			Wardrobe.buy(party, id)
	party.persist()
	GameInput.of(root).last_kind = GameInput.CONTROLLER
	RenderingServer.render_loop_enabled = still.is_empty()  # (Every frame drawn takes a while on a computer with no graphics card.)
	match part:
		"town":
			await _town()
		"shop":
			await _shop()
		"wear":
			await _wear()
		"fight":
			await _fight()
		"night":
			await _night()
	quit()


func _wait(seconds: float) -> void:
	for i: int in roundi(seconds * _rate()):
		await process_frame


func _rate() -> float:
	return 1.0 / maxf(root.get_process_delta_time(), 0.001)


func _picture() -> void:
	RenderingServer.render_loop_enabled = true
	for i: int in 3:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(still)
	print("saved ", still)


func _tilt(way: Vector2) -> void:
	for axis: Array in [[JOY_AXIS_LEFT_X, way.x], [JOY_AXIS_LEFT_Y, way.y]]:
		var tilt := InputEventJoypadMotion.new()
		tilt.axis = axis[0]
		tilt.axis_value = axis[1]
		Input.parse_input_event(tilt)


func _press(button: JoyButton) -> void:
	for down: bool in [true, false]:
		var press := InputEventJoypadButton.new()
		press.button_index = button
		press.pressed = down
		Input.parse_input_event(press)
		await process_frame
		await process_frame


func _story(at: Vector3, facing: float) -> StoryScreen:
	router.fade_time = 0.0
	await router.go("story")
	router.fade_time = 0.18
	var story: StoryScreen = current_scene as StoryScreen
	await process_frame
	story.tamer().place_at(at, facing)
	story.camera().snap()
	await _wait(0.6)
	return story


func _walk(story: StoryScreen, to: Vector3, near: float = 0.25) -> void:
	for i: int in 900:
		var at: Vector3 = story.tamer().global_position
		var way := Vector2(to.x - at.x, to.z - at.z)
		if way.length() < near:
			break
		_tilt(way.normalized().rotated(story.tamer().view_yaw) * 0.95)
		await process_frame
	_tilt(Vector2.ZERO)


func _town() -> void:
	var story: StoryScreen = await _story(Vector3(5.6, 0.0, -0.9), -PI / 2.0)
	await _walk(story, ClothesDoor.STEP + Vector3(-0.25, 0.0, 0.1))
	story.tamer().place_at(story.tamer().global_position, -PI / 2.0)
	await _wait(1.4)
	if not still.is_empty():
		await _picture()
		return
	await _press(JOY_BUTTON_A)
	await _wait(0.5)


func _night() -> void:
	DayCycle._left_at = 0.0
	var story: StoryScreen = await _story(ClothesDoor.STEP + Vector3(-2.2, 0.0, 0.9), -PI / 2.0)
	await _wait(1.2)
	if not still.is_empty():
		await _picture()
	print("night ", (story.get_node("World/DayCycle") as DayCycle).night())


func _shop() -> void:
	router.fade_time = 0.0
	await router.go("clothes")
	print("SHOP AT FRAME ", Engine.get_process_frames())
	await _wait(1.2)
	for step: Array in [
		[JOY_BUTTON_DPAD_RIGHT, 0.9], [JOY_BUTTON_DPAD_RIGHT, 0.9], [JOY_BUTTON_DPAD_DOWN, 0.9], [JOY_BUTTON_DPAD_DOWN, 1.3],
		[JOY_BUTTON_DPAD_LEFT, 1.2], [JOY_BUTTON_DPAD_LEFT, 1.0], [JOY_BUTTON_DPAD_UP, 0.4], [JOY_BUTTON_DPAD_UP, 0.4], [JOY_BUTTON_DPAD_RIGHT, 0.7],
		[JOY_BUTTON_A, 0.4], [JOY_BUTTON_DPAD_LEFT, 0.7], [JOY_BUTTON_DPAD_LEFT, 0.9], [JOY_BUTTON_DPAD_RIGHT, 0.2], [JOY_BUTTON_DPAD_LEFT, 0.5],
		[JOY_BUTTON_DPAD_RIGHT, 0.15], [JOY_BUTTON_DPAD_RIGHT, 0.15], [JOY_BUTTON_DPAD_RIGHT, 0.4], [-1, 0.0],
	]:
		if step[0] == -1:
			break
		await _press(step[0])
		await _wait(step[1])
	var shop: ClothesShop = current_scene as ClothesShop
	shop.try_on("trail-cap--dusk")
	shop.deal.grab_focus()
	await _wait(0.6)
	await _press(JOY_BUTTON_A)
	await _wait(2.6)
	for shelf: Array in [["shirt", ["shirt-sea", "shirt-honey"]], ["trousers", ["trousers-sand", "trousers-moss", "trousers-slate"]], ["shoes", ["shoes-red", "shoes-sky"]], ["pack", ["pack-sky"]]]:
		await _press(JOY_BUTTON_RIGHT_SHOULDER)
		await _wait(0.9)
		for id: String in shelf[1]:
			shop.tile_of(id).grab_focus()
			await _wait(0.85)
		if shelf[0] == "shoes":
			continue
		await _press(JOY_BUTTON_A)
		await _wait(0.35)
		await _press(JOY_BUTTON_A)
		await _wait(1.7)
	var spin := InputEventJoypadMotion.new()
	spin.axis = JOY_AXIS_RIGHT_X
	spin.axis_value = 0.75
	Input.parse_input_event(spin)
	shop.stage.look_at_shelf("")
	await _wait(2.7)
	spin.axis_value = 0.0
	Input.parse_input_event(spin)
	await _wait(0.6)
	await _press(JOY_BUTTON_B)
	await _wait(0.3)


func _wear() -> void:
	var story: StoryScreen = await _story(ClothesDoor.STEP, PI / 2.0)
	await _wait(0.5)
	await _walk(story, Vector3(8.0, 0.0, -0.8))
	await _walk(story, Vector3(3.0, 0.0, 1.2))
	if not still.is_empty():
		await _wait(0.4)
		await _picture()
		return
	await _walk(story, Vector3(0.5, 0.0, 6.0))
	await _wait(0.8)
	await _press(JOY_BUTTON_X)
	await _wait(1.0)


func _fight() -> void:
	await process_frame
	var battle: Battle = Battle.start(party, [Fighter.make(titans, "pebblump", 12)] as Array[Fighter], false, 7)
	var fight := BattleScreen.new()
	root.add_child(fight)
	fight.begin(battle, "A wild %s!" % titans.get_titan("pebblump").name)
	await _wait(4.0 if not still.is_empty() else 9.0)
	if not still.is_empty():
		await _picture()
