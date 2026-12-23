extends SceneTree
## A scripted walk from the town's start up the main path, through the gate, along the wild area's
## dirt path round the pond and back through the gate into town: for the frame-time profile and the
## video. Not a test (the check does not run it); run it on a hidden screen, from the
## repo root.
##
## Profile (prints frame-time numbers as JSON at the end, the town and the wild area apart, and the
## wild area past the gate's surroundings on its own):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --script tests/story/wild_tour.gd -- --profile
## Video frames (then ffmpeg, see docs/how-it-works.md):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/frame.png --script tests/story/wild_tour.gd
## Options (after --): --ride gets on the bike once through the gate and rides the rest (the camera
## pulls back on the bike: the worst view for the speed budget); --route river goes from the gate
## over the bridge, round the pond, back over the bridge and along the forest edge by the west
## hedge instead; --time <0 to 1> holds the time of day (DayCycle).

## Where the tamer walks, point by point (x, z): up the main path, through the gate, the whole dirt
## path (WildLayout.PATH), a few steps into the first tall grass patch, back to the gate and into town.
const LEAD_IN: Array[Vector2] = [Vector2(0.0, 2.0), Vector2(0.0, -16.0)]
const LEAD_OUT: Array[Vector2] = [
	Vector2(-8.5, -29.0), Vector2(-9.5, -30.5), Vector2(-2.5, -27.5), Vector2(0.0, -23.0), Vector2(0.0, -14.0),
	Vector2(0.0, -10.0),
]
## The river route: over the bridge (the path's first bends), round the pond, back over the bridge,
## then west along the forest edge and back to the gate.
const RIVER_ROUTE: Array[Vector2] = [
	Vector2(0.0, 2.0), Vector2(0.0, -16.0), Vector2(0.0, -23.0), Vector2(-2.5, -28.0), Vector2(-3.8, -33.0),
	Vector2(-1.2, -41.0), Vector2(2.5, -45.0), Vector2(8.0, -46.5), Vector2(12.5, -43.0), Vector2(13.5, -37.0),
	Vector2(11.5, -31.5), Vector2(6.5, -29.0), Vector2(1.5, -27.0), Vector2(-3.0, -30.5), Vector2(-3.8, -33.0),
	Vector2(-1.2, -41.0), Vector2(-3.8, -33.0), Vector2(-4.0, -25.0), Vector2(-12.0, -24.5), Vector2(-16.0, -25.5),
	Vector2(-16.2, -33.5), Vector2(-11.0, -34.2), Vector2(-5.0, -27.0), Vector2(0.0, -20.0), Vector2(0.0, -14.0),
]
## Close enough to a point to aim for the next one (metres; the bike turns wider).
const NEAR: float = 0.7
## North of this (z) the camera no longer sees the town: measured on its own as "past_gate" too.
const PAST_GATE: float = -26.0
const NEAR_RIDING: float = 1.6

var _route: Array[Vector2] = []
var _stats: Dictionary[String, Dictionary] = {}
var _clock: float = 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var profiling: bool = "--profile" in args
	var riding: bool = "--ride" in args
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	var screen: StoryScreen = current_scene as StoryScreen
	var walker: Tamer = screen.tamer()
	var time_at: int = args.find("--time")
	if time_at >= 0 and time_at + 1 < args.size():
		var day: DayCycle = screen.get_node("World/DayCycle") as DayCycle
		day.held = true
		day.time = fposmod(float(args[time_at + 1]), 1.0)
		day.apply()
	var route_at: int = args.find("--route")
	if route_at >= 0 and route_at + 1 < args.size() and args[route_at + 1] == "river":
		_route.append_array(RIVER_ROUTE)
	else:
		_route.append_array(LEAD_IN)
		_route.append_array(WildLayout.PATH)
		_route.append_array(LEAD_OUT)
	if profiling:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
		for i: int in 60:
			await process_frame
	else:
		for i: int in 20:
			await process_frame
	var next: int = 0
	var started_at: float = _clock
	var asked_ride: bool = false
	while next < _route.size() and _clock - started_at < 150.0:
		var at := Vector2(walker.global_position.x, walker.global_position.z)
		if riding and not asked_ride and walker.global_position.z < TownLayout.GATE_POSITION.z - 3.0:
			asked_ride = true
			_tap_ride()
		if at.distance_to(_route[next]) < (NEAR_RIDING if walker.is_riding() else NEAR):
			next += 1
			continue
		_push(_route[next] - at)
		var started: int = Time.get_ticks_usec()
		await process_frame
		if profiling:
			_measure("wild" if walker.global_position.z < TownLayout.GATE_POSITION.z - 1.0 else "town", started, walker.global_position)
			# Past the gate's surroundings, where the town is out of view: the wild area on its own.
			if walker.global_position.z < PAST_GATE:
				_measure("past_gate", started, walker.global_position)
	_push(Vector2.ZERO)
	for i: int in 30:
		await process_frame
	if profiling:
		print(JSON.stringify(_summary()))
	quit(0)


func _process(delta: float) -> bool:
	_clock += delta
	return false


## Presses and lets go of the ride button (as the B key would): gets on the bike.
func _tap_ride() -> void:
	for pressed: bool in [true, false]:
		var press := InputEventAction.new()
		press.action = StoryControls.RIDE
		press.pressed = pressed
		Input.parse_input_event(press)


func _push(direction: Vector2) -> void:
	var d: Vector2 = direction.normalized()
	for pair: Array in [[StoryControls.RIGHT, d.x], [StoryControls.LEFT, -d.x], [StoryControls.DOWN, d.y], [StoryControls.UP, -d.y]]:
		if float(pair[1]) > 0.0:
			Input.action_press(pair[0], float(pair[1]))
		else:
			Input.action_release(pair[0])


func _measure(part: String, started: int, at: Vector3) -> void:
	if not _stats.has(part):
		_stats[part] = {"frame": [], "cpu": [], "gpu": [], "draw_calls": 0, "primitives": 0, "most_at": ""}
	var s: Dictionary = _stats[part]
	var rid: RID = root.get_viewport_rid()
	(s["frame"] as Array).append((Time.get_ticks_usec() - started) / 1000.0)
	(s["cpu"] as Array).append(RenderingServer.viewport_get_measured_render_time_cpu(rid))
	(s["gpu"] as Array).append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	s["draw_calls"] = maxi(int(s["draw_calls"]), int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
	var primitives: int = int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME))
	if primitives > int(s["primitives"]):
		s["primitives"] = primitives
		s["most_at"] = "%.1f, %.1f" % [at.x, at.z]


func _numbers(values: Array) -> Dictionary:
	var sorted: PackedFloat64Array = PackedFloat64Array(values)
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


func _summary() -> Dictionary:
	var out: Dictionary = {
		"size": "%dx%d" % [root.size.x, root.size.y],
		"renderer": RenderingServer.get_current_rendering_method(),
		"gpu": RenderingServer.get_video_adapter_name(),
	}
	for part: String in _stats:
		var s: Dictionary = _stats[part]
		out[part] = {
			"frames": (s["frame"] as Array).size(),
			"frame_ms": _numbers(s["frame"]),
			"render_cpu_ms": _numbers(s["cpu"]),
			"render_gpu_ms": _numbers(s["gpu"]),
			"max_draw_calls": s["draw_calls"],
			"max_primitives": s["primitives"],
			"most_primitives_at": s["most_at"],
		}
	return out
