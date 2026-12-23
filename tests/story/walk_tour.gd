extends SceneTree
## A scripted walk round the town, for the frame-time profile and the walk video. Not a test (the
## check does not run it); run it on a hidden screen, from the repo root.
##
## Profile (prints frame-time numbers as JSON at the end):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --script tests/story/walk_tour.gd -- --profile
## Video frames (then ffmpeg, see docs/how-it-works.md):
##   xvfb-run -a -s "-screen 0 1920x1080x24" godot --path . --display-driver x11 \
##     --resolution 1366x1024 --fixed-fps 30 --write-movie <dir>/frame.png --script tests/story/walk_tour.gd
## Add `-- --route door` for the walk up to the north-east house's door: the tamer waits on the step
## while the door swings open, then walks away and it shuts (for the video; profile the default route).
## Add `-- --time <0 to 1>` to hold the time of day there (DayCycle: 0 midnight, 0.5 noon, 0.8 dusk),
## for example to profile the night with its lit lamps and the light over the tamer.

## The route: [actions held, seconds]. Up the main path, east along the cross path, up to a house,
## west past the middle, then back south.
const ROUTE: Array[Array] = [
	[[], 0.6],
	[[StoryControls.UP], 2.6],
	[[StoryControls.RIGHT], 1.5],
	[[StoryControls.UP], 0.9],
	[[StoryControls.LEFT], 3.0],
	[[StoryControls.DOWN, StoryControls.LEFT], 0.9],
	[[StoryControls.DOWN], 1.6],
	[[], 0.8],
]
## Up to the cross path, east to the north-east house's door path, up onto its step, wait, back.
const DOOR_ROUTE: Array[Array] = [
	[[], 0.6],
	[[StoryControls.UP], 1.2],
	[[StoryControls.RIGHT], 1.74],
	[[StoryControls.UP], 1.3],
	[[], 2.2],
	[[StoryControls.DOWN], 1.0],
	[[], 1.6],
]

var _frame_ms: PackedFloat64Array = []
var _cpu_ms: PackedFloat64Array = []
var _gpu_ms: PackedFloat64Array = []
var _draw_calls: int = 0
var _primitives: int = 0
## Game time in seconds (with --fixed-fps every frame is exactly one frame's worth).
var _clock: float = 0.0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var profiling: bool = "--profile" in OS.get_cmdline_user_args()
	var router: GameRouter = GameRouter.of(root)
	router.fade_time = 0.0
	await router.go("story")
	StoryControls.ensure_actions()
	if profiling:
		DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
		RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
		# Let shaders compile and the first frames settle before measuring.
		for i: int in 60:
			await process_frame
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var time_at: int = args.find("--time")
	if time_at >= 0:
		var asked_time: String = args[time_at + 1] if time_at + 1 < args.size() else ""
		if not asked_time.is_valid_float():
			push_error("walk_tour: --time needs a number from 0 to 1 (got '%s')" % asked_time)
			quit(1)
			return
		var day: DayCycle = current_scene.get_node("World/DayCycle") as DayCycle
		day.held = true
		day.time = fposmod(float(asked_time), 1.0)
		day.apply()
	var route: Array[Array] = ROUTE
	var asked: int = args.find("--route")
	if asked >= 0:
		var name: String = args[asked + 1] if asked + 1 < args.size() else ""
		if name != "door":
			push_error("walk_tour: unknown route '%s' (the only other route is door)" % name)
			quit(1)
			return
		route = DOOR_ROUTE
	for leg: Array in route:
		for action: StringName in leg[0]:
			Input.action_press(action)
		var until: float = _clock + float(leg[1])
		while _clock < until:
			var started: int = Time.get_ticks_usec()
			await process_frame
			if profiling:
				_measure(started)
		for action: StringName in leg[0]:
			Input.action_release(action)
	if profiling:
		print(JSON.stringify(_summary()))
	quit(0)


func _process(delta: float) -> bool:
	_clock += delta
	return false


func _measure(started: int) -> void:
	_frame_ms.append((Time.get_ticks_usec() - started) / 1000.0)
	var rid: RID = root.get_viewport_rid()
	_cpu_ms.append(RenderingServer.viewport_get_measured_render_time_cpu(rid))
	_gpu_ms.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	_draw_calls = maxi(_draw_calls, int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
	_primitives = maxi(_primitives, int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)))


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


func _summary() -> Dictionary:
	return {
		"size": "%dx%d" % [root.size.x, root.size.y],
		"renderer": RenderingServer.get_current_rendering_method(),
		"gpu": RenderingServer.get_video_adapter_name(),
		"frames": _frame_ms.size(),
		"frame_ms": _stats(_frame_ms),
		"render_cpu_ms": _stats(_cpu_ms),
		"render_gpu_ms": _stats(_gpu_ms),
		"max_draw_calls": _draw_calls,
		"max_primitives": _primitives,
	}
