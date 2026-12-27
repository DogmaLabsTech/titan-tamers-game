extends SceneTree
## A film of meeting a dark titan (NightDust) as the player does: evening in a wild area, the dust falls on a wanderer, the
## tamer walks up to it, and the fight opens. In the game's own camera, with one close look. Not a test; on a hidden
## screen, never the real desktop, with a made-up save, from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --resolution 1920x1080 --fixed-fps 30 --write-movie <dir>/night.avi --script tests/titans/film_night_dust.gd [-- --titan frostfang --place shellport]
## It prints "MARK <name> <frame>" for each part, to cut the loading off (ffmpeg).

const SAVE: String = '{"version": 1, "titans": [], "coins": 40, "badges": ["first", "tide", "ember", "gale", "star"], "fighters": [{"id": "blazehound", "uid": "one", "nickname": "", "level": 14, "xp": 0, "hurt": 0}]}'
const FILE: String = "user://tests/capture/night-dust.json"
## Seconds of each part.
const EVENING: float = 1.6
const CLOSE: float = 6.0
## So long into the close look the dust falls.
const FALLS: float = 1.7
const WALK: float = 5.0
const FIGHT: float = 9.5


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	DirAccess.make_dir_recursive_absolute(FILE.get_base_dir())
	for suffix: String in ["", ".bak"]:
		DirAccess.remove_absolute(FILE + suffix)
	var file: FileAccess = FileAccess.open(FILE, FileAccess.WRITE)
	file.store_string(SAVE)
	file.close()
	GameSave.of(root).use_file(FILE)
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var screen: StoryScreen = current_scene as StoryScreen
	var place: String = _arg("--place", "shellport")
	var life: BattleLife = screen.get_node("BattleLife") as BattleLife
	var wild: WildLife = life.wild
	if place != GamePlaces.HEARTHFIELD:
		var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
		travel.go_now(place)
		await _wait(5)
		wild = travel.place.wild
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	var tamer: Tamer = screen.tamer()
	# On the path, where nothing hides it.
	var home: Vector2 = Vector2(float(_arg("--x", "1.2")), float(_arg("--z", "-28.0")))
	if place != GamePlaces.HEARTHFIELD:
		var from: Vector3 = PlaceMaps.origin(place)
		home += Vector2(from.x, from.z)
	while not wild.wanderers.is_empty():
		wild._remove(0)
	var w: Dictionary = wild.place_wanderer(_arg("--titan", "frostfang"), home)
	w["wait"] = 1000.0
	w["yaw"] = 0.35
	wild._stand(w, home)
	wild._rustle_wait = 1000.0
	tamer.place_at(wild.ground_at(home + Vector2(0.9, 4.4)), PI)
	screen.camera().snap()
	day.day_length = 60.0
	day.time = 0.772
	await _wait(20)
	_mark("evening")
	await _seconds(EVENING)
	# Close: night falls, and the dust with it.
	_mark("close")
	var eye := Camera3D.new()
	eye.fov = 34.0
	screen.get_node("World").add_child(eye)
	eye.make_current()
	var at: Vector3 = (w["node"] as Node3D).global_position
	wild._dust_wait = 1000.0
	for i: int in int(CLOSE * 30.0):
		if i == int(FALLS * 30.0):
			_mark("falls")
			day.time = maxf(day.time, 0.8)
			wild._dust_wait = 0.0
		var share: float = i / (CLOSE * 30.0)
		var turn: float = lerpf(-0.75, 0.42, smoothstep(0.0, 1.0, share))
		var far: float = lerpf(4.4, 3.5, smoothstep(0.25, 1.0, share))
		eye.global_position = at + Vector3(sin(turn) * far, 1.0, cos(turn) * far)
		eye.look_at(at + Vector3(0.0, 0.58, 0.0))
		await process_frame
	day.day_length = DayCycle.DAY_LENGTH
	day.time = 0.92
	eye.queue_free()
	screen.camera().current = true
	screen.camera().snap()
	_mark("walk")
	WildLife.meet_in_scripts = true
	BattleScreen.shows_in_scripts = true
	wild._calm = 0.0
	Input.action_press(StoryControls.UP, 0.6)
	for i: int in int(WALK * 30.0):
		await process_frame
		if tamer.held or life.fight != null:
			break
	Input.action_release(StoryControls.UP)
	for i: int in 90:
		await process_frame
		if life.fight != null:
			break
	_mark("fight")
	await _seconds(FIGHT)
	_mark("end")
	quit(0)


func _mark(name: String) -> void:
	print("MARK %s %d" % [name, Engine.get_process_frames()])


func _seconds(s: float) -> void:
	await _wait(roundi(s * 30.0))


func _wait(frames: float) -> void:
	for i: int in int(frames):
		await process_frame


func _arg(flag: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(flag)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback
