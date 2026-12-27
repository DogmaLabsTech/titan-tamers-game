extends SceneTree
## Films of the Fusion Lab with their sound, on a made-up save (never the player's), one part at a time:
##   xvfb-run -a -s "-screen 0 1366x1024x24" godot --path . --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie town.avi --script tests/fusion/film_fusion.gd -- --part town
## Parts: town (from the path to the lab's door and in), mix (--mix sizzlet: choose it, fuse it, its card), fight (--mix sizzlet:
## it fights beside the player). Movie Maker takes the game's own size.

const SAVE: String = "user://tests/film-fusion-%s.json"

var router: GameRouter
var titans: GameTitans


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
	var mix: String = _arg("--mix", "sizzlet")
	DirAccess.make_dir_recursive_absolute("user://tests")
	var path: String = SAVE % (part + mix)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	var save: GameSave = GameSave.of(root)
	save.use_file(path)
	var party: Party = Party.open(save, titans)
	party.fighters.clear()
	for id: String in ["driplet", "magmite", "frostfang", "voltjaw"]:
		party.fighters.append(Fighter.make(titans, id, 14))
	if part == "fight":
		party.fighters.push_front(Fighter.make(titans, mix, 14))
	party.coins = 460
	party.badges.append("first")
	party.persist()
	match part:
		"town":
			await _town()
		"mix":
			await _mix(mix)
		"fight":
			await _fight(party, _arg("--foe", "mossling"))
	quit()


func _wait(seconds: float) -> void:
	for i: int in roundi(seconds * 30.0):
		await process_frame


func _town() -> void:
	router.fade_time = 0.0
	await router.go("story")
	router.fade_time = 0.18
	var story: StoryScreen = current_scene as StoryScreen
	await process_frame
	story.tamer().place_at(Vector3(-6.4, 0.0, -1.4), -PI / 2.0)
	story.camera().snap()
	await _wait(0.5)
	for i: int in 200:
		var at: Vector3 = story.tamer().global_position
		var way := Vector2(LabDoor.STEP.x + 0.2 - at.x, LabDoor.STEP.z + 0.25 - at.z)
		if way.length() < 0.25:
			break
		way = way.normalized() * 0.9
		_tilt(way)
		await process_frame
	_tilt(Vector2.ZERO)
	story.tamer().place_at(story.tamer().global_position, atan2(LabDoor.SPOT.x - LabDoor.STEP.x, LabDoor.SPOT.z - LabDoor.STEP.z))
	await _wait(1.3)
	(story.get_node("LabDoor") as LabDoor).accept()
	await _wait(1.2)


func _tilt(way: Vector2) -> void:
	for axis: Array in [[JOY_AXIS_LEFT_X, way.x], [JOY_AXIS_LEFT_Y, way.y]]:
		var tilt := InputEventJoypadMotion.new()
		tilt.axis = axis[0]
		tilt.axis_value = axis[1]
		Input.parse_input_event(tilt)


func _mix(mix: String) -> void:
	# As they are after a moment at the lab's door.
	var all: Array[GameTitans.Titan] = []
	for id: String in ["driplet", "magmite", "sizzlet", "frostfang", "voltjaw", "hailjaw"]:
		all.append(titans.get_titan(id))
	await process_frame
	MenuPortrait.prepare(root, all)
	RenderingServer.render_loop_enabled = true
	await _wait(3.0)
	print("LAB AT FRAME ", Engine.get_process_frames())
	router.fade_time = 0.0
	await router.go("fusion")
	var screen: FusionScreen = current_scene as FusionScreen
	var other: String = "hailjaw" if mix == "sizzlet" else "sizzlet"
	screen.choose(titans.get_titan(other if mix == "hailjaw" else mix))
	await _wait(1.4)
	screen.choose(titans.get_titan(mix))
	await _wait(1.0)
	screen.fuse.pressed.emit()
	while screen.show != null:
		await process_frame
	await _wait(2.6)


func _fight(party: Party, foe: String) -> void:
	await process_frame
	var battle: Battle = Battle.start(party, [Fighter.make(titans, foe, 15)] as Array[Fighter], false, 7)
	var fight := BattleScreen.new()
	root.add_child(fight)
	fight.begin(battle, "A wild %s!" % titans.get_titan(foe).name)
	for i: int in 400:
		if battle.phase == Battle.Phase.CHOOSE and not fight.popup.visible:
			break
		await process_frame
	await _wait(1.0)
	battle.play(battle.best_attack())
	fight._after_action()
	await _wait(3.4)
