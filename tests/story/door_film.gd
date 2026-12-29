extends SceneTree
## Goes in at a building's door and out again the way a player does (one push held on the stick), measures what the player
## would feel and, with --write-movie, films it. Not a test (the check does not run it). The
## same film can be made before and after a change. From the repo root:
##   godot --headless --path . --fixed-fps 60 --script tests/story/door_film.gd -- --house shop --how run
##   xvfb-run -a -s "-screen 0 1280x720x24" godot --path . --display-driver x11 --rendering-driver opengl3 \
##     --rendering-method gl_compatibility --audio-driver Dummy --resolution 1280x720 --fixed-fps 30 \
##     --write-movie <dir>/f.png --script tests/story/door_film.gd -- --house shop --how run
## --place <id>: another town's (PlaceMaps); --house home|shop|medical|gym|all; --how run|walk|bike;
## --from front|left|right|look (look: from the front, the view turned a quarter to the side); --time <0 to 1>: the hour.
## The save is made up and never written.

const LIMIT: float = 9.0
## A frame counts as dark from this much veil.
const DARK: float = 0.5

var screen: StoryScreen
var doors: BuildingDoors
var _clock: float = 0.0
var _push: Vector2 = Vector2.ZERO
var _track: Array[Dictionary] = []


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	GameRouter.of(root).fade_time = 0.0
	var save: GameSave = GameSave.of(root)
	save.use_file("user://tests/%s/door-film-never-written.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12))
	save.titans.clear()
	for id: String in ["bubbo", "diamondknite", "blazehound", "drageen"]:
		save.add_titan(id, "Made-up " + id)
	await GameRouter.of(root).go("story")
	screen = current_scene as StoryScreen
	doors = screen.get_node("Doors") as BuildingDoors
	var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = float(_arg("--time", "0.45"))
	day.apply()
	var place: String = _arg("--place", "")
	if not place.is_empty():
		(screen.get_node("PlaceTravel") as PlaceTravel).go_now(place)
	await _steps(10)
	var only: String = _arg("--house", "shop")
	for i: int in doors.houses.buildings.size():
		if only == "all" or doors.houses.buildings[i] == only:
			await _visit(i, place)
	quit(0)


func _visit(index: int, place: String) -> void:
	var how: String = _arg("--how", "run")
	var from: String = _arg("--from", "front")
	var tamer: Tamer = screen.tamer()
	var camera: FollowCamera = screen.camera()
	var door: Array[Vector3] = doors.houses.door_of(index)
	var out: Vector3 = door[1]
	var aside: Vector3 = out.rotated(Vector3.UP, PI / 2.0)
	var step: Vector3 = doors.step_out_of(index)[0]
	var at: Vector3 = step + out * (5.0 if how == "bike" else 3.5)
	if from == "left":
		at = step + out * 1.4 - aside * 3.0
	elif from == "right":
		at = step + out * 1.4 + aside * 3.0
	at.y = 0.0
	var way: Vector3 = (step - at).normalized()
	tamer.place_at(at, atan2(-way.x, -way.z))
	camera.snap()
	if from == "look" and camera.rig != null:
		camera.rig.look(tamer.rotation.y + 1.4)
	await _steps(20)
	if how == "bike":
		await _ride()
		await _steps(50)
	_track.clear()
	var tilt: float = 0.5 if how == "walk" else 1.0
	# In: the push stays where it was, but round the corner of a side approach it turns to the door.
	_push = _screen_push(way, tilt)
	var start: float = _clock
	var stood: float = 0.0
	var turned: bool = false
	var presses: int = 0
	while doors.trip != BuildingDoors.Trip.INSIDE and _clock - start < LIMIT:
		if from in ["left", "right"] and not turned and (tamer.global_position - step).dot(way) > -0.55:
			turned = true
			_push = _screen_push(-out, tilt)
		stood = stood + 1.0 / 60.0 if tamer.ground_speed() < 0.3 else 0.0
		if tamer.is_riding() and stood > 0.6:
			_push = Vector2.ZERO
			await _ride()
			presses += 1
			await _until(func() -> bool: return not tamer.is_riding(), 3.0)
			_push = _screen_push(-out, tilt)
			stood = 0.0
		await _steps(1)
	await _steps(24)
	_push = Vector2.ZERO
	await _steps(45)
	_report("%s in %s %s %s" % [place if not place.is_empty() else "town", doors.houses.buildings[index], how, from], door, presses)
	_track.clear()
	# Out: the player pulls the stick towards the camera, all the way out and on.
	_push = _screen_push(Vector3.BACK, tilt)
	start = _clock
	while doors.trip != BuildingDoors.Trip.OUTSIDE and _clock - start < LIMIT:
		await _steps(1)
	await _steps(50)
	_push = Vector2.ZERO
	await _steps(40)
	_report("%s out %s %s" % [place if not place.is_empty() else "town", doors.houses.buildings[index], how], door, 0)


func _ride() -> void:
	for down: bool in [true, false]:
		var key := InputEventKey.new()
		key.physical_keycode = KEY_B
		key.keycode = KEY_B
		key.pressed = down
		Input.parse_input_event(key)
		await _steps(2)


## The stick that walks the world's way `way` in the view as it is now.
func _screen_push(way: Vector3, tilt: float) -> Vector2:
	return Vector2(way.x, way.z).normalized().rotated(screen.tamer().view_yaw) * tilt


func _until(done: Callable, most: float) -> void:
	var start: float = _clock
	while not done.call() and _clock - start < most:
		await _steps(1)


func _steps(count: int) -> void:
	for i: int in count:
		screen.stick().vector = _push
		await physics_frame
		_clock += 1.0 / Engine.physics_ticks_per_second
		var tamer: Tamer = screen.tamer()
		var camera: FollowCamera = screen.camera()
		_track.append({"t": _clock, "trip": int(doors.trip), "at": tamer.global_position, "speed": tamer.ground_speed(), "held": tamer.held,
			"push": _push.length(), "dark": float(doors.call(&"darkness")) if doors.has_method(&"darkness") else 0.0, "eye": camera.global_position - tamer.drawn_position(), "look": -camera.global_basis.z, "riding": tamer.is_riding()})


## What the player feels: pushing and standing still, no say over the tamer, dark, and the camera's sharpest turn and
## jump round the tamer in one step.
func _report(what: String, door: Array[Vector3], presses: int) -> void:
	var step: float = 1.0 / Engine.physics_ticks_per_second
	var stuck: float = 0.0
	var no_say: float = 0.0
	var dark: float = 0.0
	var darkest: float = 0.0
	var turn: float = 0.0
	var jump: float = 0.0
	var reached: float = -1.0
	var done: float = -1.0
	var began: float = -1.0
	for i: int in range(1, _track.size()):
		var now: Dictionary = _track[i]
		var was: Dictionary = _track[i - 1]
		if now["push"] > 0.1 and began < 0.0:
			began = now["t"]
		if now["push"] > 0.1 and now["speed"] < 0.3 and now["t"] - began > 0.3:
			stuck += step
		if now["held"]:
			no_say += step
		darkest = maxf(darkest, now["dark"])
		if now["dark"] >= DARK:
			dark += step
		turn = maxf(turn, rad_to_deg((now["look"] as Vector3).angle_to(was["look"])))
		jump = maxf(jump, (now["eye"] as Vector3).distance_to(was["eye"]))
		var gap: float = ((now["at"] as Vector3) - door[0]).dot(door[1])
		if reached < 0.0 and (gap < 1.5 or now["trip"] != _track[0]["trip"]):
			reached = now["t"]
		if done < 0.0 and reached > 0.0 and now["trip"] in [BuildingDoors.Trip.INSIDE, BuildingDoors.Trip.OUTSIDE] and now["trip"] != _track[0]["trip"] and not now["held"]:
			done = now["t"]
	print("%-34s from the door to free %.2f s | stopped %.2f s | no say %.2f s | dark %.2f s (most %.2f) | camera's sharpest turn %.1f deg, jump %.2f m | extra presses %d" % [
			what, done - reached, stuck, no_say, dark, darkest, turn, jump, presses])
