extends SceneTree
## A scripted visit to every building (BuildingDoors): up each house's door path, through the door,
## a walk round its room, back out, then on to the next. For the frame-time profile, the video and
## room stills. Not a test (the check does not run it); run it on a hidden screen,
## from the repo root.
##
## Profile (prints frame-time numbers as JSON at the end, the town and each room apart):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --script tests/story/doors_tour.gd -- --profile
## Video frames (then ffmpeg, see docs/how-it-works.md):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 --audio-driver Dummy \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/frame.png --script tests/story/doors_tour.gd
## A still of each room (the tamer just inside, the fade cleared): add `-- --stills <dir>`; it saves
## <dir>/room-<name>.png and quits after the last room.
## `--only <name>` visits that building only; `--time <0 to 1>` holds the time of day (DayCycle).
## The rooms show a made-up save's titans (MADE_UP), held in memory and never written; never the
## player's own save. `--empty` shows an empty save instead (empty frames and beds).

## Inside each room: [actions held, seconds], at a walk along the front of the room (clear of the
## furniture) and back; then the tour lines up with the door gap and walks out.
const ROOM_WALK: Array[Array] = [
	[[], 0.4],
	[[StoryControls.UP, StoryControls.WALK_SLOW], 0.3],
	[[StoryControls.LEFT, StoryControls.WALK_SLOW], 1.5],
	[[], 0.3],
	[[StoryControls.RIGHT, StoryControls.WALK_SLOW], 3.0],
	[[], 0.4],
]
## The made-up titans the card wall and beds show.
const MADE_UP: Array[String] = ["bubbo", "diamondknite", "blazehound", "drageen"]
## The most a walk up to a door, or out of a room, may take before the tour gives up (seconds).
const LIMIT: float = 6.0

var _screen: StoryScreen
var _doors: BuildingDoors
var _profiling: bool = false
var _clock: float = 0.0
## Per part of the tour ("town", "room-<name>"): frame, render CPU and GPU times and the worst counts.
var _parts: Dictionary[String, Dictionary] = {}


func _initialize() -> void:
	_run.call_deferred()


func _arg(name: String, fallback: String) -> String:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var i: int = args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else fallback


func _run() -> void:
	_profiling = "--profile" in OS.get_cmdline_user_args()
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	# A file that does not exist (a fresh game), so nothing the tour does can reach the player's save.
	var save: GameSave = GameSave.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	save.use_file("user://tests/%s/tour-save-never-written.json" % checkout)
	save.titans.clear()
	if not "--empty" in OS.get_cmdline_user_args():
		for id: String in MADE_UP:
			save.add_titan(id, "Made-up " + id)
	await router.go("story")
	_screen = current_scene as StoryScreen
	_doors = _screen.get_node("Doors") as BuildingDoors
	StoryControls.ensure_actions()
	var time: String = _arg("--time", "")
	if not time.is_empty():
		var day: DayCycle = _screen.get_node("World/DayCycle") as DayCycle
		day.held = true
		day.time = fposmod(float(time), 1.0)
		day.apply()
	if _profiling:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
		# Let shaders compile and the GPU's timing settle before measuring (as walk_tour does).
		await _frames(60, "")
	var stills: String = _arg("--stills", "")
	var only: String = _arg("--only", "")
	for i: int in TownLayout.HOUSES.size():
		var name: String = str(TownLayout.HOUSES[i][3])
		if not only.is_empty() and only != name:
			continue
		var door: Array[Vector3] = TownLayout.door_of(i)
		var out: Vector3 = door[1]
		_screen.tamer().place_at(door[0] + out * 3.5, atan2(out.x, out.z))
		_screen.camera().snap()
		# Let the first frames settle (shaders compile) before measuring or filming.
		await _frames(30, "")
		var towards: StringName = StoryControls.UP if out.z > 0.0 else StoryControls.DOWN
		await _hold([towards], func() -> bool: return _doors.trip == BuildingDoors.Trip.INSIDE, "town")
		if not stills.is_empty():
			await _frames(20, "room-" + name)
			await RenderingServer.frame_post_draw
			var file: String = stills.path_join("room-%s.png" % name)
			root.get_texture().get_image().save_png(file)
			print("saved ", file)
		for leg: Array in ROOM_WALK:
			await _hold(leg[0], _after(float(leg[1])), "room-" + name)
		# Down to the front of the room (clear of the furniture), along to the door gap, out through it.
		var front_z: float = BuildingList.room_origin(name).z + BuildingList.room_size(name).y / 2.0 - 1.0
		await _hold([StoryControls.DOWN, StoryControls.WALK_SLOW], func() -> bool: return _screen.tamer().global_position.z > front_z, "room-" + name)
		var gap_x: float = BuildingList.room_origin(name).x
		var side: StringName = StoryControls.LEFT if _screen.tamer().global_position.x > gap_x else StoryControls.RIGHT
		await _hold([side, StoryControls.WALK_SLOW], func() -> bool: return absf(_screen.tamer().global_position.x - gap_x) < 0.15, "room-" + name)
		await _hold([StoryControls.DOWN], func() -> bool: return _doors.trip == BuildingDoors.Trip.OUTSIDE, "room-" + name)
		var away: StringName = StoryControls.DOWN if out.z > 0.0 else StoryControls.UP
		await _hold([away], _after(1.2), "town")
		await _frames(15, "town")
	if _profiling:
		var summary: Dictionary = {"size": "%dx%d" % [root.size.x, root.size.y], "gpu": RenderingServer.get_video_adapter_name()}
		for part: String in _parts:
			summary[part] = _summary(_parts[part])
		print(JSON.stringify(summary))
	quit(0)


func _process(delta: float) -> bool:
	_clock += delta
	return false


## A test for _hold: true once `seconds` of game time have gone by.
func _after(seconds: float) -> Callable:
	var until: float = _clock + seconds
	return func() -> bool: return _clock >= until


## Holds `actions` until `done` says true (at most LIMIT seconds), measuring each frame as `part`.
func _hold(actions: Array, done: Callable, part: String) -> void:
	for action: StringName in actions:
		Input.action_press(action)
	var give_up: float = _clock + LIMIT
	while not done.call() and _clock < give_up:
		await _frames(1, part)
	for action: StringName in actions:
		Input.action_release(action)
	if not done.call():
		push_error("doors_tour: gave up waiting in %s (tamer at %s, holding %s)" % [part, _screen.tamer().global_position, actions])


func _frames(count: int, part: String) -> void:
	for i: int in count:
		var started: int = Time.get_ticks_usec()
		await process_frame
		# Only frames that show the part named: the town's while outside, a room's while inside (never
		# the fades, nor the first frame after a trip, which shows the other part).
		var showing: BuildingDoors.Trip = BuildingDoors.Trip.INSIDE if part.begins_with("room") else BuildingDoors.Trip.OUTSIDE
		if _profiling and not part.is_empty() and _doors.trip == showing and is_zero_approx(_doors.darkness()):
			_measure(started, part)


func _measure(started: int, part: String) -> void:
	if not _parts.has(part):
		_parts[part] = {"frame": PackedFloat64Array(), "cpu": PackedFloat64Array(), "gpu": PackedFloat64Array(), "draws": 0, "prims": 0}
	var p: Dictionary = _parts[part]
	var rid: RID = root.get_viewport_rid()
	# Packed arrays are values: append to the list in the dictionary, not to a copy of it.
	_add(p, "frame", (Time.get_ticks_usec() - started) / 1000.0)
	_add(p, "cpu", RenderingServer.viewport_get_measured_render_time_cpu(rid))
	_add(p, "gpu", RenderingServer.viewport_get_measured_render_time_gpu(rid))
	p["draws"] = maxi(int(p["draws"]), int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
	p["prims"] = maxi(int(p["prims"]), int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))


func _add(p: Dictionary, key: String, value: float) -> void:
	var values: PackedFloat64Array = p[key]
	values.append(value)
	p[key] = values


func _stats(values: PackedFloat64Array) -> Dictionary:
	var sorted: PackedFloat64Array = values.duplicate()
	sorted.sort()
	var total: float = 0.0
	for v: float in sorted:
		total += v
	var n: int = sorted.size()
	return {
		"mean": snappedf(total / maxf(n, 1), 0.01),
		"p95": snappedf(sorted[int(n * 0.95)], 0.01) if n > 0 else 0.0,
		"max": snappedf(sorted[n - 1], 0.01) if n > 0 else 0.0,
	}


func _summary(p: Dictionary) -> Dictionary:
	return {
		"frames": (p["frame"] as PackedFloat64Array).size(),
		"frame_ms": _stats(p["frame"]),
		"render_cpu_ms": _stats(p["cpu"]),
		"render_gpu_ms": _stats(p["gpu"]),
		"max_draw_calls": p["draws"],
		"max_primitives": p["prims"],
	}
