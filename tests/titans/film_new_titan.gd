extends SceneTree
## A film of new titans where they live: the grown one walks by with the little ones behind it, each shows its moves up close, and
## then the same two in the dust of the night (NightDust). Not a test; on a hidden screen, never the real desktop, with a made-up save,
## from the repo root:
##   env -u WAYLAND_DISPLAY xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --resolution 1920x1080 --fixed-fps 30 --write-movie <dir>/new.avi --script tests/titans/film_new_titan.gd -- --titans chugbug,boilhorn --place cinder-hollow
## The titans from small to big. `--tall 0.9,1.9`: how tall each stands (m). It prints "MARK <name> <frame>" for each part, to cut it (ffmpeg).

const SAVE: String = '{"version": 1, "titans": [], "coins": 40, "badges": ["first", "tide", "ember", "gale", "star"], "flags": ["game_complete"], "fighters": [{"id": "blazehound", "uid": "one", "nickname": "", "level": 14, "xp": 0, "hurt": 0}]}'
const FILE: String = "user://tests/capture/new-titan.json"
const PARADE: float = 5.0
const BEHIND: int = 3
## A close look: the attack and the hit start at these seconds of it.
const CLOSE: float = 5.6
const MOVES: Dictionary[float, String] = {1.2: "attack", 3.7: "hit"}
const DARK: float = 4.0

var eye := Camera3D.new()
var world: Node3D
var around: Callable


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
	var screen: StoryScreen = current_scene as StoryScreen
	var place: String = _arg("--place", "cinder-hollow")
	var wild: WildLife = (screen.get_node("BattleLife") as BattleLife).wild
	var home := Vector2(float(_arg("--x", "0.0")), float(_arg("--z", "-28.0")))
	if place != GamePlaces.HEARTHFIELD:
		var travel: PlaceTravel = screen.get_node("PlaceTravel") as PlaceTravel
		travel.go_now(place)
		await _wait(5)
		wild = travel.place.wild
		var from: Vector3 = PlaceMaps.origin(place)
		home += Vector2(from.x, from.z)
	while not wild.wanderers.is_empty():
		wild._remove(0)
	wild.set_process(false)
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.day_length = 100000.0
	day.time = 0.42
	screen.tamer().place_at(wild.ground_at(home + Vector2(0.0, 14.0)), PI)
	for layer: Node in screen.find_children("*", "CanvasLayer", true, false):
		(layer as CanvasLayer).visible = false
	world = screen.get_node("World")
	eye.fov = 34.0
	world.add_child(eye)
	eye.make_current()
	var ids: PackedStringArray = _arg("--titans", "chugbug,boilhorn").split(",")
	var tall: PackedStringArray = _arg("--tall", "0.9,2.0").split(",")
	await _wait(20)
	# They walk by, up the path.
	var row: Array[TitanFigure] = [_stand(ids[-1], float(tall[-1]), wild, home, false)]
	for i: int in (BEHIND if ids.size() > 1 else 0):
		row.append(_stand(ids[0], float(tall[0]), wild, home, false))
	for figure: TitanFigure in row:
		figure.walk(true)
	_mark("parade")
	for i: int in int(PARADE * 30.0):
		var gone: float = i / 30.0 * 0.85
		for k: int in row.size():
			var back: float = 0.0 if k == 0 else float(tall[-1]) * 0.85 + float(tall[0]) * 1.25 * k
			row[k].position = wild.ground_at(home + Vector2(0.0, -4.5 + gone - back))
			row[k].rotation.y = 0.0
		var share: float = i / (PARADE * 30.0)
		var look: Vector3 = row[0].position + Vector3(0.0, float(tall[-1]) * 0.40, -float(tall[0]) * 1.1)
		eye.position = row[0].position + Vector3(float(_arg("--side", "1")) * lerpf(3.6, 4.6, share), lerpf(1.1, 1.9, share), lerpf(5.4, 3.6, share)) * (float(tall[-1]) / 2.0)
		eye.look_at(look)
		await process_frame
	for figure: TitanFigure in row:
		figure.queue_free()
	for i: int in ids.size():
		await _close(ids[i], float(tall[i]), wild, home, false)
	day.time = 0.92
	await _wait(5)
	for i: int in ids.size():
		await _close(ids[i], float(tall[i]), wild, home, true)
	_mark("end")
	quit(0)


func _close(id: String, tall: float, wild: WildLife, home: Vector2, dark: bool) -> void:
	var figure: TitanFigure = _stand(id, tall, wild, home, dark)
	figure.position = wild.ground_at(home)
	_look(figure, tall, -0.75)
	await _wait(12)
	_mark(("dark " if dark else "") + id)
	var long: float = DARK if dark else CLOSE
	for i: int in int(long * 30.0):
		for at: float in MOVES:
			if i == int(at * 30.0) and not (dark and at > 2.0):
				figure.act(MOVES[at])
		var turn: float = lerpf(-0.75, 0.70, smoothstep(0.0, 1.0, i / (long * 30.0)))
		_look(figure, tall, turn)
		await process_frame
	figure.queue_free()


func _look(figure: TitanFigure, tall: float, turn: float) -> void:
	eye.position = figure.position + Vector3(sin(turn) * 2.9, 0.75, cos(turn) * 2.9) * tall
	eye.look_at(figure.position + Vector3(0.0, 0.47, 0.0) * tall)


func _stand(id: String, tall: float, wild: WildLife, home: Vector2, dark: bool) -> TitanFigure:
	var species: GameTitans.Titan = GameTitans.of(root).get_titan(id)
	var figure: TitanFigure = TitanFigure.make(GameTitans.of(root).dark_of(id) if dark else species, tall)
	world.add_child(figure)
	figure.position = wild.ground_at(home)
	figure.stand_on_ground(true)
	return figure


func _mark(name: String) -> void:
	print("MARK %s %d" % [name, Engine.get_process_frames()])


func _wait(frames: int) -> void:
	for i: int in frames:
		await process_frame


func _arg(flag: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(flag)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback
